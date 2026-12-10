"""Duel checker: main.py against slow independent answers.

  python3.13 tools/check.py [--main main.py] [--small 3000] [--large] [--kit <kit dir>]

--small N   N random tiny cases (self-loops, parallel edges, weights of 0, weights near 10^12),
            main.py run in-process, answers checked against Bellman-Ford (tools/brute.py).
--large     every large kind in tools/gen.py, main.py run as its own process, checked against a
            plain dict-and-tuple Dijkstra with no early stop.
--kit DIR   the kit's public examples, checked against examples/reference/*.out.
Work files go in .work/ (git-ignored). Exit 1 on the first mismatch, with the case kept.
"""
import argparse
import os
import random
import runpy
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import brute  # noqa: E402
import gen  # noqa: E402

WORK = os.path.join(ROOT, '.work')
LARGE = ['sparse', 'chain', 'fanout', 'pairs', 'ties', 'road', 'many', 'mixed', 'smalls', 'noedge', 'max']


def lines(path):
    with open(path, 'rb') as f:
        return f.read().decode().split()


class Exited(Exception):
    pass


def fake_exit(code):
    raise Exited(code)


def run_inproc(main, inp, outp):
    """Run main.py in this process; its closing os._exit(0) is turned into an exception."""
    saved, real_exit = sys.argv, os._exit
    sys.argv = [main, inp, outp]
    os._exit = fake_exit
    try:
        runpy.run_path(main, run_name='__main__')
    except Exited as e:
        if e.args[0] != 0:
            raise
    finally:
        sys.argv = saved
        os._exit = real_exit


def run_proc(main, inp, outp):
    subprocess.run([sys.executable, '-P', '-s', main, inp, outp], check=True)


def fail(msg, inp):
    print('MISMATCH', msg, 'case kept at', inp)
    sys.exit(1)


def check_small(main, count, seed):
    inp = os.path.join(WORK, 'small.in')
    outp = os.path.join(WORK, 'small.out')
    for i in range(count):
        rng = random.Random('check-%d-%d' % (seed, i))
        n, edges, queries = (gen.small if i % 3 else gen.medium)(rng)
        gen.write(inp, n, edges, queries)
        want = ['%d' % a for a in brute.bellman_ford(n, edges, queries)]
        run_inproc(main, inp, outp)
        got = lines(outp)
        if got != want:
            fail('small case %d: got %s want %s' % (i, got[:10], want[:10]), inp)
    print('small: %d cases agree with Bellman-Ford' % count)


def check_large(main, seeds):
    for kind in LARGE:
        for seed in range(seeds):
            inp = os.path.join(WORK, '%s-%d.in' % (kind, seed))
            outp = os.path.join(WORK, '%s-%d.out' % (kind, seed))
            if not os.path.exists(inp):
                rng = random.Random('%s-%d' % (kind, seed))
                n, edges, queries = gen.KINDS[kind](rng)
                gen.write(inp, n, edges, queries)
            n, edges, queries = brute.parse(open(inp, 'rb').read())
            want = ['%d' % a for a in brute.dijkstra_plain(n, edges, queries)]
            run_proc(main, inp, outp)
            got = lines(outp)
            if got != want:
                bad = next(i for i in range(min(len(got), len(want))) if got[i] != want[i]) if len(got) == len(want) else -1
                fail('%s seed %d: %d lines vs %d, first bad line %d' % (kind, seed, len(got), len(want), bad), inp)
            print('large %-7s seed %d: %d answers agree' % (kind, seed, len(want)))


def check_kit(main, kit):
    src = os.path.join(kit, 'examples', 'input')
    ref = os.path.join(kit, 'examples', 'reference')
    for name in sorted(os.listdir(src)):
        inp = os.path.join(src, name)
        outp = os.path.join(WORK, name[:-3] + '.out')
        run_proc(main, inp, outp)
        if lines(outp) != lines(os.path.join(ref, name[:-3] + '.out')):
            fail('kit example ' + name, inp)
        print('kit %-12s agrees with the reference' % name[:-3])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--main', default=os.path.join(ROOT, 'main.py'))
    ap.add_argument('--small', type=int, default=0)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--large', action='store_true')
    ap.add_argument('--seeds', type=int, default=1)
    ap.add_argument('--kit')
    ap.add_argument('--force-pairs', action='store_true',
                    help='check a copy of main.py that always takes the bidirectional pair path')
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    if a.force_pairs:
        src_dir = os.path.dirname(os.path.abspath(a.main))
        src = open(a.main).read()
        cond = 'if npairs <= 64 and npairs * 64 < n:'
        if src.count(cond) != 1:
            raise SystemExit('cannot find the pair-path condition in ' + a.main)
        a.main = os.path.join(WORK, 'main_forced_pairs.py')
        with open(a.main, 'w') as f:
            f.write(src.replace(cond, 'if True:'))
        with open(os.path.join(WORK, 'pairs.py'), 'w') as f:      # main.py execs its neighbour
            f.write(open(os.path.join(src_dir, 'pairs.py')).read())
        print('checking', a.main, '(bidirectional pair path forced)')
    if a.kit:
        check_kit(a.main, a.kit)
    if a.small:
        check_small(a.main, a.small, a.seed)
    if a.large:
        check_large(a.main, a.seeds)


if __name__ == '__main__':
    main()
