"""Load only the four audited modules from the pinned SEF source snapshot."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from threading import RLock
from types import ModuleType

PIN = '586f3e060ed14c3e147a684bbbf3b72122bde106'
HASHES = {
    'execution_contracts': '97306b01a0fc53d2c5c1bc82f10edc14a60a4d988c7317e63f2ef074964d92bf',
    'execution_backends': '46bd3147299c18f53c0fe502dc1e4ed9795beaa810da73cbe0098a54062f9dd4',
    'execution_policy': '4ff3caf4ba4eb9f5b95a0a42af267742fa4d7f15b895baa9d01a27a3545e49e3',
    'execution_core': '21d255e0d8207208a9000834f7fa0798b3b10f06dfd010b6629de3bd752eedb2',
}
_loaded = {}
_lock = RLock()


def verified_sources(root):
    root = Path(root).resolve(strict=True)
    head = subprocess.run(['git', '-C', str(root), 'rev-parse', '--verify', 'HEAD'],
                          capture_output=True, check=True, text=True, timeout=10)
    if head.stdout.strip() != PIN:
        raise ValueError('SEF revision mismatch')
    sources = {}
    for name, expected in HASHES.items():
        path = root/'work'/'wpai-exec'/(name+'.py')
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError('SEF module path mismatch')
        with path.open('rb') as f:
            raw = f.read(512*1024+1)
        # Permit Git's Windows line-ending conversion only.
        data = raw.replace(b'\r\n', b'\n')
        if len(raw)>512*1024 or sha256(data).hexdigest() != expected:
            raise ValueError('SEF source mismatch: '+name)
        sources[name] = (path, data)
    return sources


def load_sef(root):
    # Do not add the checkout to sys.path or execute a neighboring bytecode cache.
    with _lock:
        sources = verified_sources(root)
        for name, (path, _) in sources.items():
            if name in sys.modules and (name not in _loaded or sys.modules[name] is not _loaded[name]
                                        or _loaded[name].__file__ != str(path)):
                raise ValueError('conflicting SEF import: '+name)
        if _loaded:
            if any(sys.modules.get(k) is not v for k,v in _loaded.items()):
                raise ValueError('incomplete SEF import')
            return
        try:
            for name, (path, data) in sources.items():
                module = ModuleType(name)
                module.__file__ = str(path)
                _loaded[name] = sys.modules[name] = module
                exec(compile(data, str(path), 'exec'), module.__dict__)
        except BaseException:
            for name in _loaded:
                sys.modules.pop(name, None)
            _loaded.clear()
            raise
