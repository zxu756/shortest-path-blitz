"""Shortest Path Blitz: exact shortest paths for many (s, t) queries on a sparse directed graph.

Reads /input/<id>.in, writes /output/<id>.out (or argv[1] -> argv[2] when given, for local tests).

- Parsing: the input goes through _json's C scanner 64 KB at a time (spaces and LFs turned into
  commas), so no bytes token is made per number and freed chunks are reused for the next one.
- One Dijkstra per distinct source, stopped as soon as every target asked from it is settled.
- A heap entry is one int: (distance << sh) | node; the edge u -> v is stored as
  (weight << sh) + v - u, so relaxing it is one addition to the settled key. The smallest improved neighbour of a settled node is kept out
  of the heap and goes back in with heappushpop, which hands it straight back when it is the
  next node to settle (chains, grids).
- Many sources: source i's keys live in their own band [off_i, off_i + span), each band below the
  previous one, so values an earlier source left behind read as "not reached" with no reset.
- Answers are exact Python ints. GC off; os._exit once the output file is closed.
"""
import os
import sys
import gc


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
        raw = f.read()
    if raw[-1] != 10:
        raw += b'\n'
    size = len(raw)
    nl = raw.find(b'\n')
    n, m, q = map(int, raw[:nl].split())
    if not m:
        # no edges: t is reached only when t == s; numbers have no leading zeros, so equal
        # tokens are equal nodes and nothing needs converting or importing
        vv = raw[nl + 1:].split()
        write(outp, '\n'.join(['0' if s == t else '-1' for s, t in zip(vv[0::2], vv[1::2])]))
        return

    from _json import make_scanner
    ctx = type('C', (), {'strict': False, 'object_hook': None, 'object_pairs_hook': None,
                         'parse_float': float, 'parse_int': int, 'parse_constant': None})
    scan = make_scanner(ctx)
    sh = n.bit_length()
    mask = (1 << sh) - 1
    adj = [[] for _ in range(n)]
    need = 3 * m            # edge values still to come
    qv = []
    wsum = 0
    pos = nl + 1
    while pos < size:
        e = raw.find(b'\n', pos + 65536)
        if e < 0:
            e = size - 1
        vv = scan('[' + raw[pos:e].replace(b' ', b',').replace(b'\n', b',').decode() + ']', 0)[0]
        pos = e + 1
        if need:
            if len(vv) > need:
                qv += vv[need:]
                vv = vv[:need]
            need -= len(vv)
            ws = vv[2::3]
            wsum += sum(ws)
            for u, v, w in zip(vv[0::3], vv[1::3], ws):
                adj[u].append((w << sh) + v - u)
        else:
            qv += vv
    qs = qv[0::2]
    qt = qv[1::2]

    from _heapq import heappush, heappop, heappushpop
    from _operator import getitem
    # targets per source: D[s] maps each distinct t asked from s to its answer string
    D = {}
    for s in set(qs):
        D[s] = {}
    for s, t in set(zip(qs, qt)) if q > n else zip(qs, qt):    # many repeats: dedupe in C
        D[s][t] = None

    nsrc = len(D)
    span = (wsum + 1) << sh       # every key of one source is below this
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
        heap = []
        while True:
            u = k & mask
            if k == best[u]:
                if tmark[u] == s:
                    left -= 1
                    if not left:
                        break
                nxt = None
                for e in adj[u]:
                    nk = k + e
                    v = nk & mask
                    if nk < best[v]:
                        best[v] = nk
                        if nxt is None:
                            nxt = nk
                        elif nk < nxt:
                            heappush(heap, nxt)
                            nxt = nk
                        else:
                            heappush(heap, nk)
                if nxt is not None:
                    k = heappushpop(heap, nxt)
                    continue
            if not heap:
                break
            k = heappop(heap)
        for t in d:
            b = best[t]
            d[t] = str((b - off) >> sh) if b < top else '-1'
    write(outp, '\n'.join(map(getitem, map(D.__getitem__, qs), qt)))


def write(outp, out):
    data = (out + '\n').encode()
    fd = os.open(outp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    while data:
        data = data[os.write(fd, data):]
    os.close(fd)


main()
os._exit(0)
