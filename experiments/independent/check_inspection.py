"""Check SEF admission against the previously published epoch-six archive."""
import argparse
import json
from bounded import restore
from pathlib import Path
import tempfile

from sef_inspect import run, canonical


def check(sef):
    docs = Path(__file__).resolve().parents[2]/'docs'
    reference = json.loads((docs/'S4-PRECISION.json').read_text())['large']['q20']
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'model.bin'
        with path.open('wb') as stream:
            restore((docs/f's4-master-6-part{i}.xz' for i in (1, 2)), stream)
        record = run(sef,path,reference['digest'])
        if record['output']['epoch'] != 6:
            raise AssertionError('epoch')
        for actual, expected in zip(record['output']['groups'],reference['groups'],strict=True):
            if actual[4:] != expected['velocity']:
                raise AssertionError('group momentum')
        with path.open('r+b') as stream:
            stream.write(b'\0'*32)
        try:
            run(sef,path,reference['digest'])
        except RuntimeError as e:
            if e.args[0][2]['state'] != 'FAILED':
                raise
        else:
            raise AssertionError('damaged checkpoint admitted')
        print(canonical(record).decode())


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--sef',type=Path,required=True)
    check(p.parse_args().sef)
