"""Extract unchanged OPB function bodies and qualify calls via seed catalog imports."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'orchestration'))
from runtime import ROOT, assemble, build
from seal_build import forge

pin = Path(sys.argv[1])
pilot = assemble(pin).decode()
marks = ['hex_nib','count_or','validate_memory','scaled_mul','exact_memory_signal',
         'literal_holds','field','main']
starts = [re.search(r'^(?:export )?weave '+k+r' ',pilot,re.M).start() for k in marks]
units = dict(zip(['crypto','events','memory','numeric','sensor','rules','executive'],
                 [pilot[i:j] for i,j in zip(starts,starts[1:])]))
for k in ('network','supervisor','binding'):
    units[k] = (ROOT/(k+'.ae')).read_text()
owners = {f:k for k,src in units.items() for f in re.findall(r'^(?:export )?weave (\w+) ',src,re.M)}
catalog = {}
for k,src in units.items():
    imports = set()
    def qualify(m):
        f = m.group(1)
        target = owners[f]
        if target==k:
            return m.group()
        imports.add(target)
        return f'call {target}.{f}'
    source = re.sub(r'\bcall (\w+)',qualify,src)
    if k!='binding':
        source = re.sub(r'^weave ','export weave ',source,flags=re.M)
    head = ''.join(f'import unit "lib/{x}.ae" as {x}\n' for x in sorted(imports))
    catalog[k] = f'world {k}\n\n'+head+'\n'+source
catalog['binding'] += '\n'+pilot[starts[-1]:]+'''
weave legacy [borrow packet: Bytes] -> Bytes:
  yield call executive.executive borrow packet
'''
header = f'aether.seed-modules/v1\nentry src/main.ae\npackages 0\nunits {len(units)}\n'
for name,src in catalog.items():
    ident = 'src/main.ae main' if name=='binding' else f'lib/{name}.ae lib'
    header += f'unit {ident} {len(src)}\n'
data = (header+'source\n'+''.join(catalog.values())).encode()
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    build(pin,work)
    (work/'graph.cat').write_bytes(data)
    print('units',len(units),'bytes',len(data),'digest',hashlib.sha256(data).hexdigest(),flush=True)
    subprocess.run(['./vm','forge','seed.aeth','graph.cat','units.aeth','--modules'],
                   cwd=work,check=True,timeout=90)
    subprocess.run(['./vm','verify','units.aeth'],cwd=work,check=True,timeout=30)
    def call(name,data):
        (work/'in').write_bytes(data)
        return subprocess.check_output(['./vm','call','units.aeth',name,'in'],cwd=work,timeout=30)
    data = json.loads((ROOT.parent/'docs/convergence/results.json').read_text())
    verified = 0
    for row in data['cases']:
        scope, before, worker = [bytes.fromhex(row[k]) for k in ('scope','before','worker')]
        if worker:
            if call('legacy',scope[5:11]+bytes([1,0])+scope[11:140])!=worker[:43]:
                raise ValueError('legacy receipt')
            if call('issue_graph',before[140:172]+scope)!=worker[43:]:
                raise ValueError('trace')
            verified += 1
        for command in (2,3):
            end = 175+43*before[173]
            legacy = (bytes([command])+scope[:140]+before[:140]+before[172:175]+
                      bytes([int(bool(worker))])+before[175:end]+worker[:43])
            packet = (bytes([len(scope)-140,len(before)-end])+scope[140:]+before[140:172]+
                      legacy+before[end:]+worker[43:])
            reply = call('bound_graph',packet)
            if len(reply)<4:
                raise ValueError(reply)
            if reply[1]!=2:
                break
            before = before[:172]+reply[1:]
        if reply.hex()!=row['result']:
            raise ValueError('supervisor')
    print('verified',verified,'terminal pairs and',len(data['cases']),'recovery states',
          hashlib.sha256((work/'units.aeth').read_bytes()).hexdigest())
