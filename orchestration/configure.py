"""M8 graph adapter. Trusted policy is independent of task bytes."""
from persistent import read, write

# Kind, first source, second source, priority. Version is added by describe.
BASE = [(1,0,0,2), (2,0,0,1), (3,1,2,0), (5,3,0,2)]
GRAPHS = {
    'retry': BASE+[(6,4,0,0), (5,5,0,0), (7,4,6,0)],
    'branch': BASE+[(4,3,0,0), (5,5,0,0), (7,4,6,1),
                    (6,7,0,0), (5,8,0,0), (7,7,9,0)],
    'solve': [(8,0,0,0), (5,1,0,0)],
}


def describe(tasks):
    return b''.join(bytes((1,*task)) for task in tasks)


def execute(vm, goal, clauses, descriptors, *, allow_search=False, cancel=255, budget=12,
            path=None, replay=False):
    if type(allow_search) is not bool or len(goal)!=129 or len(clauses)!=24:
        raise ValueError('request')
    if len(descriptors)%5 or not 5<=len(descriptors)<=60:
        raise ValueError('descriptor length')
    header = bytes((1,allow_search,cancel,budget,len(descriptors)//5))
    request = header+goal+clauses+descriptors
    if replay:
        saved = read(path)
        if saved[:len(request)] != request:
            raise ValueError('scope changed')
    answer = vm.native('network',request)
    if replay:
        if saved != request+answer:
            raise ValueError('replay mismatch')
    elif path is not None and answer[0] in (0,71):
        if path.exists():
            raise ValueError('existing run')
        write(path,request+answer)
    return answer


def resume(vm, goal, clauses, descriptors, path, *, allow_search=False):
    """Explicit new allowance of 12 tasks, same grant, no pending cancellation."""
    if type(allow_search) is not bool or len(goal)!=129 or len(clauses)!=24:
        raise ValueError('request')
    if len(descriptors)%5 or not 5<=len(descriptors)<=60:
        raise ValueError('descriptor length')
    saved = read(path)
    if (saved[:3] != bytes([1,allow_search,255]) or
            saved[4:158+len(descriptors)] != bytes([len(descriptors)//5])+goal+clauses+descriptors):
        raise ValueError('scope changed')
    return vm.native('resume_tasks',saved)
