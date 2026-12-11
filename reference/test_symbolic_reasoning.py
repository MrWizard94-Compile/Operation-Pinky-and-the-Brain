"""Intended-behavior tests for the bounded symbolic/constraint contract."""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import unittest

from symbolic_reasoning import (CNF,CNFResult,Horn,HornResult,closure_oracle,
                                cnf_oracle,decode_request,infer,replay,satisfies,solve)
from native_symbolic import (encode_horn,encode_cnf,parse_horn,parse_cnf,source,FOOTER,
                             horn_fixtures,cnf_fixtures)
from native_memory import child_env
from reasoning_experiment import SEEDS,horn_cases,cnf_cases


class HornTests(unittest.TestCase):
    def test_empty_and_unseeded_cycle(self):
        p=Horn(2,(),(((0,),1),((1,),0)))
        self.assertEqual(infer(p),HornResult((),(),2,1))
        self.assertEqual(closure_oracle(p),())

    def test_backwards_chain_and_proof(self):
        p=Horn(4,(0,),(((2,),3),((1,),2),((0,),1)))
        want=HornResult((0,1,2,3),((1,2),(2,1),(3,0)),12,4)
        self.assertEqual(infer(p),want)
        self.assertEqual(replay(p,want),closure_oracle(p))

    def test_conjunction_is_not_disjunction(self):
        rules=(((0,1),2),((2,),3))
        self.assertEqual(infer(Horn(4,(0,),rules)).known,(0,))
        self.assertEqual(infer(Horn(4,(0,1),rules)).known,(0,1,2,3))

    def test_duplicates_self_edges_and_cycle(self):
        p=Horn(3,(0,),(((0,),0),((0,),1),((0,),1),((1,),0),((1,),2)))
        self.assertEqual(infer(p).steps,((1,1),(2,4)))
        self.assertEqual(closure_oracle(p),(0,1,2))

    def test_closed_proof_rejection(self):
        p=Horn(3,(0,),(((0,),1),((1,),2)))
        r=infer(p)
        for fake in (replace(r,steps=((2,1),(1,0))),
                     replace(r,steps=((1,0),),known=(0,1)),
                     replace(r,steps=((1,0),(2,0))),
                     replace(r,steps=((1,0),(1,0))),
                     replace(r,known=(0,1))):
            with self.subTest(fake=fake),self.assertRaises(ValueError):
                replay(p,fake)

    def test_horn_invalid_domain(self):
        for n,facts,rules in [(0,(),()),(33,(),()),(True,(),()),(2,(0,0),()),
                              (2,(1,0),()),(2,(2,),()),(2,(True,),()),
                              (2,(),(((),1),)),(2,(),(((0,0),1),)),
                              (2,(),(((1,0),1),)),(2,(),(((2,),1),)),
                              (2,(),(((0,),2),)),(2,(),(((0,),1),)*65)]:
            with self.subTest(n=n,facts=facts,rules=rules),self.assertRaises(ValueError):
                Horn(n,facts,rules)

    def test_capacity_and_generated_cases(self):
        fixtures=dict(horn_fixtures())
        p=fixtures["capacity"]
        r=infer(p)
        self.assertEqual((p.n,len(p.rules),len(r.steps),r.passes),(32,64,31,32))
        for seed in SEEDS:
            for p in horn_cases(seed):
                self.assertEqual(replay(p,infer(p)),closure_oracle(p))


class CNFTests(unittest.TestCase):
    def test_empty_conjunction_and_clause(self):
        self.assertEqual(solve(CNF(1,(),1)),CNFResult("SAT",0,1))
        self.assertEqual(solve(CNF(2,((),),4)),CNFResult("UNSAT",-1,4))

    def test_contradiction_and_budget_distinct(self):
        self.assertEqual(solve(CNF(2,((1,),(-1,)),4)),CNFResult("UNSAT",-1,4))
        self.assertEqual(solve(CNF(2,((1,),(-1,)),3)),CNFResult("UNKNOWN",-1,3))

    def test_minimal_witness_and_last_assignment(self):
        clauses=tuple((i,) for i in range(1,9))
        self.assertEqual(solve(CNF(8,clauses,255)),CNFResult("UNKNOWN",-1,255))
        self.assertEqual(solve(CNF(8,clauses,256)),CNFResult("SAT",255,256))
        self.assertTrue(satisfies(CNF(8,clauses,256),255))
        self.assertFalse(satisfies(CNF(8,clauses,256),254))

    def test_tautology_duplicate_negation(self):
        self.assertEqual(solve(CNF(2,((1,-1,1),(-2,)),4)),CNFResult("SAT",0,1))
        self.assertEqual(encode_cnf(CNF(2,((-1,2),()),4)),bytes([9,2,0,0,0,0]))

    def test_invalid_cnf(self):
        for args in [(0,(),1),(9,(),1),(2,(),0),(2,(),257),(2,(),True),
                     (2,((0,),),4),(2,((3,),),4),(2,((-3,),),4),
                     (2,((True,),),4),(2,((1,1,1,1),),4),(2,((1,),)*33,4)]:
            with self.subTest(args=args),self.assertRaises(ValueError):
                CNF(*args)

    def test_generated_exact_oracle(self):
        for seed in SEEDS:
            for p in cnf_cases(seed):
                self.assertEqual(solve(p),cnf_oracle(p))
        for _,p in cnf_fixtures():
            self.assertEqual(solve(p),cnf_oracle(p))


