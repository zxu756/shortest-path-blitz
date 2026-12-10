"""CPU-time bench, measured the way the grader scores: user + system CPU of the whole process,
net of a do-nothing program run the same way.

  python3.13 tools/bench.py [--runs 7] [--kinds sparse,chain,...] prog.py [prog2.py ...]

Each program runs once per case per round, rounds interleaved; a case's time is the median of
its runs minus the median of the null program's. Prints one row per case and the total over the
ten hidden-test kinds. Cases come from tools/gen.py (seed 0) and are made in .work/ if missing.
"""
import argparse
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen  # noqa: E402

WORK = os.path.join(ROOT, '.work')
HIDDEN = ['smalls', 'noedge', 'sparse', 'chain', 'fanout', 'pairs', 'ties', 'road', 'many', 'mixed']


def case_path(kind):
    path = os.path.join(WORK, '%s-0.in' % kind)
    if not os.path.exists(path):
        rng = random.Random('%s-0' % kind)
        n, edges, queries = gen.KINDS[kind](rng)
        gen.write(path, n, edges, queries)
    return path


def cpu_of(prog, inp, outp):
    p = subprocess.Popen([sys.executable, '-P', '-s', prog, inp, outp],
                         env={'PYTHONHASHSEED': '0', 'PATH': os.environ.get('PATH', '')})
    _, status, ru = os.wait4(p.pid, 0)
    if status != 0:
        raise SystemExit('%s failed on %s' % (prog, inp))
    return ru.ru_utime + ru.ru_stime


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', type=int, default=7)
    ap.add_argument('--kinds', default=','.join(HIDDEN))
    ap.add_argument('--kit', help='also time the kit practice test p1-practice')
    ap.add_argument('progs', nargs='+')
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    null = os.path.join(WORK, 'null.py')
    open(null, 'w').close()
    kinds = a.kinds.split(',')
    cases = [(k, case_path(k)) for k in kinds]
    if a.kit:
        cases.append(('practice', os.path.join(a.kit, 'examples', 'input', 'p1-practice.in')))
    progs = [null] + a.progs
    times = {(p, c): [] for p in progs for c, _ in cases}
    outp = os.path.join(WORK, 'bench.out')
    for _ in range(a.runs):
        for c, inp in cases:
            for p in progs:
                times[(p, c)].append(cpu_of(p, inp, outp))
    names = [os.path.basename(p) for p in a.progs]
    print('%-9s %8s ' % ('case', 'null ms') + ' '.join('%14s' % n[:14] for n in names))
    totals = [0.0] * len(a.progs)
    for c, _ in cases:
        base = median(times[(null, c)])
        row = []
        for i, p in enumerate(a.progs):
            net = max(0.0, median(times[(p, c)]) - base)
            if c in HIDDEN:
                totals[i] += net
            row.append('%14.1f' % (net * 1000))
        print('%-9s %8.1f ' % (c, base * 1000) + ' '.join(row))
    print('%-9s %8s ' % ('TOTAL', '') + ' '.join('%14.1f' % (t * 1000) for t in totals))


if __name__ == '__main__':
    main()
