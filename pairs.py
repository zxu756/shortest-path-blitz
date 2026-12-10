"""Bidirectional search for main.py, compiled only when main.py takes this path (at most 64
distinct (s, t) pairs on a graph at least 64 times larger), so the other inputs do not pay to
compile it. main.py execs this file and calls pair_searches.
"""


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
