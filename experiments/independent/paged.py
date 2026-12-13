"""Single-writer Q20 training. Page parameters, preserve the exact global Aether mean."""
from contextlib import contextmanager
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import os
import struct
import tempfile
import time

import numpy as np

from fine_experiment import cells
from precision import identity
from scaled_neural import PackedBanks, canonical
from train import remaining


@dataclass(frozen=True)
class Checkpoint:
    path: object
    digest: str
    epoch: int


def digest_file(path):
    checksum = sha256()
    with path.open('rb') as src:
        for piece in iter(lambda: src.read(262144), b''):
            checksum.update(piece)
    return checksum.hexdigest()


@contextmanager
def staged(path):
    """Leave the prior file intact until every bank and the reduction have passed."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as dst:
        try:
            yield dst
            dst.flush()
            os.fsync(dst.fileno())
            dst.close()
            os.replace(dst.name, path)
            if hasattr(os, 'O_DIRECTORY'):
                fd = os.open(path.parent, os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        finally:
            if os.path.exists(dst.name):
                os.unlink(dst.name)


class Pager:
    def __init__(self, engine, template, count, page):
        if min(count, page) < 1 or len(template.masters) != 1:
            raise ValueError('expected a single-bank template and positive sizes')
        self.engine, self.template = engine, template
        self.count, self.page = count, page
        contract = json.loads(identity(template))
        contract['count'] = count
        self.metadata = canonical(contract)
        self.width = template.masters.width

    def header(self, epoch):
        return struct.pack('<Q', epoch) + self.metadata

    def read_pages(self, src, checkpoint):
        header = self.header(checkpoint.epoch)
        signature = src.read(32)
        if src.read(len(header)) != header:
            raise ValueError('epoch or model identity')
        content = sha256(header)
        full = sha256(signature + header)
        for start in range(0, self.count, self.page):
            size = min(self.page, self.count-start) * 8 * self.width
            data = src.read(size)
            if len(data) != size:
                raise ValueError('truncated page')
            content.update(data)
            full.update(data)
            yield start, replace(self.template, epoch=checkpoint.epoch,
                                 masters=PackedBanks(data, self.width))
        if src.read(1) or signature != content.digest() or full.hexdigest() != checkpoint.digest:
            raise ValueError('checkpoint integrity')

    def _pass(self, checkpoint, rows, deadline, train=(), errors=(), dst=None):
        if bool(train) != (dst is not None) or not rows or len(train) != len(errors):
            raise ValueError('invalid training pass')
        # int64 also prevents overflow in the host cross-check of the global sum.
        partials = np.empty((self.count, len(rows)), dtype=np.int64)
        phases = dict(dispatch_s=0., verify_s=0., prepare_s=0., tile_calls=0)
        updated = 0
        if dst is not None:
            header = self.header(checkpoint.epoch+1)
            dst.write(bytes(32)+header)
            content = sha256(header)
        with checkpoint.path.open('rb') as src:
            # Authenticate before execution, then check again on the exact bytes consumed.
            for _ in self.read_pages(src, checkpoint):
                pass
            src.seek(0)
            for start, model in self.read_pages(src, checkpoint):
                banks, predictions, times = self.engine.compute_banks(model, rows, deadline, train, errors)
                partials[start:start+len(banks)] = predictions
                for field in phases:
                    phases[field] += times[field]
                if dst is not None:
                    dst.write(banks.data)
                    content.update(banks.data)
                    after = replace(model, masters=banks)
                    updated += int(np.count_nonzero(cells(model)[:, 0] != cells(after)[:, 0]))
        t = time.monotonic()
        values, residuals = self.engine.reduce(partials, rows, deadline)
        phases.update(reduction_s=time.monotonic()-t, updated=updated, partial_bytes=partials.nbytes)
        if dst is not None:
            dst.seek(0)
            dst.write(content.digest())
            dst.flush()
            dst.seek(0)
            full = sha256()
            for piece in iter(lambda: dst.read(262144), b''):
                full.update(piece)
            candidate = Checkpoint(checkpoint.path, full.hexdigest(), checkpoint.epoch+1)
            dst.seek(0)
            for _ in self.read_pages(dst, candidate):
                pass
        else:
            candidate = checkpoint
        remaining(deadline)
        return candidate, values, residuals, phases

    def train(self, source, rows, batch, destinations, seconds=1200):
        """Use a fresh verified inference after restart. Carry errors only within this chain."""
        if not 0 < batch <= len(rows) or seconds <= 0:
            raise ValueError('invalid batch or budget')
        start = time.monotonic()
        current, values, errors, phases = self._pass(source, rows, start+seconds)
        yield current, values, phases, time.monotonic()-start
        for path in destinations:
            start = time.monotonic()
            with staged(path) as dst:
                next_state, values, errors, phases = self._pass(
                    current, rows, start+seconds, rows[:batch], errors[:batch], dst)
                current = replace(next_state, path=path)
            if digest_file(path) != current.digest:
                raise ValueError('publication integrity')
            yield current, values, phases, time.monotonic()-start
