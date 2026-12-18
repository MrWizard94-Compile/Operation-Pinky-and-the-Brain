"""Run in a disposable Aether checkout after applying Aether.patch.

Use the exact platform.yml revision and build vm before this check.
The check writes the seed in the disposable tree. Preserve the original
OPB checkout and run the workspace tests afterward."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
vm = Path('vm').resolve()
seed = Path('seed/aether_seed.aeth')
source = seed.with_suffix('.ae')


def run(*args, good=True):
    p = subprocess.run([vm,*args],capture_output=True,timeout=90)
    if (p.returncode == 0)!=good:
        raise ValueError((args,p.stdout,p.stderr))
    return p


with tempfile.TemporaryDirectory(dir='.') as tmp:
    root = Path(tmp)
    candidate = root/'candidate.aeth'
    again = root/'again.aeth'
    run('forge',seed,source,candidate)
    run('forge',candidate,source,again)
    if candidate.read_bytes()!=again.read_bytes():
        raise ValueError('seed mismatch')
    report = dict(seed=hashlib.sha256(candidate.read_bytes()).hexdigest(),cases=[])
    original = (here.parent/'convergence/branch.ae.txt').read_text()
    nested = original.replace('    bind y','    choose same x 1:\n      bind y')
    hoist = original.replace('  choose','  bind mutable y <- 0\n  choose').replace('    bind y','    revise y')
    for name,text,span in [('original',original,(5,5)),('nested',nested,(6,7)),
                           ('hoist',hoist,None)]:
        for modules in (False,True):
            path = root/(name+str(modules)+'.ae')
            out = path.with_suffix('.aeth')
            header = f'aether.seed-modules/v1\nentry src/main.ae\npackages 0\nunits 1\nunit src/main.ae main {len(text)}\nsource\n'
            path.write_bytes(((header if modules else '')+text).encode())
            options = ['--modules'] if modules else []
            p = run('forge',candidate,path,out,*options,good=span is None)
            if span:
                packet = json.loads(p.stderr.split(b'AETHER_SEED_ERROR:')[1])
                if out.exists() or packet['code']!='AE-SEED-020' or (packet['line'],packet['column'])!=span:
                    raise ValueError(packet)
            else:
                old = root/'legacy.aeth'
                run('forge',seed,path,old,*options)
                run('verify',out)
                if old.read_bytes()!=out.read_bytes() or run('run',out).stdout.strip()!=b'1':
                    raise ValueError(name)
            report['cases'].append([name,modules,span])
    units = json.loads(Path("gate-drill-view.project.json").read_text())["units"]
    header = f"aether.seed-modules/v1\nentry {units[0]['path']}\npackages 0\nunits {len(units)}\n"
    body = ""
    for unit in units:
        src = Path(unit['path']).read_text()
        header += f"unit {unit['path']} {unit['role']} {len(src)}\n"
        body += src
    path = root/'terminal.cat'
    path.write_bytes((header+'source\n'+body).encode())
    for compiler,output in [(candidate,out),(seed,old)]:
        run('forge',compiler,path,output,'--modules')
        run('verify',output)
        if run('run',output).stdout.strip()!=b'0':
            raise ValueError('terminal execution')
    if old.read_bytes()!=out.read_bytes():
        raise ValueError('Gate Drill parity')
    report["terminal"] = hashlib.sha256(out.read_bytes()).hexdigest()
    print(json.dumps(report))
    seed.write_bytes(candidate.read_bytes())
