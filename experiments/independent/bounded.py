"""Bound the compressed input, XZ decoder and aggregate restored bytes separately."""
from contextlib import contextmanager
import io
import lzma
from pathlib import Path
import sys
import tarfile

LIMIT = 32 * 1024**2
CHUNK = 64 * 1024


def restore(paths, sink, limit=LIMIT):
    if not 0 < limit <= LIMIT:
        raise ValueError('invalid output limit')
    total = compressed = 0
    for index, path in enumerate(paths):
        if index >= 2:
            raise ValueError('at most two checkpoint parts')
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=96*1024**2)
        with Path(path).open('rb') as src:
            while not decoder.eof:
                data = b''
                if decoder.needs_input:
                    data = src.read(CHUNK)
                    compressed += len(data)
                    if not data or compressed > LIMIT:
                        raise ValueError('truncated or oversized archive')
                block = decoder.decompress(data, max_length=min(CHUNK, limit-total+1))
                total += len(block)
                if total > limit:
                    raise ValueError('decompression limit')
                if sink.write(block) != len(block):
                    raise OSError('short write')
            if decoder.unused_data or src.read(1):
                raise ValueError('trailing or concatenated stream')
    if not total:
        raise ValueError('empty archive')
    return total


def read_xz(*paths, limit=LIMIT):
    result = io.BytesIO()
    restore(paths, result, limit)
    return result.getvalue()


@contextmanager
def small_tar(path):
    # The published small models are flat, uniquely named regular files.
    raw = read_xz(path, limit=4*1024**2)
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as archive:
        seen = set()
        for item in archive:
            if (len(seen) >= 64 or item.name in seen or not item.isreg() or item.issparse()
                    or not 0 < item.size <= 131072 or '/' in item.name or '\\' in item.name):
                raise ValueError('unexpected small checkpoint member')
            seen.add(item.name)
        yield archive


if __name__ == '__main__':
    # Validate all parts before emitting any bytes to the command-line caller.
    sys.stdout.buffer.write(read_xz(*sys.argv[1:]))
