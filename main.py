"""Shortest Path Blitz: exact shortest paths for many (s, t) queries on a sparse directed graph.

Reads /input/<id>.in, writes /output/<id>.out (or argv[1] -> argv[2] when given, for local tests).

- Parsing: the input is read 32 KB at a time and each run of whole lines goes through _json's
  C scanner (spaces and LFs turned into commas): no bytes token per number, no copy of the whole
  file, and each chunk's memory is reused by the next, so few fresh pages are touched.
- One Dijkstra per distinct source over its whole reach. No early stop: on these graphs the
  last target asked is near the end of the reach (or unreachable), and a per-settle target
  check cost 5-15% of the search; the rules bound the total reach at 160,000.
- A heap entry is one int: (distance << sh) | node; the edge u -> v is stored as
  (weight << sh) + v - u, so relaxing it is one addition to the settled key. The smallest improved neighbour of a settled node is kept out
  of the heap and goes back in with heappushpop, which hands it straight back when it is the
  next node to settle (chains, grids).
- A node with no edge out is never pushed: with no early stop its best value is final at the end.
- Many sources: source i's keys live in their own band [off_i, off_i + span), each band below the
  previous one, so values an earlier source left behind read as "not reached" with no reset.
- Few distinct (s, t) pairs on a large graph: a bidirectional Dijkstra per pair instead.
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
    fd = os.open(inp, os.O_RDONLY)
    rest = os.read(fd, 32768)
    nl = rest.find(b'\n')
    n, m, q = map(int, rest[:nl].split())
    rest = rest[nl + 1:]
    if not m:
        # no edges: t is reached only when t == s; numbers have no leading zeros, so equal
        # tokens are equal nodes and nothing needs converting or importing
        chunk = rest
        while chunk:
            chunk = os.read(fd, 1 << 20)
            rest += chunk
        vv = rest.split()
        write(outp, '\n'.join(['0' if s == t else '-1' for s, t in zip(vv[0::2], vv[1::2])]))
        return

    from _json import make_scanner
    ctx = type('C', (), {'strict': False, 'object_hook': None, 'object_pairs_hook': None,
                         'parse_float': float, 'parse_int': int, 'parse_constant': None})
    scan = make_scanner(ctx)
    commas = bytes.maketrans(b' \n', b',,')
    sh = n.bit_length()
    adj = [[] for _ in range(n)]
    need = 3 * m            # edge values still to come
    qs = []
    qt = []
    wsum = 0
    while True:
        chunk = os.read(fd, 32768)
        if chunk:
            rest += chunk
            cut = rest.rfind(b'\n')
        else:
            rest = rest.rstrip()        # the end: whatever is left is whole lines
            cut = len(rest)
            if not cut:
                break
        vv = scan('[' + rest[:cut].translate(commas).decode() + ']', 0)[0]
        rest = rest[cut + 1:]
        if need:
            if len(vv) > need:
                qs += vv[need::2]
                qt += vv[need + 1::2]
                vv = vv[:need]
            need -= len(vv)
            ws = vv[2::3]
            wsum += sum(ws)
            for u, v, w in zip(vv[0::3], vv[1::3], ws):
                adj[u].append((w << sh) + v - u)
        else:
            qs += vv[0::2]
            qt += vv[1::2]
        if not chunk:
            break

    from _operator import getitem
    # targets per source: D[s] maps each distinct t asked from s to its answer string
    D = {}
    for s in set(qs):
        D[s] = {}
    for s, t in set(zip(qs, qt)) if q > n else zip(qs, qt):    # many repeats: dedupe in C
        D[s][t] = None
    npairs = sum(map(len, D.values()))
    if npairs <= 64 and npairs * 64 < n:
        pair_searches(D, adj, n, sh, wsum)
    else:
        full_searches(D, adj, n, sh, wsum)
    write(outp, '\n'.join(map(getitem, map(D.__getitem__, qs), qt)))


def full_searches(D, adj, n, sh, wsum):
    """One Dijkstra per source over its whole reach; fills D[s][t] with the answer strings."""
    from _heapq import heappush, heappop, heappushpop
    mask = (1 << sh) - 1
    span = (wsum + 1) << sh       # every key of one source is below this
    reuse = len(D) > 16
    if reuse:
        off = len(D) * span
        best = [off] * n
    for s, d in D.items():
        if reuse:
            top = off
            off -= span
        else:
            off = 0
            top = span
            best = [span] * n
        k = off + s
        best[s] = k
        heap = []
        while True:
            u = k & mask
            if k == best[u]:
                nxt = None
                for e in adj[u]:
                    nk = k + e
                    v = nk & mask
                    if nk < best[v]:
                        best[v] = nk
                        if adj[v]:      # a node with no edge out never needs the heap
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


def pair_searches(D, adj, n, sh, wsum):
    """Few distinct (s, t) pairs on a large graph: a bidirectional Dijkstra per pair, forward
    from s over adj and backward from t over the reversed edges, alternating on the smaller
    heap top and stopping once top_f + top_b reaches the best s-t length met so far (mu)."""
    from _heapq import heappush, heappop
    mask = (1 << sh) - 1
    inf = (wsum + 1) << sh        # above every key
    big = wsum + 1                # above every distance
    radj = [[] for _ in range(n)]
    for u in range(n):
        for e in adj[u]:
            x = e + u                       # (w << sh) + v
            v = x & mask
            radj[v].append(x - v - v + u)   # reversed edge v -> u: (w << sh) + u - v
    for s, d in D.items():
        for t in d:
            mu = 0 if s == t else big
            F = {s: s}
            B = {t: t}
            hf = [s]
            hb = [t]
            while hf and hb and mu > (hf[0] >> sh) + (hb[0] >> sh):
                if hf[0] <= hb[0]:
                    h, A, X, Y = hf, adj, F, B
                else:
                    h, A, X, Y = hb, radj, B, F
                k = heappop(h)
                u = k & mask
                if k != X[u]:
                    continue
                for e in A[u]:
                    nk = k + e
                    v = nk & mask
                    if nk < X.get(v, inf):
                        X[v] = nk
                        heappush(h, nk)
                        y = Y.get(v)
                        if y is not None and (nk >> sh) + (y >> sh) < mu:
                            mu = (nk >> sh) + (y >> sh)
            d[t] = str(mu) if mu < big else '-1'


def write(outp, out):
    data = out.encode()     # an LF after the last answer is optional
    fd = os.open(outp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    while data:
        data = data[os.write(fd, data):]
    os.close(fd)


main()
os._exit(0)
