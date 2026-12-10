"""Predict the grader's cpu_us for one or more versions of the solver.

  docker run --rm --cpus 1 -v $PWD:/repo -w /repo python:3.13-slim@sha256:d98cc29d... \\
      python3 tools/simscore.py [--runs 15] [--kit <kit dir copied under the repo>] DIR [DIR ...]

Each DIR holds a main.py (and pairs.py if it uses one). Every program, and an empty one, runs once
per case per round, interleaved; for each case it takes the median CPU (user + system) and the
median minor page faults, net of the empty program's, and predicts

    grader ms = CPU_FACTOR * CPU ms + FAULT_MS * faults

The two constants were fitted by least squares to three official dev timings of this entry
(v3 139.1, v4 121.2, v7 114.4 ms) measured in this same image on an Apple M4 under colima; the fit
was within 6 ms of each, inside the official 90% intervals (about +-15 ms). It is a rough model:
the real grader runs gVisor (KVM platform), where fresh pages and syscalls cost far more than here.

Prints the dev set (the kit's 4 public examples, if --kit is given) and the ten hidden-test kinds
from tools/gen.py (seed 0), per case and in total.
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

CPU_FACTOR = 2.83
FAULT_MS = 0.0147
WORK = os.path.join(ROOT, '.work')
HIDDEN = ['smalls', 'noedge', 'sparse', 'chain', 'fanout', 'pairs', 'ties', 'road', 'many', 'mixed']


def case_path(kind):
    path = os.path.join(WORK, '%s-0.in' % kind)
    if not os.path.exists(path):
        n, edges, queries = gen.KINDS[kind](random.Random('%s-0' % kind))
        gen.write(path, n, edges, queries)
    return path


def run(prog, inp):
    p = subprocess.Popen([sys.executable, '-P', '-s', prog, inp, os.path.join(WORK, 'sim.out')],
                         env={'PYTHONHASHSEED': '0', 'PATH': os.environ.get('PATH', '')})
    _, status, ru = os.wait4(p.pid, 0)
    if status:
        raise SystemExit('%s failed on %s' % (prog, inp))
    return ru.ru_utime + ru.ru_stime, ru.ru_minflt


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', type=int, default=15)
    ap.add_argument('--kit')
    ap.add_argument('dirs', nargs='+')
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    null_dir = os.path.join(WORK, 'sim-null')
    os.makedirs(null_dir, exist_ok=True)
    open(os.path.join(null_dir, 'main.py'), 'w').close()
    progs = [os.path.join(d, 'main.py') for d in [null_dir] + a.dirs]
    cases = []
    if a.kit:
        src = os.path.join(a.kit, 'examples', 'input')
        cases += [('dev', name[:-3], os.path.join(src, name)) for name in sorted(os.listdir(src))]
    cases += [('hidden', k, case_path(k)) for k in HIDDEN]
    got = {(p, c[1]): [] for p in progs for c in cases}
    for _ in range(a.runs):
        for _, name, inp in cases:
            for p in progs:
                got[(p, name)].append(run(p, inp))
    names = [os.path.basename(os.path.normpath(d)) for d in a.dirs]
    print('%-12s ' % 'case' + ''.join('%26s' % n[:26] for n in names))
    print('%-12s ' % '' + ''.join('%26s' % 'cpu ms  faults  -> grader' for _ in names))
    for group in ('dev', 'hidden'):
        totals = [[0.0, 0, 0.0] for _ in names]
        rows = [c for c in cases if c[0] == group]
        for _, name, _ in rows:
            base_cpu = median([x[0] for x in got[(progs[0], name)]])
            base_flt = median([x[1] for x in got[(progs[0], name)]])
            cells = []
            for i, p in enumerate(progs[1:]):
                cpu = max(0.0, median([x[0] for x in got[(p, name)]]) - base_cpu) * 1000
                flt = max(0, median([x[1] for x in got[(p, name)]]) - base_flt)
                pred = CPU_FACTOR * cpu + FAULT_MS * flt
                totals[i][0] += cpu
                totals[i][1] += flt
                totals[i][2] += pred
                cells.append('%7.1f %7d %9.1f' % (cpu, flt, pred))
            print('%-12s ' % name[:12] + ''.join('%26s' % c for c in cells))
        if rows:
            print('%-12s ' % ('= ' + group) + ''.join('%26s' % ('%7.1f %7d %9.1f' % tuple(t)) for t in totals))
            print()


if __name__ == '__main__':
    main()
