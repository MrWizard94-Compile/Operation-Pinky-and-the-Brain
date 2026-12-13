"""Trusted storage adapter for a one-generation graph run in a private directory."""
from hashlib import sha256
import sqlite3

from persistent import read, write
from runtime import READ_ONLY, commit, connect


def initialize(root, scope):
    if (root/'worker').exists() or (root/'supervisor').exists():
        raise ValueError('existing execution')
    connect(root/'worker').close()
    write(root/'supervisor',scope[:140]+sha256(b'G1'+scope).digest()+bytes(3))


def observed(path):
    db = sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro',uri=True,timeout=2)
    try:
        db.execute('BEGIN')
        rows = db.execute('SELECT generation,substr(payload,1,44) FROM commits LIMIT 2').fetchall()
        present = db.execute("SELECT 1 FROM sqlite_master WHERE name='graph_result'").fetchone()
        if not rows and not present:
            return b'',b''
        if len(rows)!=1 or rows[0][0]!=1 or type(rows[0][1])!=bytes or len(rows[0][1])!=43 or not present:
            raise ValueError('worker pair')
        data = db.execute('SELECT generation,substr(receipt,1,115) FROM graph_result LIMIT 2').fetchall()
        if len(data)!=1 or data[0][0]!=1 or type(data[0][1])!=bytes or not 70<=len(data[0][1])<=114:
            raise ValueError('worker pair')
        return rows[0][1], data[0][1]
    finally:
        db.close()


def step(vm,root,scope,command):
    if not 174<=len(scope)<=229 or scope[5:11]!=READ_ONLY or scope[140:144]!=bytes([1,1,255,12]):
        raise ValueError('authority')
    state = read(root/'supervisor')
    if len(state)<175 or state[173]>1:
        raise ValueError('snapshot shape')
    end = 175+43*state[173]
    if not end<=len(state)<=end+114:
        raise ValueError('snapshot shape')
    record,proof = observed(root/'worker')
    legacy = (bytes([command])+scope[:140]+state[:140]+state[172:175]+
              bytes([int(bool(record))])+state[175:end]+record)
    packet = (bytes([len(scope)-140,len(state)-end])+scope[140:]+state[140:172]+
              legacy+state[end:]+proof)
    result = vm.native('bound_graph',packet)
    if len(result)<4 or result[0]>1:
        raise ValueError('native '+str(result[0]))
    updated = state[:172]+result[1:]
    if updated!=state:
        write(root/'supervisor',updated)
    return result


def dispatch(vm,root,scope,interrupt=False):
    state = read(root/'supervisor')
    if (state[:140]!=scope[:140] or state[172:]!=bytes([1,0,1]) or
            scope[5:11]!=READ_ONLY or scope[140:144]!=bytes([1,1,255,12])):
        raise ValueError('intent')
    receipt = vm.native('issue_graph',state[140:172]+scope)
    if not 70<=len(receipt)<=114 or receipt[:32]!=state[140:172]:
        raise ValueError('dispatch')
    result = commit(vm,root/'worker',scope[11:140],0,1,interrupt=interrupt,graph_receipt=receipt)
    if result[0]:
        raise ValueError('worker')
    return receipt
