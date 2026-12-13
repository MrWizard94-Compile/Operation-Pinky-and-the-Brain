"""Private offline SEF pilot for an operator-pinned Aether graph artifact.

This is not a production SEF route. Windows Job Objects govern process lifetime,
not filesystem or network ACLs. No arbitrary client path/command is accepted.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from types import MappingProxyType

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'reference'))
from native_graph_training import graph_data, guest_source, oracle, other_cases, parse_frame, sample_data, xor_case

FLOW='wpai.pilot.pinky_graph'
OP='wpai.pilot.pinky_graph_run'
TARGET='pinky_graph_fixture'
PROFILE='pinky_graph_offline'
VERSION='1.0.0'
TRUST='class_b_constrained_subprocess'
CAPS=('local.fs.read','process.pinky_graph.exec')
MAX_OUTPUT=8192
SCENARIOS=('step','timeout','cancel','quota')


def closed(properties):
    return {'type':'object','additionalProperties':False,
            'required':list(properties),'properties':properties}


INPUT=closed({'scenario':{'type':'string','enum':list(SCENARIOS)}})
OUTPUT=closed({
    'scenario':{'type':'string','enum':list(SCENARIOS)},
    'disposition':{'type':'string','enum':['step','timed-out','cancelled','quota-refused']},
    'stdout_sha256':{'type':'string','pattern':'^[a-f0-9]{64}$'},
    'job_total_processes':{'type':'integer','minimum':1,'maximum':4294967295},
    'active':{'type':'integer','minimum':0,'maximum':0},
    'cleanup':{'type':'boolean'},
})


def file_hash(path):
    h=sha256()
    if not path.is_file() or path.stat().st_size>128*1024**2:
        raise ValueError('missing or oversized pinned file')
    with path.open('rb') as f:
        while chunk:=f.read(1024*1024):
            h.update(chunk)
    return h.hexdigest()


def compile_artifact(cli,root,label,case,cap):
    graph,output=graph_data(case)
    src=root/(label+'.ae')
    artifact=root/(label+'.aeth')
    src.write_text(guest_source(graph,sample_data(case),output,case.mode,0,cap))
    result=subprocess.run([str(cli),'compile',str(src),'--output',str(artifact)],
                          timeout=90,capture_output=True,check=True)
    if result.stderr:
        raise RuntimeError(result.stderr.decode(errors='replace'))
    return artifact


def pilot(sef,cli,cli_sha):
    if os.name!='nt':
        raise ValueError('SEF Class B hard process qualification requires Windows')
    if file_hash(cli)!=cli_sha:
        raise ValueError('operator-pinned Aether executable mismatch')
    from verified_sef import load_sef
    load_sef(sef)
    # Imported only from the exact audited SEF checkout supplied by the operator.
    from execution_backends import ManagedCommandSpec,run_managed_subprocess
    from execution_contracts import OperationDescriptor,OperationRegistry,ResourceBounds
    from execution_core import ExecutionHost,WorkflowBudget,WorkflowDefinition,WorkflowInputRef,WorkflowStep
    from execution_policy import PolicyEngine,PolicyProfile,TargetDescriptor,TargetRegistry

    with tempfile.TemporaryDirectory(prefix='pinky-sef-') as temp:
        root=Path(temp).resolve()
        case=list(other_cases())[1]
        fast=compile_artifact(cli,root,'step',case,1)
        long=compile_artifact(cli,root,'long',xor_case(11),20000)
        immutable={p.name:file_hash(p) for p in root.iterdir()}
        expected=oracle(case,{1})[1]
        env=MappingProxyType({'SystemRoot':os.environ['SystemRoot']})
        direct=subprocess.run([str(cli),'run',fast.name],cwd=root,env=dict(env),
                              timeout=15,capture_output=True,check=True)
        if direct.stderr or parse_frame(case,direct.stdout.decode())!=expected:
            raise RuntimeError('direct native graph step mismatch')
        observed={}
        cancel_event=threading.Event()

        def checked_operation(ctx,inp):
            scenario=inp['scenario']
            if ctx.resolve_target(TARGET).local_root!=root or file_hash(cli)!=cli_sha:
                raise ValueError('target or executable drift')
            if {p.name:file_hash(p) for p in root.iterdir()}!=immutable:
                raise ValueError('artifact drift')
            name=fast.name if scenario in ('step','quota') else long.name
            spec=ManagedCommandSpec(executable=cli,args=('run',name),cwd=root,
                env_profile_name='pinky_graph_minimal',env=env,
                runtime_timeout_seconds=0.2 if scenario=='timeout' else 10.0,
                max_output_bytes=MAX_OUTPUT,max_active_processes=1)
            timer=None
            if scenario=='cancel':
                # Starts after the operation is admitted; verify a real process launched.
                timer=threading.Timer(1.0,cancel_event.set)
                timer.start()
            try:
                r=run_managed_subprocess(ctx,spec)
            except Exception as error:
                # This private diagnostic exposes only bounded exception metadata;
                # the public SEF receipt stays redacted and the failure stays fatal.
                print('SEF backend diagnostic '+json.dumps({
                    'scenario':scenario,'type':type(error).__name__,
                    'errno':getattr(error,'errno',None),'winerror':getattr(error,'winerror',None),
                    'message':str(error)[:240]}),flush=True)
                raise
            finally:
                if timer is not None:
                    timer.cancel()
                    timer.join()
            print('SEF process observation '+json.dumps({
                'scenario':scenario,'job_total_processes':r.job_total_processes,
                'active':r.job_final_active_processes,'cleanup':r.verified_tree_cleanup,
                'process_handle_signaled':r.process_handle_signaled,
                'pipes_closed_cleanly':r.pipes_closed_cleanly,
                'stdout_truncated':r.stdout_truncated,'stderr_truncated':r.stderr_truncated,
                'returncode':r.returncode,'timed_out':r.timed_out,'cancelled':r.cancelled,
                'stdout_bytes':len(r.stdout),'stderr_bytes':len(r.stderr)}),flush=True)
            if not (r.verified_tree_cleanup and r.job_total_processes>=1
                    and r.job_final_active_processes==0 and r.process_handle_signaled
                    and r.pipes_closed_cleanly and not r.stdout_truncated and not r.stderr_truncated):
                raise RuntimeError('managed process cleanup/bounds not verified')
            observed[scenario]={'job_total_processes':r.job_total_processes,'active':r.job_final_active_processes,
                'cleanup':r.verified_tree_cleanup,'timed_out':r.timed_out,'cancelled':r.cancelled,
                'pipe_cleanup':r.pipes_closed_cleanly}
            if scenario in ('step','quota'):
                if r.returncode or r.stderr or r.stdout!=direct.stdout or r.timed_out or r.cancelled:
                    raise ValueError('direct/SEF native result mismatch')
                disposition='step'
                if scenario=='quota':
                    try:
                        run_managed_subprocess(ctx,spec)
                    except RuntimeError as e:
                        if str(e)!='workflow_subprocess_budget_exceeded':
                            raise
                        disposition='quota-refused'
                    else:
                        raise RuntimeError('second process launch not denied')
            elif scenario=='timeout':
                if not r.timed_out or r.cancelled or b'train-v1' in r.stdout:
                    raise RuntimeError('timeout did not interrupt live training')
                disposition='timed-out'
            else:
                if not r.cancelled or r.timed_out or b'train-v1' in r.stdout:
                    raise RuntimeError('cancellation did not interrupt live training')
                disposition='cancelled'
            if {p.name:file_hash(p) for p in root.iterdir()}!=immutable:
                raise RuntimeError('fixture modified during execution')
            return {'scenario':scenario,'disposition':disposition,
                'stdout_sha256':sha256(r.stdout).hexdigest(),'job_total_processes':r.job_total_processes,'active':0,'cleanup':True}

        profile=PolicyProfile(profile_id=PROFILE,description='Private frozen read-only Aether graph pilot',
            allowed_capabilities=frozenset(CAPS),allowed_targets=frozenset({TARGET}),
            allowed_data_classes=frozenset({'public_metadata'}),allowed_trust_classes=frozenset({TRUST}),
            allowed_workflows=frozenset({FLOW}),allowed_operations=frozenset({OP}),
            max_workflow_deadline_seconds=15,max_workflow_active_steps=1,max_workflow_subprocesses=1,
            required_hard_controls=('process_tree_termination','pipe_capture_bound',
                                    'subprocess_launch_quota','argument_array_no_shell'))
        targets=TargetRegistry((TargetDescriptor(TARGET,'Private immutable native graph artifacts',
                           local_root=root,data_class='public_metadata'),),seal=True)
        descriptor=OperationDescriptor(operation_id=OP,version=VERSION,
            description='One frozen native graph request',input_schema=INPUT,output_schema=OUTPUT,
            access_class='read_only_local',capabilities=CAPS,target_scope=TARGET,
            resources=ResourceBounds(max_input_bytes=256,max_output_bytes=MAX_OUTPUT,
                max_duration_seconds=12,max_subprocesses=1,trust_class=TRUST,
                enforcement_mode='hard_enforced_os_subprocess'),
            handler=checked_operation,error_behavior='strict_fail',
            cancellation_behavior='os_job_tree_kill',evidence_behavior='derived_projection',
            data_class='public_metadata')
        flow=WorkflowDefinition(FLOW,VERSION,'Bounded read-only native graph task',INPUT,OUTPUT,
            (TARGET,),None,CAPS,WorkflowBudget(deadline_seconds=15,command_deadline_seconds=10,
            max_active_steps=1,max_subprocesses=1,max_capture_bytes=MAX_OUTPUT,max_result_bytes=MAX_OUTPUT),
            (WorkflowStep('graph',OP,VERSION,inputs={'scenario':WorkflowInputRef('scenario')}),),'graph')
        host=ExecutionHost(registry=OperationRegistry((descriptor,),seal=True),workflows=(flow,),
            max_active_steps=1,max_owned_subprocesses=1,
            policy_engine=PolicyEngine(target_registry=targets,profiles={PROFILE:profile}))
        receipts=[]
        try:
            refused=host.execute_workflow(FLOW,VERSION,{'scenario':'step','path':'other'},policy=PROFILE)
            if refused.state!='REFUSED' or refused.measurements.get('total_process_launches',0):
                raise RuntimeError('unrecognized request field was not refused before launch')
            receipts.append(refused.to_execution_receipt())
            for scenario in ('step','quota','timeout','cancel'):
                result=host.execute_workflow(FLOW,VERSION,{'scenario':scenario},policy=PROFILE,
                    cancellation=cancel_event if scenario=='cancel' else None)
                receipt=result.to_execution_receipt()
                receipts.append(receipt)
                if scenario not in observed or receipt['measurements'].get('total_process_launches')!=1:
                    raise RuntimeError(f'{scenario}: missing owned-launch evidence: {receipt}')
                if scenario=='cancel':
                    if result.state!='CANCELLED' or result.output is not None:
                        raise RuntimeError(f'cancel state not observed: {receipt}')
                else:
                    expected_disposition={'step':'step','quota':'quota-refused','timeout':'timed-out'}[scenario]
                    if result.state!='SUCCEEDED' or result.output is None or result.output['disposition']!=expected_disposition:
                        raise RuntimeError(f'{scenario}: unexpected result {receipt}')
        finally:
            cleanup=host.shutdown()
        if not cleanup['clean']:
            raise RuntimeError('SEF host shutdown not clean')
        print(json.dumps({'schema':'pinky.sef-offline-pilot/v1','direct_stdout_sha256':sha256(direct.stdout).hexdigest(),
              'native_step_fields':len(expected),'observed':observed,'receipts':receipts,'shutdown':cleanup,
              'cli_sha256':cli_sha,'provider_sessions':0},sort_keys=True))
        print('PASS SEF: direct/native step exact parity, closed input, one-launch ceiling, live timeout, live cancellation, verified Job Object cleanup')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sef',required=True,type=Path)
    p.add_argument('--cli',required=True,type=Path)
    p.add_argument('--cli-sha256',required=True)
    a=p.parse_args()
    pilot(a.sef.resolve(strict=True),a.cli.resolve(strict=True),a.cli_sha256)


if __name__=='__main__':
    main()
