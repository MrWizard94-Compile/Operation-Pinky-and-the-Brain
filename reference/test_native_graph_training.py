import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from native_graph_training import (MAX_BYTES, OPTIMIZER, TRAINER, checkpoint, decode_checkpoint,
    encode_checkpoint, graph_data, guest_source, identity, negative_cases, oracle,
    other_cases, parse_frame, sample_data, save_restore, xor_case)
from native_checkpoint import canonical
from native_scalar_graph import FOOTER, KERNEL
from fixed_experiment import S
from xor_experiment import SEEDS


class NativeGraphTrainingTests(unittest.TestCase):
    def test_original_xor_targets_and_parameter_vectors(self):
        fixtures=json.loads((KERNEL.parent/'xor_training_fixtures.json').read_text())
        targets={x['seed']:x for x in fixtures['cases'] if x['limit']==20000}
        for seed in SEEDS:
            c=xor_case(seed)
            result=oracle(c,{c.cap})[c.cap]
            old=targets[seed]
            self.assertEqual(result[:2],[old['epoch'],1])
            self.assertEqual(result[3:7],old['outputs'])
            by_name={n.name:result[7+i] for i,n in enumerate(c.graph.nodes)}
            self.assertEqual([by_name[k] for k in fixtures['parameter_order']],old['parameters'])
            self.assertEqual(result[2],sum((y-t)**2 for y,(_,t) in zip(result[3:7],c.samples)))

    def test_alternate_graphs_and_fixed_limits(self):
        or_case,regression=list(other_cases())
        result=oracle(or_case,{0,1,or_case.cap})
        self.assertEqual(result[or_case.cap][:3],[692,1,176025634914213])
        self.assertEqual(result[or_case.cap][-1],S//3)
        self.assertLess(result[or_case.cap][2],result[0][2])
        result=oracle(regression,{0,1,7})
        self.assertEqual(result[7][:3],[7,0,48828125000])
        self.assertEqual(result[7][-1],-S//3)
        # y=2*x*p, dL/dp=-0.1 at p=0 for each sample; rate 2 gives p=.2, y=.1.
        self.assertEqual(result[1][3:5],[S//10,-S//10])
        self.assertEqual(result[7][3],-result[7][4])

    def test_checkpoint_durable_and_identity_strict(self):
        c=list(other_cases())[1]
        frame=oracle(c,{c.split})[c.split]
        state=checkpoint(c,frame)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json'
            self.assertEqual(save_restore(c,p,frame),state)
            with self.assertRaises(FileExistsError):
                save_restore(c,p,frame)
            self.assertEqual(decode_checkpoint(c,p.read_bytes()),state)
        for key,value in [('schema','wrong'),('graph','00'),('samples','00'),
                          ('output',True),('mode',False),('seed',True),
                          ('optimizer',OPTIMIZER+'-bad'),('ceiling',8),('epoch',True),
                          ('epoch',8),('weights',[0]),('weights',[False]*len(c.graph.nodes)),
                          ('weights',[1]+[0]*(len(c.graph.nodes)-1))]:
            bad=copy.deepcopy(state)
            bad[key]=value
            raw=canonical({'payload':bad,'sha256':hashlib.sha256(canonical(bad)).hexdigest()})
            with self.subTest(key=key),self.assertRaises(ValueError):
                decode_checkpoint(c,raw)
        raw=encode_checkpoint(c,state)
        for bad in [raw[:-8],b'x'*(MAX_BYTES+1),
                    raw.replace(b'"sha256":',b'"sha256":"x","sha256":',1),
                    raw.replace(b'"epoch":3',b'"epoch":4')]:
            with self.assertRaises(ValueError):
                decode_checkpoint(c,bad)

    def test_frame_transport_and_native_source_scope(self):
        c=list(other_cases())[1]
        f=oracle(c,{0})[0]
        raw='\n'.join(['train-v1',str(len(c.graph.nodes)),str(len(c.samples)),
                       *map(str,f),FOOTER+'0'])+'\n'
        self.assertEqual(parse_frame(c,raw),f)
        for bad in (raw+'extra\n',raw.replace(FOOTER+'0',FOOTER+'20'),
                    raw.replace('train-v1','train-v2')):
            with self.assertRaises(ValueError):
                parse_frame(c,bad)
        graph,output=graph_data(c)
        src=guest_source(graph,sample_data(c),output,c.mode,0,c.cap)
        self.assertTrue(src.startswith(KERNEL.read_text()))
        self.assertIn(TRAINER.read_text(),src)
        self.assertEqual(src.count('weave main'),1)
        self.assertIn(f'bytes "{graph.hex()}"',src)
        for line in src.splitlines():
            if line.strip().startswith(('bind ','yield ')):
                self.assertTrue(line.startswith(('  bind ','  yield ')),line)

    def test_negative_corpus(self):
        cases=list(negative_cases())
        self.assertEqual(len(cases),16)
        self.assertEqual(len({c[0] for c in cases}),16)
        self.assertEqual({c[-1] for c in cases},{10,20,21,22,23,24,25})
        for label,graph,samples,out,mode,start,cap,status in cases:
            self.assertIn('yield call train_graph',guest_source(graph,samples,out,mode,start,cap))


if __name__=='__main__':
    unittest.main()
