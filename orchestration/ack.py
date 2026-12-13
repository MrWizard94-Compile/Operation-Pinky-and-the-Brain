"""Read-only recovery for one outstanding M8 commit under a live supervisor."""
from dataclasses import dataclass
import sqlite3

from runtime import READ_ONLY


@dataclass(frozen=True)
class Pending:
    """Retain before dispatch. Never reconstruct this from the suspect database."""
    goal: bytes
    history: tuple[bytes, ...]

    def __post_init__(self):
        if type(self.goal) is not bytes or len(self.goal) != 129:
            raise ValueError('goal')
        if type(self.history) is not tuple or len(self.history) > 2:
            raise ValueError('history')
        for tick, receipt in enumerate(self.history, 1):
            if type(receipt) is not bytes or len(receipt) != 37+6*tick:
                raise ValueError('prefix')

    @property
    def tick(self):
        return len(self.history)+1


def reconcile(vm, path, pending, policy=READ_ONLY):
    """Return the verified next receipt. The caller alone advances its trusted state.

    Requires exclusive supervisor ownership and a stopped writer. Any exception
    leaves the intent unresolved, including SQLite errors and VM timeouts.
    """
    db = sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro',
                         uri=True, isolation_level=None, timeout=2)
    try:
        db.execute('BEGIN')
        snapshot = db.execute(
            'SELECT generation,substr(payload,1,56) FROM commits ORDER BY generation LIMIT 4'
        ).fetchall()
        if len(snapshot) != pending.tick:
            raise ValueError('unexpected generation')
        for tick, (generation, receipt) in enumerate(snapshot, 1):
            if generation != tick or type(receipt) is not bytes or len(receipt) != 37+6*tick:
                raise ValueError('journal shape')
            if tick < pending.tick and receipt != pending.history[tick-1]:
                raise ValueError('history mismatch')
            checked = vm.execute(pending.goal, tick, tick, receipt, policy)
            if checked != receipt:
                if len(checked) == 1:
                    raise ValueError('guest refusal '+str(checked[0]))
                raise ValueError('replay mismatch')
        return snapshot[-1][1]
    finally:
        db.close()
