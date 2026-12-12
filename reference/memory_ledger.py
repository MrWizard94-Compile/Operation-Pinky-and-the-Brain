"""M2 bounded durable associations. Local trusted database; no arbitrary SQL."""
from __future__ import annotations

import argparse
from bisect import insort
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import struct

DIMENSION = 32
MAX_RECORDS = 512
MAX_DB_BYTES = 2 * 1024 * 1024
MAX_K = 4
VERSION = 1
ROOT = hashlib.sha256(b'pinky.memory-ledger/v1').digest()
META = ("CREATE TABLE meta (singleton INTEGER PRIMARY KEY CHECK(singleton=1), "
        "version INTEGER NOT NULL, count INTEGER NOT NULL, head BLOB NOT NULL)")
ITEMS = ("CREATE TABLE items (id INTEGER PRIMARY KEY, key BLOB NOT NULL, "
         "value INTEGER NOT NULL, digest BLOB NOT NULL)")


@dataclass(frozen=True)
class Record:
    id: int
    key: bytes
    value: int


@dataclass(frozen=True, order=True)
class Hit:
    distance: int
    id: int
    value: int


def validate_key(key):
    if type(key) is not bytes or len(key) != DIMENSION or any(b > 1 for b in key):
        raise ValueError("key must contain exactly 32 binary coordinates")
    return key


def validate_value(value):
    if type(value) is not int or not -(2**31) <= value < 2**31:
        raise ValueError("value must be a signed 32-bit integer")
    return value


def validate_query(cue, k, max_errors):
    if type(cue) is not bytes or len(cue) != DIMENSION or any(b > 2 for b in cue):
        raise ValueError("cue must contain exactly 32 ternary coordinates")
    known = DIMENSION - cue.count(2)
    if known < 8:
        raise ValueError("cue needs at least eight known bits")
    if type(k) is not int or not 1 <= k <= MAX_K:
        raise ValueError("k outside 1..4")
    if type(max_errors) is not int or not 0 <= max_errors <= known:
        raise ValueError("distance threshold outside observed coordinates")
    return known


def link(previous: bytes, record: Record) -> bytes:
    return hashlib.sha256(previous + struct.pack(">Ii", record.id, record.value)
                          + record.key).digest()


def choose(records, cue, k, max_errors):
    """Bounded top-k; every admitted key is scored, even if none match."""
    known = validate_query(cue, k, max_errors)
    hits = []
    count = 0
    for record in records:
        key = validate_key(record.key)
        distance = sum(a != b for a, b in zip(key, cue) if b != 2)
        count += 1
        if distance <= max_errors:
            insort(hits, Hit(distance, record.id, record.value))
            if len(hits) > k:
                hits.pop()
    return {"hits": hits, "compared": count, "known": known, "retained": len(hits)}


