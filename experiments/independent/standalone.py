"""Run identical Aether kernels via the pinned standalone AETH-v11 VM."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

from million import Tiles
from scaled_neural import child_env
from train import remaining

SEED = '7725d9f5bea1f4e892dba4e1f55b60bcf13dc362594f120699a5ed11985f2f51'
HOSTS = ('host weave read_bytes [borrow path: Text] -> Bytes\n'
         'host weave write_bytes [borrow path: Text, borrow body: Bytes] -> Whole\n')
ENTRY = '''weave main [] -> Whole:
  bind name <- "input.bin"
  bind destination <- "output.bin"
  bind data <- call read_bytes borrow name
  bind result <- call evaluate borrow data
  yield call write_bytes borrow destination borrow result
'''


def pure_source(source):
    # Remove only the two filesystem declarations and the exact CLI entry.
    # Every executable numerical weave remains byte-for-byte identical.
    if source.count(HOSTS) != 1 or not source.endswith(ENTRY):
        raise ValueError('unexpected Aether I/O wrapper')
    body = source[:-len(ENTRY)].replace(HOSTS, '')
    if 'host weave' in body:
        raise ValueError('standalone kernel must be pure')
    return body+'weave main [] -> Whole:\n  yield 0\n'


class Standalone(Tiles):
    def __init__(self, vm, seed, root, workers, tile):
        if sha256(seed.read_bytes()).hexdigest() != SEED:
            raise ValueError('compiler seed identity')
        if min(workers,tile) < 1:
            raise ValueError('invalid scheduling')
        self.cli, self.root = vm.resolve(), root.resolve()
        self.workers, self.tile = workers, tile
        self.artifacts = {}
        for name in ('tile','residual'):
            source = Path(__file__).with_name(name+'.ae').read_text()
            path = self.root/(name+'-pure.ae')
            path.write_text(pure_source(source), encoding='utf-8', newline='\n')
            artifact = path.with_suffix('.aeth')
            for args in (('forge',seed.resolve(),path,artifact),('verify',artifact)):
                subprocess.run([self.cli,*args],check=True,env=child_env(),timeout=60,
                               cwd=self.root,stdout=subprocess.DEVNULL)
            self.artifacts[name] = artifact

    def guest(self, name, payload, size, deadline):
        if len(payload)>1_000_000 or size>1_000_000:
            raise ValueError('standalone frame exceeds one megabyte')
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            path = Path(tmp)/'frame'
            path.write_bytes(payload)
            result = subprocess.run([self.cli,'call',self.artifacts[name],'evaluate',path],
                                    capture_output=True,env=child_env(),cwd=tmp,
                                    timeout=min(60,remaining(deadline)))
            if result.returncode or result.stderr or len(result.stdout)!=size:
                raise RuntimeError((name,result.returncode,result.stderr[:500],len(result.stdout),size))
            return result.stdout
