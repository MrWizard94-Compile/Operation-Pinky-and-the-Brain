"""Offline admission and archive regressions. No checkout modifications."""
import io
import lzma
from pathlib import Path
import sys
import tarfile
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from bounded import restore, small_tar
from verified_sef import HASHES, PIN, verified_sources


def reject(fn):
    try:
        fn()
    except (ValueError, lzma.LZMAError):
        return
    raise AssertionError('invalid input admitted')


def check(root, sef):
    first = root/'first'
    second = root/'second'
    first.write_bytes(lzma.compress(b'a'*80))
    second.write_bytes(lzma.compress(b'b'*21))
    sink = io.BytesIO()
    reject(lambda: restore([first,second],sink,100))
    if len(sink.getvalue())>100:
        raise AssertionError('oversized output')
    if restore([first,second],io.BytesIO(),101)!=101:
        raise AssertionError('boundary rejection')
    data = first.read_bytes()
    for bad in (data+data, data[:-1], data+b'!', lzma.compress(b'x'*200000)):
        first.write_bytes(bad)
        reject(lambda: restore([first],io.BytesIO(),100))
    with tarfile.open(first,'w:xz') as archive:
        link = tarfile.TarInfo('bad')
        link.type = tarfile.SYMTYPE
        link.linkname = 'other'
        archive.addfile(link)
    def inspect():
        with small_tar(first):
            pass
    reject(inspect)
    if set(verified_sources(sef)) != set(HASHES):
        raise AssertionError('SEF module inventory')
    with patch('verified_sef.subprocess.run',return_value=SimpleNamespace(stdout='0'*40)):
        reject(lambda: verified_sources(sef))
    fake = root/'work'/'wpai-exec'
    fake.mkdir(parents=True)
    (fake/'execution_contracts.py').write_text("raise AssertionError('unexpected import')")
    with patch('verified_sef.subprocess.run',return_value=SimpleNamespace(stdout=PIN)):
        reject(lambda: verified_sources(root))
    print('PASS bounded archive, damaged input, revision and altered source controls')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        check(Path(temp), Path(sys.argv[1]))
