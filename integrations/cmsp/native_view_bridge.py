"""Trusted local CMSP provider bridge: all state observations from the Aether VM."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'reference'))
from native_graph_training import graph_data, other_cases, parse_frame, run_native, sample_data
from native_scalar_graph import Case, descriptor, parse_success, run_guest
from fixed_experiment import S
from native_checkpoint import unique_object


CASES={c.name:c for c in other_cases()}
UI_CAP=20


def validate(req):
    if type(req) is not dict or set(req)!={'case','epoch','cap','weights'}:
        raise ValueError('closed bridge request')
    if req['case'] not in CASES:
        raise ValueError('unknown graph')
    case=CASES[req['case']]
    cap=min(UI_CAP,case.cap)
    if (type(req['epoch']) is not int or type(req['cap']) is not int
            or not 0<=req['epoch']<=req['cap']<=cap):
        raise ValueError('bounded epoch')
    if req['weights'] is None:
        if req['epoch']!=0:
            raise ValueError('missing learned state')
    elif type(req['weights']) is not list:
        raise ValueError('invalid weight vector')
    graph_data(case,req['weights'])
    return case


def inspect(cli,request):
    case=validate(request)
    graph,output=graph_data(case,request['weights'])
    with tempfile.TemporaryDirectory(prefix='pinky-cmsp-') as temp:
        d=Path(temp)
        result=run_native(cli,d,'train',graph,sample_data(case),output,case.mode,
                          request['epoch'],request['cap'],compile_timeout=8,run_timeout=8)
        if result.returncode or result.stderr:
            raise RuntimeError('native training failed: '+result.stderr)
        frame=parse_frame(case,result.stdout)
        weights=frame[3+len(case.samples):]
        # Actual native inspection of the first sample at the resulting parameter state.
        g=case.graph
        params={n.name:weights[i] for i,n in enumerate(g.nodes) if n.op=='parameter'}
        inputs,target=case.samples[0]
        data,index,target=descriptor(Case(case.name,g,inputs,params,target))
        obs=run_guest(cli,d,'view',data,index,target,compile_timeout=8,run_timeout=8)
        if obs.returncode or obs.stderr:
            raise RuntimeError('native graph inspection failed: '+obs.stderr)
        rows=parse_success(obs.stdout,len(g.nodes),index)
        if rows[index][0]!=frame[3]:
            raise RuntimeError('native sample prediction disagrees with native training report')
        indices={n.name:i for i,n in enumerate(g.nodes)}
        return {'case':case.name,'epoch':frame[0],'passed':bool(frame[1]),
                'lossNumerator':str(frame[2]),'predictions':frame[3:3+len(case.samples)],
                'weights':weights,'cap':min(UI_CAP,case.cap),'output':index,'scale':S,
                'nodes':[{'index':i,'name':n.name,'op':n.op,'value':str(rows[i][0]),
                          'adjoint':str(rows[i][1]),'parameter':params.get(n.name)}
                         for i,n in enumerate(g.nodes)],
                'edges':[{'from':indices[a],'to':i,'port':j}
                         for i,n in enumerate(g.nodes) for j,a in enumerate(n.args)]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cli',required=True,type=Path)
    p.add_argument('--request',required=True)
    a=p.parse_args()
    if len(a.request)>4096:
        raise ValueError('request too large')
    print(json.dumps(inspect(a.cli.resolve(strict=True),json.loads(a.request,object_pairs_hook=unique_object)),separators=(',',':')))


if __name__=='__main__':
    main()