class Ledger:
    def __init__(self, path):
        self.path = Path(path).absolute()

    def create(self):
        # Exclusive creation avoids silently replacing an existing store.
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        try:
            with self._connection(write=True, creating=True) as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute(META)
                db.execute(ITEMS)
                db.execute("INSERT INTO meta VALUES (1, ?, 0, ?)", (VERSION, ROOT))
                db.commit()
        except BaseException:
            self.path.unlink(missing_ok=True)
            raise

    @contextmanager
    def _connection(self, *, write=False, creating=False):
        size = self.path.stat().st_size
        if size > MAX_DB_BYTES or (not creating and size == 0):
            raise ValueError("database size outside admitted envelope")
        mode = "rw" if write else "ro"
        db = sqlite3.connect(self.path.as_uri() + "?mode=" + mode, uri=True,
                             isolation_level=None, timeout=2)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            if write:
                if db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] != "delete":
                    raise ValueError("unsupported journal mode")
                db.execute("PRAGMA synchronous=FULL")
                page_size = db.execute("PRAGMA page_size").fetchone()[0]
                if db.execute(f"PRAGMA max_page_count={MAX_DB_BYTES // page_size}").fetchone()[0] > MAX_DB_BYTES // page_size:
                    raise ValueError("database page cap")
            else:
                db.execute("PRAGMA query_only=ON")
            yield db
        finally:
            # Explicit close rolls back an uncommitted transaction.
            db.close()

    @staticmethod
    def _verified(db):
        schema = db.execute("SELECT name, sql FROM sqlite_master ORDER BY name").fetchall()
        if schema != [('items', ITEMS), ('meta', META)]:
            raise ValueError("unsupported ledger schema")
        if db.execute("PRAGMA quick_check(1)").fetchall() != [('ok',)]:
            raise ValueError("SQLite integrity check failed")
        meta = db.execute("SELECT singleton, version, count, head FROM meta LIMIT 2").fetchall()
        if len(meta) != 1:
            raise ValueError("metadata cardinality")
        singleton, version, count, head = meta[0]
        if singleton != 1 or version != VERSION or type(count) is not int or not 0 <= count <= MAX_RECORDS:
            raise ValueError("metadata mismatch")
        previous = ROOT
        records = []
        for ident, key, value, digest in db.execute("SELECT id, key, value, digest FROM items ORDER BY id LIMIT ?", (MAX_RECORDS + 1,)):
            if ident != len(records) + 1 or ident > MAX_RECORDS:
                raise ValueError("record sequence or capacity")
            record = Record(ident, validate_key(key), validate_value(value))
            previous = link(previous, record)
            if digest != previous:
                raise ValueError("record integrity mismatch")
            records.append(record)
        if len(records) != count or previous != head:
            raise ValueError("ledger chain head/count mismatch")
        return tuple(records), previous

    def snapshot(self):
        with self._connection() as db:
            db.execute("BEGIN")
            records, head = self._verified(db)
            return records, head.hex()

    def recover(self):
        """Explicit local recovery: SQLite rolls back any hot journal before validation."""
        with self._connection(write=True) as db:
            db.execute("BEGIN IMMEDIATE")
            records, head = self._verified(db)
            return {"audited": len(records), "head": head.hex()}

    def remember_many(self, entries):
        # Limit iterable admission before exhausting or mutating the database.
        rows = []
        for key, value in entries:
            if len(rows) >= MAX_RECORDS:
                raise ValueError("write batch exceeds capacity")
            rows.append((validate_key(key), validate_value(value)))
        if not rows:
            raise ValueError("empty write batch")
        with self._connection(write=True) as db:
            db.execute("BEGIN IMMEDIATE")
            records, head = self._verified(db)
            if len(records) + len(rows) > MAX_RECORDS:
                raise ValueError("ledger capacity exceeded")
            ids = []
            for ident, (key, value) in enumerate(rows, len(records)+1):
                head = link(head, Record(ident, key, value))
                db.execute("INSERT INTO items VALUES (?, ?, ?, ?)", (ident, key, value, head))
                ids.append(ident)
            db.execute("UPDATE meta SET count=?, head=? WHERE singleton=1",
                       (len(records)+len(rows), head))
            db.commit()
            return ids

    def recall(self, cue, k=1, max_errors=0):
        validate_query(cue, k, max_errors)
        records, digest = self.snapshot()
        result = choose(records, cue, k, max_errors)
        return {**result, "audited": len(records), "head": digest}


def bits(text, *, erased=False):
    allowed = "01?" if erased else "01"
    if len(text) != DIMENSION or any(c not in allowed for c in text):
        raise ValueError("invalid bit string")
    return bytes(2 if c == '?' else int(c) for c in text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("recover")
    remember = sub.add_parser("remember")
    remember.add_argument("key")
    remember.add_argument("value", type=int)
    recall = sub.add_parser("recall")
    recall.add_argument("cue")
    recall.add_argument("--k", type=int, default=1)
    recall.add_argument("--max-errors", type=int, default=0)
    args = parser.parse_args()
    ledger = Ledger(args.database)
    try:
        if args.command == "init":
            ledger.create()
            result = {"created": True}
        elif args.command == "recover":
            result = ledger.recover()
        elif args.command == "remember":
            result = {"ids": ledger.remember_many([(bits(args.key), args.value)])}
        else:
            result = ledger.recall(bits(args.cue, erased=True), args.k, args.max_errors)
            result["hits"] = [vars(h) for h in result["hits"]]
        print(json.dumps(result, sort_keys=True))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(2, f"ledger refused: {exc}\n")


if __name__ == '__main__':
    main()
