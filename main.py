"""Shortest Path Blitz: exact shortest paths for many (s, t) queries on a sparse directed graph.

Reads /input/<id>.in, writes /output/<id>.out (or argv[1] -> argv[2] when given, for local tests).
One Dijkstra per distinct source, stopped once every target asked from that source is settled.
"""
import os
import sys
from _heapq import heappush, heappop


def main():
    argv = sys.argv
    if len(argv) > 2:
        inp, outp = argv[1], argv[2]
    else:
        name = os.listdir('/input')[0]
        inp = '/input/' + name
        outp = '/output/' + name[:-3] + '.out'
    with open(inp, 'rb') as f:
        vals = list(map(int, f.read().split()))
    n, m, q = vals[0], vals[1], vals[2]
    end = 3 + 3 * m
    qs = vals[end::2]
    qt = vals[end + 1::2]

    sh = n.bit_length()
    mask = (1 << sh) - 1
    adj = [[] for _ in range(n)]
    for u, v, w in zip(vals[3:end:3], vals[4:end:3], vals[5:end:3]):
        adj[u].append((w << sh) | v)

    # distinct (s, t) pairs, grouped by source
    groups = {}
    for s, t in set(zip(qs, qt)):
        g = groups.get(s)
        if g is None:
            groups[s] = [t]
        else:
            g.append(t)

    INF = 1 << 200
    answer = {}
    tmark = [-1] * n
    for s, targets in groups.items():
        for t in targets:
            tmark[t] = s
        left = len(targets)
        best = [INF] * n
        best[s] = s
        heap = [s]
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
        for t in targets:
            b = best[t]
            answer[(s, t)] = '-1' if b == INF else str(b >> sh)

    out = '\n'.join(map(answer.__getitem__, zip(qs, qt)))
    with open(outp, 'w') as f:
        f.write(out)
        f.write('\n')


main()
