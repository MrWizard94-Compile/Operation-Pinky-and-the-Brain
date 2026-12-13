"""Local transport for pinned extensions and a single exclusive supervisor."""
import os
from pathlib import Path
from hashlib import sha256
import sqlite3
import subprocess
import time
from cost import check_limits
from runtime import ROOT, ENV, READ_ONLY, Runtime, build, digest
from seal_build import forge


def compile_guest(aether, work, module):
    if module not in ('supervisor', 'network'):
        raise ValueError('module')
    stock = build(aether, work)
    source = (work/'pilot.ae').read_bytes()+b'\n'+(ROOT/(module+'.ae')).read_bytes()
    forge(work, 'extended', source)
    return [stock['pilot.aeth'], digest(source), digest((work/'extended.aeth').read_bytes())]


class Guest(Runtime):
    def native(self, entry, packet):
        graph = entry in ('issue_graph','bound_graph')
        if (not graph and entry not in ('supervise', 'network', 'enumerate_config', 'resume_tasks')) or len(packet)>(768 if graph else 600):
            raise ValueError('transport')
        start = time.monotonic()
        check_limits(self)
        if len(self.calls) >= 700:
            raise TimeoutError('call budget')
        (self.work/'input.bin').write_bytes(packet)
        p = subprocess.run(['./vm','call','extended.aeth',entry,'input.bin'], cwd=self.work,
                           capture_output=True, env=ENV, check=True, timeout=30)
        if p.stderr or not 1 <= len(p.stdout) <= 256:
            raise ValueError('response')
        self.calls.append((entry,len(packet),len(p.stdout),time.monotonic()-start,*check_limits(self)))
        return p.stdout


def write(path, data):
    if len(data)>600:
        raise ValueError('snapshot capacity')
    db = sqlite3.connect(path, timeout=2)
    try:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE IF NOT EXISTS snapshot (id INTEGER PRIMARY KEY, data BLOB)')
        db.execute('INSERT OR REPLACE INTO snapshot VALUES(1,?)',(data+sha256(data).digest(),))
        db.commit()
    finally:
        db.close()


def read(path):
    db = sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro',uri=True,timeout=2)
    try:
        records = db.execute('SELECT id,substr(data,1,633) FROM snapshot LIMIT 2').fetchall()
        if len(records)!=1 or records[0][0]!=1:
            raise ValueError('snapshot')
        data = records[0][1]
        if type(data)!=bytes or not 32<len(data)<=632 or sha256(data[:-32]).digest()!=data[-32:]:
            raise ValueError('damage')
        return data[:-32]
    finally:
        db.close()


def transition(vm, root, request, command):
    if len(request)!=140 or request[5:11]!=READ_ONLY:
        raise ValueError('authority')
    state = read(root/'supervisor')
    if len(state)<143:
        raise ValueError('state')
    db = sqlite3.connect((root/'worker').resolve(strict=True).as_uri()+'?mode=ro', uri=True)
    try:
        rows = db.execute('SELECT generation,substr(payload,1,56) FROM commits ORDER BY generation LIMIT 4').fetchall()
    finally:
        db.close()
    if len(rows)>3 or any(k!=i or type(b)!=bytes or len(b)!=37+6*i
                          for i,(k,b) in enumerate(rows,1)):
        raise ValueError('journal')
    packet = (bytes([command])+request+state[:143]+bytes([len(rows)])+
              state[143:]+b''.join(b for _,b in rows))
    response = vm.native('supervise', packet)
    if response[0] not in (0,1) or len(response)<4:
        raise ValueError('native '+str(response[0]))
    updated = request+response[1:]
    if updated!=state:
        write(root/'supervisor',updated)
    return response
