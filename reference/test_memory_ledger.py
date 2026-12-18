"""Independent ledger behavior, persistence and rejection tests."""
from pathlib import Path
import json
import os
from contextlib import closing
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from memory_ledger import (DIMENSION, MAX_RECORDS, MAX_DB_BYTES, Hit, Ledger,
                           Record, choose, validate_query)
from memory_experiment import corpus, oracle
from native_memory import child_env, parse, source, FOOTER

ZERO, ONES = bytes(DIMENSION), bytes([1])*DIMENSION
SCRIPT = Path(__file__).with_name("memory_ledger.py")


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"memory.db"
        self.ledger = Ledger(self.path)
        self.ledger.create()

    def cli(self,*args):
        return subprocess.run([sys.executable,"-B","-W","error",str(SCRIPT),str(self.path),*args],
                              capture_output=True,text=True,timeout=10,env=child_env())

    def test_empty_and_never_replace(self):
        self.assertEqual(self.ledger.recall(ZERO)["hits"],[])
        before=self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            self.ledger.create()
        self.assertEqual(self.path.read_bytes(),before)

    def test_actual_cross_process_remember_recall(self):
        for key,value in [("0"*32,"-2147483648"),("0"*32,"2147483647"),("1"*32,"7")]:
            r=self.cli("remember",key,value)
            self.assertEqual((r.returncode,r.stderr),(0,""))
        r=self.cli("recall","?"*8+"0"*24,"--k","4","--max-errors","0")
        self.assertEqual((r.returncode,r.stderr),(0,""))
        result=json.loads(r.stdout)
        self.assertEqual(result["hits"],[{"id":1,"distance":0,"value":-2147483648},
                                        {"id":2,"distance":0,"value":2147483647}])
        self.assertEqual((result["compared"],result["audited"],result["known"]),(3,3,24))

    def test_threshold_rejection_and_stable_ties(self):
        self.ledger.remember_many([(ZERO,7),(ONES,-8),(ZERO,9)])
        self.assertEqual(self.ledger.recall(ZERO,4,0)["hits"],[Hit(0,1,7),Hit(0,3,9)])
        self.assertEqual(self.ledger.recall(bytes([0,1])*16,4,15)["hits"],[])
        self.assertEqual(self.ledger.recall(bytes([0,1])*16,4,16)["hits"],
                         [Hit(16,1,7),Hit(16,2,-8),Hit(16,3,9)])

    def test_invalid_writes_are_atomic(self):
        self.ledger.remember_many([(ZERO,3)])
        old=self.ledger.snapshot()
        for batch in [[(ONES,3),(b"bad",4)],[(ZERO,True)],[(ZERO,2**31)],
                      [(ZERO,-2**31-1)],[(bytes([2])*32,3)],[]]:
            with self.subTest(batch=batch):
                with self.assertRaises(ValueError):
                    self.ledger.remember_many(batch)
                self.assertEqual(old,self.ledger.snapshot())

    def test_invalid_cues_and_limits(self):
        for cue,k,limit in [(ZERO,0,0),(ZERO,5,0),(ZERO,True,0),(ZERO,1,-1),
                            (ZERO,1,33),(ZERO,1,False),(ZERO[:-1],1,0),
                            (bytes([2])*32,1,0),(bytes([2])*25+ZERO[:7],1,0),
                            (bytes([3])+ZERO[1:],1,0),(bytearray(ZERO),1,0)]:
            with self.subTest(cue=cue,k=k,limit=limit):
                with self.assertRaises(ValueError):
                    self.ledger.recall(cue,k,limit)
        # Eight known bits are admitted, threshold cannot exceed them.
        self.assertEqual(validate_query(ZERO[:8]+bytes([2])*24,4,8),8)

    def test_capacity_and_failed_batch(self):
        self.ledger.remember_many([(ZERO,x) for x in range(MAX_RECORDS-1)])
        before=self.ledger.snapshot()
        with self.assertRaises(ValueError):
            self.ledger.remember_many([(ONES,10),(ONES,11)])
        self.assertEqual(before,self.ledger.snapshot())
        self.assertEqual(self.ledger.remember_many([(ONES,12)]),[MAX_RECORDS])
        self.assertEqual(self.ledger.recall(ONES,4)["hits"],[Hit(0,MAX_RECORDS,12)])
        with self.assertRaises(ValueError):
            self.ledger.remember_many([(ZERO,3)])

    def test_modified_value_is_refused(self):
        self.ledger.remember_many([(ZERO,7)])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE items SET value=8 WHERE id=1")
        with self.assertRaisesRegex(ValueError,"record integrity"):
            self.ledger.recall(ZERO)
        with self.assertRaisesRegex(ValueError,"record integrity"):
            self.ledger.remember_many([(ONES,9)])

    def test_deleted_row_is_refused_even_if_last(self):
        self.ledger.remember_many([(ZERO,7),(ONES,8)])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM items WHERE id=2")
        with self.assertRaisesRegex(ValueError,"head/count"):
            self.ledger.snapshot()

    def test_wrong_schema_is_refused(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE noise (x)")
        with self.assertRaisesRegex(ValueError,"schema"):
            self.ledger.snapshot()

    def test_file_size_cap_and_missing(self):
        with self.path.open("ab") as f:
            f.truncate(MAX_DB_BYTES+1)
        with self.assertRaisesRegex(ValueError,"size"):
            self.ledger.snapshot()
        with self.assertRaises(FileNotFoundError):
            Ledger(self.path.with_name("missing.db")).snapshot()

    def test_crash_rollback_real_subprocess(self):
        self.ledger.remember_many([(ZERO,x) for x in range(128)])
        before=self.ledger.snapshot()
        # Force dirty-page spill from an uncommitted transaction then exit without closing.
        code=("import os,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); "
              "d.execute('PRAGMA cache_size=1'); d.execute('BEGIN IMMEDIATE'); "
              "d.execute('UPDATE items SET value=-99'); os._exit(71)")
        r=subprocess.run([sys.executable,"-B","-c",code,str(self.path)],
                          capture_output=True,text=True,timeout=10,env=child_env())
        self.assertEqual((r.returncode,r.stderr),(71,""))
        self.assertTrue(Path(str(self.path)+"-journal").exists())
        recovery=self.cli("recover")
        self.assertEqual((recovery.returncode,recovery.stderr),(0,""))
        self.assertEqual(self.ledger.snapshot(),before)
        self.assertFalse(Path(str(self.path)+"-journal").exists())

    def test_independent_ranked_oracle_and_negative_control(self):
        records,cues=corpus(11,64)
        self.ledger.remember_many((r.key,r.value) for r in records)
        for r,cue in zip(records,cues):
            result=self.ledger.recall(cue,4,6)
            self.assertEqual(result["hits"],oracle(records,cue))
            self.assertEqual((result["compared"],result["audited"],result["known"]),(64,64,24))
            self.assertLessEqual(result["retained"],4)

    def test_native_protocol_refuses_fake_result(self):
        record=Record(1,ZERO,4)
        from types import SimpleNamespace
        for output in [f"memory-v1\n1\n1\n0\n{FOOTER}0\n",
                       f"memory-v1\n1\n0\n1\n{FOOTER}0\n",
                       f"memory-v1\n1\n0\n0\n0\n0\n{FOOTER}0\n",
                       "anything"]:
            with self.assertRaises(ValueError):
                parse(SimpleNamespace(returncode=0,stderr="",stdout=output),(record,),2,0)
        self.assertEqual(parse(SimpleNamespace(returncode=0,stderr="",stdout=
                         f"memory-v1\n1\n0\n0\n{FOOTER}0\n"),(record,),2,0),[Hit(0,1,4)])
        with self.assertRaises(ValueError):
            source(ZERO, ZERO, "1; injected", 0)


if __name__=="__main__":
    unittest.main()
