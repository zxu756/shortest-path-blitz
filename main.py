"""Shortest Path Blitz: exact shortest paths for many (s, t) queries on a sparse directed graph.

Reads /input/<id>.in, writes /output/<id>.out (or argv[1] -> argv[2] when given, for local tests).

- One Dijkstra per distinct source, stopped as soon as every target asked from it is settled.
- A heap entry is one int: (distance << sh) | node, so the heap compares plain ints and an edge
  is relaxed with one addition (edges are stored as (weight << sh) | head).
- No per-source arrays when there are many sources: source i's keys live in their own band
  [off_i, off_i + span), each band below the previous one, so values left by an earlier source
  compare as "not reached yet" without resetting anything.
- Answers are exact Python ints; the cyclic GC is off and the process ends with os._exit once
  the output file is closed, skipping teardown of the parsed graph.
"""
import os
import sys
import gc
from _heapq import heappush, heappop
from _operator import getitem


def main():
    gc.disable()
    argv = sys.argv
    if len(argv) > 2:
        inp, outp = argv[1], argv[2]
    else:
        name = os.listdir('/input')[0]
        inp = '/input/' + name
        outp = '/output/' + name[:-3] + '.out'
    with open(inp, 'rb') as f:
        vals = list(map(int, f.read().split()))
    n, m = vals[0], vals[1]
    end = 3 + 3 * m
    qs = vals[end::2]
    qt = vals[end + 1::2]

    if not m:
        out = '\n'.join(['0' if s == t else '-1' for s, t in zip(qs, qt)])
    else:
        sh = n.bit_length()
        mask = (1 << sh) - 1
        adj = [[] for _ in range(n)]
        for u, v, w in zip(vals[3:end:3], vals[4:end:3], vals[5:end:3]):
            adj[u].append((w << sh) | v)

        # targets per source: D[s] maps each distinct t asked from s to its answer string
        D = {}
        for s in set(qs):
            D[s] = {}
        for s, t in zip(qs, qt):
            D[s][t] = None

        nsrc = len(D)
        span = (sum(vals[5:end:3]) + 1) << sh     # every key of one source is below this
        reuse = nsrc > 16
        if reuse:
            off = nsrc * span
            best = [off] * n
        tmark = [-1] * n
        for s, d in D.items():
            if reuse:
                top = off
                off -= span
            else:
                off = 0
                top = span
                best = [span] * n
            for t in d:
                tmark[t] = s
            left = len(d)
            k = off + s
            best[s] = k
            heap = [k]
            while heap:
                k = heappop(heap)
                u = k & mask
                if k != best[u]:
                    continue
                if tmark[u] == s:
                    left -= 1
                    if not left:
                        break
                base = k - u
                for e in adj[u]:
                    nk = base + e
                    v = e & mask
                    if nk < best[v]:
                        best[v] = nk
                        heappush(heap, nk)
            for t in d:
                b = best[t]
                d[t] = str((b - off) >> sh) if b < top else '-1'
        out = '\n'.join(map(getitem, map(D.__getitem__, qs), qt))

    data = (out + '\n').encode()
    fd = os.open(outp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    while data:
        data = data[os.write(fd, data):]
    os.close(fd)


main()
os._exit(0)
