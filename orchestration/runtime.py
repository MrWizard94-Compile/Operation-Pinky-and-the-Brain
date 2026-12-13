"""Trusted M8 launcher and local single-journal transport. No cognitive policy."""
from hashlib import sha256
import os
from pathlib import Path
import resource
import sqlite3
import subprocess
import time

ROOT = Path(__file__).resolve().parent
PIN = 'a8d9ec541bdff26c697c367536490dfbc7afc8b2'
ENV = {'PATH':'/usr/bin:/bin','LC_ALL':'C'}
HASHES = {
    'runtime/aether_vm.c':'07353d61c2e36bb328239aae52fff0bac4eb21b0a9cbab14338258112dbeef61',
    'seed/aether_seed.aeth':'7725d9f5bea1f4e892dba4e1f55b60bcf13dc362594f120699a5ed11985f2f51',
    'stdlib/sha256.ae':'ea83a4cd6bc32c8e786627fc44fa4342f877a77b6eae2060956b604070b76db3',
    'stdlib/event_stream.ae':'eb6ead9b0832afd4ba1015d22e41c44cb5a8b64c1da7630a3e42a1f95fd54add',
}
PROBES = ROOT.parent/'probes'/'aether'
READ_ONLY = bytes([7,0,3,2,2,6])


def digest(data):
    return sha256(data).hexdigest()


def pinned(base, name):
    with (base/name).open('rb') as stream:
        data = stream.read(1_000_001)
    if digest(data) != HASHES[name]:
        raise ValueError('source identity '+name)
    return data


def assemble(aether):
    # Same single-world composition as the accepted M7 consumer. No executable rewriting.
    def unit(file, begin, end):
        source = (PROBES/file).read_text(encoding='utf-8')
        return source[source.index('weave '+begin+' ['):source.index('weave '+end+' [')]

    def library(file):
        return pinned(aether,'stdlib/'+file).decode().split('\n',1)[1]

    return '\n'.join(('world executive_pilot', library('sha256.ae'), library('event_stream.ae'),
        unit('associative_memory.ae','validate_memory','rank_memory'),
        unit('scalar_graph.ae','scaled_mul','magnitude'),
        unit('corridor_sensors.ae','exact_memory_signal','project_sensor_frame'),
        unit('symbolic_constraints.ae','literal_holds','cnf_run'),
        (ROOT/'executive.ae').read_text(encoding='utf-8'))).encode()


def build(aether, work, *, comparison=False):
    aether = aether.resolve(strict=True)
    head = subprocess.check_output(['/usr/bin/git','-C',aether,'rev-parse','HEAD'],
                                   env=ENV,timeout=10).decode().strip()
    if head != PIN:
        raise ValueError('requires Aether '+PIN)
    (work/'vm.c').write_bytes(pinned(aether,'runtime/aether_vm.c'))
    (work/'seed.aeth').write_bytes(pinned(aether,'seed/aether_seed.aeth'))
    source = assemble(aether)
    if comparison:
        source += b'\n' + (ROOT/'cost.ae').read_bytes()
    (work/'pilot.ae').write_bytes(source)
    for command in (['/usr/bin/cc','-std=c99','-O2','-Wall','-Wextra','-Werror','vm.c','-o','vm'],
                    ['./vm','forge','seed.aeth','pilot.ae','pilot.aeth'],
                    ['./vm','verify','pilot.aeth']):
        subprocess.run(command, cwd=work, env=ENV, timeout=90, check=True, stdout=subprocess.DEVNULL)
    return {name:digest((work/name).read_bytes()) for name in ('vm.c','seed.aeth','pilot.ae','pilot.aeth')}


class Runtime:
    """Private workspace from build(). Each call starts a new grant-free VM."""
    entries = ('executive','direct')

    def __init__(self, work):
        self.work = work
        self.deadline = time.monotonic()+600
        self.calls = []

    def call(self, entry, data):
        if entry not in self.entries or type(data) is not bytes or len(data)>256:
            raise ValueError('transport denied')
        start = time.monotonic()
        if len(self.calls)>=700 or start>=self.deadline:
            raise TimeoutError('pilot budget')
        path = self.work/'input.bin'
        path.write_bytes(data)
        proc = subprocess.run(['./vm','call','pilot.aeth',entry,'input.bin'], cwd=self.work,
                              env=ENV, capture_output=True, timeout=min(30,self.deadline-start))
        elapsed = time.monotonic()-start
        proc.check_returncode()
        if proc.stderr or not 1<=len(proc.stdout)<=55:
            raise ValueError('invalid VM response')
        host = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        child = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        if max(host,child)>524288 or host+child>786432:
            raise MemoryError('RSS ceiling')
        self.calls.append((entry,len(data),len(proc.stdout),round(elapsed,7),host,child))
        return proc.stdout

    def execute(self, goal, through, previous=0, receipt=b'', policy=READ_ONLY):
        if len(policy)!=6 or len(goal)!=129:
            raise ValueError('envelope length')
        return self.call('executive',policy+bytes([through,previous])+goal+receipt)


def connect(path):
    db = sqlite3.connect(path,timeout=2,isolation_level=None)
    db.execute('PRAGMA synchronous=FULL')
    db.execute('CREATE TABLE IF NOT EXISTS commits (generation INTEGER PRIMARY KEY, payload BLOB NOT NULL)')
    return db


def commit(runtime, path, goal, expected, through, policy=READ_ONLY, *, interrupt=False, graph_receipt=None):
    """One private DB per goal. Caller retains a trusted last acknowledged generation."""
    db = connect(path)
    try:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT generation,substr(payload,1,56) FROM commits ORDER BY generation DESC LIMIT 1').fetchone()
        generation, prior = row or (0,b'')
        if generation != expected:
            raise ValueError('stale generation')
        result = runtime.execute(goal,through,generation,prior,policy)
        if len(result)==1 and result[0]:
            db.rollback()
            return result
        if (len(result)!=37+6*through or result[:4]!=bytes([0,1,goal[1],through])
                or sha256(goal+result[:-32]).digest()!=result[-32:]):
            raise ValueError('receipt integrity')
        if generation == through:
            if prior != result:
                raise ValueError('conflicting duplicate')
        else:
            db.execute('INSERT INTO commits VALUES (?,?)',(through,result))
        if graph_receipt is not None:
            if (generation, through) != (0,1) or type(graph_receipt)!=bytes or not 70<=len(graph_receipt)<=114:
                raise ValueError('graph attachment')
            db.execute('CREATE TABLE graph_result (generation INTEGER PRIMARY KEY, receipt BLOB NOT NULL)')
            db.execute('INSERT INTO graph_result VALUES (1,?)',(graph_receipt,))
        if interrupt:
            os._exit(73)
        db.commit()
        return result
    finally:
        db.close()
