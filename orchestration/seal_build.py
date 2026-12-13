"""Opt-in Aether table generation and assembly. Nothing is installed upstream."""
import shutil
import subprocess
import time

from runtime import ENV, ROOT, build, digest, pinned

TABLE_BYTES = 4096*2 + 64*4


def forge(directory, name, source):
    (directory/(name+'.ae')).write_bytes(source)
    for args in (['forge', 'seed.aeth', name+'.ae', name+'.aeth'], ['verify', name+'.aeth']):
        subprocess.run(['./vm', *args], cwd=directory, env=ENV, check=True,
                       timeout=90, stdout=subprocess.DEVNULL)


def verify_tables(data, library):
    """Independent host test. The guest alone generates the lookup data."""
    if len(data) != TABLE_BYTES:
        raise ValueError('table size')
    for i in range(4096):
        x, y, z = i >> 8, (i >> 4) & 15, i & 15
        if data[i] != x ^ y ^ z or data[4096+i] != (x & y) ^ (~x & z):
            raise ValueError(('truth table', i))
    constants = library.split(b'weave k_hex_table [] -> Text:\n  yield "', 1)[1].split(b'"', 1)[0]
    if len(constants) != 512:
        raise ValueError('unexpected round constants')
    for i in range(64):
        start = 8192+4*i
        if int.from_bytes(data[start:start+4], 'little') != int(constants[8*i:8*i+8], 16):
            raise ValueError(('round constant', i))


def assemble_candidate(library, data):
    verify_tables(data, library)
    # Select whole, pinned weaves. Preserve rotations, padding, message schedule,
    # compressor, final encoding and all original callers verbatim.
    tables = []
    for name, values in (('xor_table', data[:4096]), ('and_table', data[4096:8192]),
                         ('k_hex_table', data[8192:])):
        tables.append(f'weave {name} [] -> Bytes:\n  yield bytes "{values.hex()}"\n'.encode())
    return b'\n'.join([library[:library.index(b'weave xor_table ')], *tables,
                       library[library.index(b'weave rotr32 '):library.index(b'weave xor3_32 ')],
                       (ROOT/'seal_words.ae').read_bytes(),
                       library[library.index(b'weave append_u32_be '):]])


def build_pair(aether, base, opt):
    base.mkdir()
    opt.mkdir()
    started = time.monotonic()
    original = build(aether, base)
    baseline_time = time.monotonic()-started
    started = time.monotonic()
    for name in ('vm', 'seed.aeth'):
        shutil.copy(base/name, opt/name)
    library = pinned(aether, 'stdlib/sha256.ae').split(b'\n', 1)[1]
    generator = b'\n'.join([b'world precompute', library, (ROOT/'seal_tables.ae').read_bytes(),
                             b'weave main [] -> Whole:\n  yield 0\n'])
    forge(opt, 'tables', generator)
    (opt/'empty.bin').write_bytes(b'')
    proc = subprocess.run(['./vm', 'call', 'tables.aeth', 'seal_tables', 'empty.bin'],
                          cwd=opt, env=ENV, check=True, capture_output=True, timeout=30)
    if proc.stderr:
        raise ValueError(proc.stderr)
    tables = proc.stdout
    source = (base/'pilot.ae').read_bytes()
    if source.count(library) != 1:
        raise ValueError('expected exactly one pinned library')
    candidate = source.replace(library, assemble_candidate(library, tables))
    # Fault injections for both nibble tables and the constant pack.
    for offset in (0, 4095, 4096, 8191, 8192, TABLE_BYTES-1):
        corrupt = bytearray(tables)
        corrupt[offset] ^= 1
        try:
            verify_tables(corrupt, library)
        except ValueError:
            continue
        raise AssertionError(('admitted damaged precomputation', offset))
    forge(opt, 'pilot', candidate)
    artifact = (opt/'pilot.aeth').read_bytes()
    return dict(stock=original, tables=digest(tables), generator=digest(generator),
                candidate_source=digest(candidate), candidate=digest(artifact),
                sizes=[(base/'pilot.aeth').stat().st_size, len(artifact)],
                stock_s=baseline_time, additional_s=time.monotonic()-started)
