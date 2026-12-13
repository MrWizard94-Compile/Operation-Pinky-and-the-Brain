"""One local entry point for CPU reproduction with no ambient PYTHONPATH."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/q) for q in ('reference','experiments/independent','experiments')]
AETHER = 'a8ce09e46d1bcfec0347fb5538ee69edb408bc80'
VM_HASH = '07353d61c2e36bb328239aae52fff0bac4eb21b0a9cbab14338258112dbeef61'


def quick(folder):
    from bounded import read_xz
    from million import dataset, packed, mse
    from precision import promote, load_master, visible
    from routing_trial import routing
    from scaling_oracle import oracle_predictions, trunc
    from scaled_neural import pack

    docs = ROOT/'docs'
    records = json.loads((docs/'PAGED-S4.json').read_text())
    print('Paged replay peak per process (MiB)',
          [round(max(max(r['peak_child_rss_kib'],r['peak_host_rss_kib']) for r in records[k])/1024,2)
           for k in ('replay','repeat')])
    for t in records['trials']:
        seed = t['seed']
        record = t['small']['runs'][-1]
        path = folder/'small.bin'
        raw = read_xz(docs/f'paged-{seed}-16-1.xz', limit=record['bytes'])
        if sha256(raw).hexdigest()!=record['digest']:
            raise ValueError('archived identity')
        path.write_bytes(raw)
        train, valid, held = dataset(seed)
        splits = train[:16],valid,held
        template = promote(packed(seed, 16, splits))
        model = load_master(path, template)
        rows = sum(splits, ())
        partial = [oracle_predictions(model.layout,visible(bank),rows) for bank in model.masters]
        scores = [trunc(sum(group),16) for group in zip(*partial,strict=True)]
        if sha256(pack(scores)).hexdigest()!=record['prediction_digest'] or mse(scores[32:],held)!=record['heldout']:
            raise AssertionError('reference predictions changed')
        print(f"Seed {seed} | recomputed small {record['heldout']:.8f} | recorded S4 {t['large']['runs'][-1]['heldout']:.8f}")
    print('Exhaustive routing', json.dumps(routing(),sort_keys=True))


def full(folder, aether, salt, study='fresh'):
    if study == 'stability':
        from link_precision import recovery as evaluate
    elif study == 'link':
        from link_precision import evaluate
    elif study == 'exchange':
        from exchange import evaluate
    else:
        from fresh import evaluate
    head = subprocess.check_output(['git','-C',str(aether),'rev-parse','HEAD'],text=True,timeout=10)
    if head.strip()!=AETHER:
        raise ValueError('use Aether at '+AETHER)
    source = (aether/'runtime/aether_vm.c').read_bytes()
    if sha256(source).hexdigest()!=VM_HASH:
        raise ValueError('interpreter source mismatch')
    vm = folder/'aether_vm'
    (folder/'vm.c').write_bytes(source)
    subprocess.run(['cc','-std=c99','-O2','-Wall','-Wextra','-Werror',str(folder/'vm.c'),'-o',str(vm)],
                   check=True,timeout=90)
    def emit(row):
        print(json.dumps(row,sort_keys=True,allow_nan=False),flush=True)
    evaluate(vm, aether/'seed/aether_seed.aeth', salt, folder, emit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--exchange',action='store_const',dest='study',const='exchange',
                      help='train matched cross-module networks')
    mode.add_argument('--links',action='store_const',dest='study',const='link',
                      help='compare Q12 and Q20 internal learning')
    mode.add_argument('--full',action='store_const',dest='study',const='fresh',
                      help='run frozen S4 and capacity trials on Linux')
    mode.add_argument('--stability',action='store_const',dest='study',const='stability',
                      help='test smaller steps on 10,001 neurons')
    parser.add_argument('--aether',type=Path,default=ROOT.parent/'Aether')
    parser.add_argument('--revision',help='original scoring commit, required before first publication')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        if args.study:
            report = args.study.upper()+'-RESULTS.json'
            if not args.revision and not (ROOT/'docs'/report).is_file():
                parser.error('supply the scoring commit with --revision before publication')
            salt = args.revision or json.loads((ROOT/'docs'/report).read_text())['revision']
            full(Path(work), args.aether.resolve(), salt, args.study)
        else:
            quick(Path(work))


if __name__=='__main__':
    main()
