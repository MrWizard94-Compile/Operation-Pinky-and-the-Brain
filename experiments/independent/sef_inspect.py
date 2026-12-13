"""A private, read-only SEF operation for director-pinned ranked S4 checkpoints."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import threading

from directions import ATTACH
from million import dataset, packed
from neural_plasticity import mutate
from precision import identity, promote
from scaled_neural import canonical

FLOW='wpai.pilot.s4_inspection'
OP='wpai.pilot.s4_projection'
TARGET='pinky_ranked_q20'
PROFILE='pinky_inspection'
CAPS=('local.fs.read','evidence.project')
TRUST='class_a_trusted_in_process'
VERSION='1.0.0'
COUNT=10310


def closed(fields):
    return dict(type='object',additionalProperties=False,properties=fields,required=list(fields))


def project(path, digest, ctx):
    train,valid,hold=dataset(331)
    base=packed(331,1,(train[:16],valid,hold))
    model=promote(mutate(base,ATTACH))
    contract=json.loads(identity(model))
    contract['count']=COUNT
    metadata=canonical(contract)
    width=model.masters.width
    names=model.layout.compile().parameters
    offsets=[names.index('extra.'+k) for k in ('x','y','bias','out')]
    records=[]
    checksum=sha256()
    content=sha256()
    with path.open('rb') as stream:
        signature=stream.read(32)
        header=stream.read(8+len(metadata))
        if header[8:]!=metadata:
            raise ValueError('unexpected architecture')
        checksum.update(signature+header)
        content.update(header)
        epoch=struct.unpack_from('<Q',header)[0]
        for i in range(COUNT):
            if i%64==0 and (ctx.is_cancelled() or ctx.deadline_expired()):
                raise RuntimeError('inspection interrupted')
            row=stream.read(width*8)
            if len(row)!=width*8:
                raise ValueError('truncated bank')
            checksum.update(row)
            content.update(row)
            values=[struct.unpack_from('<i',row,4*(base+j))[0]
                    for base in (0,width) for j in offsets]
            if i<8:
                records.append(values)
            elif values!=records[i%8]:
                raise ValueError('direction group is heterogeneous')
        if stream.read(1) or content.digest()!=signature or checksum.hexdigest()!=digest:
            raise ValueError('checkpoint identity')
    return dict(epoch=epoch,digest=digest,blocks=COUNT,neurons=COUNT*len(model.layout.neurons),
                parameters=width*COUNT,connections=model.layout.compile().connections*COUNT,
                groups=records)


def run(sef, path, digest):
    sys.path.insert(0,str(sef.resolve()/'work/wpai-exec'))
    from execution_contracts import OperationDescriptor,OperationRegistry,ResourceBounds
    from execution_core import ExecutionHost,WorkflowBudget,WorkflowDefinition,WorkflowInputRef,WorkflowStep
    from execution_policy import PolicyEngine,PolicyProfile,TargetDescriptor,TargetRegistry

    inp=closed(dict(action=dict(type='string',enum=['inspect'])))
    integer=dict(type='integer')
    group=dict(type='array',minItems=8,maxItems=8,items=integer)
    output=closed(dict(epoch=integer,digest=dict(type='string',minLength=64,maxLength=64),
                       blocks=integer,neurons=integer,parameters=integer,connections=integer,
                       groups=dict(type='array',minItems=8,maxItems=8,items=group)))
    path=path.resolve(strict=True)

    def handler(ctx,request):
        if ctx.resolve_target(TARGET).local_root!=path.parent or request!={'action':'inspect'}:
            raise ValueError('invalid request')
        return project(path,digest,ctx)

    descriptor=OperationDescriptor(OP,VERSION,'Check S4 identity and project the eight added groups',
        inp,output,'read_only_local',CAPS,TARGET,ResourceBounds(max_input_bytes=128,
        max_output_bytes=4096,max_duration_seconds=10,trust_class=TRUST),handler,
        'strict_fail','cooperative_check','derived_projection','public_metadata')
    flow=WorkflowDefinition(FLOW,VERSION,'Read an approved S4 checkpoint',inp,output,
        (TARGET,),None,CAPS,WorkflowBudget(deadline_seconds=15,max_active_steps=1,
        max_subprocesses=0,max_result_bytes=4096),
        (WorkflowStep('verify',OP,VERSION,inputs={'action':WorkflowInputRef('action')}),),'verify')
    policy=PolicyProfile(PROFILE,'Private S4 inspection',frozenset(CAPS),frozenset({TARGET}),
        frozenset({'public_metadata'}),frozenset({TRUST}),allowed_workflows=frozenset({FLOW}),
        allowed_operations=frozenset({OP}),max_workflow_deadline_seconds=15,
        max_workflow_active_steps=1,max_workflow_subprocesses=0)
    targets=TargetRegistry((TargetDescriptor(TARGET,'S4 model directory',local_root=path.parent,
                            data_class='public_metadata'),),seal=True)
    host=ExecutionHost(registry=OperationRegistry((descriptor,),seal=True),workflows=(flow,),
                       max_active_steps=1,policy_engine=PolicyEngine(target_registry=targets,
                       profiles={PROFILE:policy}))
    try:
        request={'action':'inspect'}
        blocked=host.execute_workflow(FLOW,VERSION,dict(request,path='other'),policy=PROFILE)
        cancel=threading.Event()
        cancel.set()
        cancelled=host.execute_workflow(FLOW,VERSION,request,policy=PROFILE,cancellation=cancel)
        result=host.execute_workflow(FLOW,VERSION,request,policy=PROFILE)
        if blocked.state!='REFUSED' or cancelled.state!='CANCELLED' or result.state!='SUCCEEDED':
            raise RuntimeError((blocked.state,cancelled.state,result.to_execution_receipt()))
        receipt=result.to_execution_receipt()
        if receipt['measurements'].get('total_process_launches')!=0:
            raise AssertionError('unexpected launches')
    finally:
        cleanup=host.shutdown()
    if not cleanup['clean']:
        raise AssertionError('SEF shutdown')
    return dict(output=result.output,receipt=receipt,invalid_request=blocked.state,
                cancelled=cancelled.state,clean=cleanup['clean'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--sef',required=True,type=Path)
    parser.add_argument('--checkpoint',required=True,type=Path)
    parser.add_argument('--sha256',required=True)
    args=parser.parse_args()
    print(canonical(run(args.sef,args.checkpoint,args.sha256)).decode())