class TransportTests(unittest.TestCase):
    def test_closed_json_and_cli(self):
        raw=b'{"schema":"pinky.horn/v1","n":3,"facts":[0],"rules":[[[0],1],[[1],2]]}'
        p=decode_request(raw)
        self.assertEqual(infer(p).known,(0,1,2))
        with tempfile.TemporaryDirectory() as d:
            req=Path(d)/"problem.json"
            req.write_bytes(raw)
            script=Path(__file__).with_name("symbolic_reasoning.py")
            r=subprocess.run([sys.executable,"-B","-W","error",str(script),str(req)],
                             capture_output=True,text=True,timeout=10,env=child_env())
            self.assertEqual((r.returncode,r.stderr),(0,""))
            self.assertEqual(json.loads(r.stdout)["known"],[0,1,2])
            req.write_bytes(b'{"schema":"pinky.cnf/v1","n":1,"clauses":[[0]],"budget":1}')
            r=subprocess.run([sys.executable,"-B","-W","error",str(script),str(req)],
                             capture_output=True,text=True,timeout=10,env=child_env())
            self.assertEqual(r.returncode,2)
            self.assertEqual(r.stdout,"")

    def test_duplicate_unknown_malformed_and_size(self):
        for raw in [b'{"schema":"pinky.horn/v1","n":1,"n":1,"facts":[],"rules":[]}',
                    b'{"schema":"pinky.cnf/v1","n":1,"clauses":[],"budget":1,"extra":1}',
                    b'{"schema":"pinky.horn/v1","n":1,"facts":[],"rules":[[0,0]]}',
                    b' ' * 8193,b'[]',b'\xff',b'{"schema":']:
            with self.subTest(raw=raw[:50]),self.assertRaises(ValueError):
                decode_request(raw)

    @staticmethod
    def fake(body):
        return SimpleNamespace(returncode=0,stderr="",stdout=body+FOOTER+"0\n")

    def test_horn_report_requires_complete_proof(self):
        p=Horn(2,(0,),(((0,),1),))
        want="horn-v1\n2\n1\n0\nend\n2\n2\n1\n1\n"
        self.assertEqual(parse_horn(self.fake(want),p),infer(p))
        for bad in ["horn-v1\n2\nend\n1\n1\n1\n0\n",
                    want.replace("1\n0\nend","1\n1\nend"),
                    want.replace("end\n2\n2","end\n3\n2"),
                    want.replace("end","bad")]:
            with self.assertRaises(ValueError):
                parse_horn(self.fake(bad),p)

    def test_cnf_report_rejects_false_witness_and_fake_unsat(self):
        p=CNF(2,((1,),),2)
        self.assertEqual(parse_cnf(self.fake("cnf-v1\n1\n1\n2\n"),p),CNFResult("SAT",1,2))
        for bad in ["cnf-v1\n1\n0\n1\n","cnf-v1\n2\n-1\n2\n",
                    "cnf-v1\n3\n-1\n1\n","cnf-v1\n1\n1\n1\n"]:
            with self.assertRaises(ValueError):
                parse_cnf(self.fake(bad),p)

    def test_source_transport_is_closed_literal(self):
        a,b=encode_horn(Horn(2,(0,),(((0,),1),)))
        self.assertEqual((a,b),(bytes([1,0]),bytes([0,255,1])))
        self.assertIn('bytes "00ff01"',source("horn",a,b))
        with self.assertRaises(ValueError):
            source("cnf",b"",b"","injected",1)
        with self.assertRaises(ValueError):
            source("horn",b"x"*196,b"")


if __name__=="__main__":
    unittest.main()
