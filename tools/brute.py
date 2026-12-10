"""Slow, independent answers for checking main.py.

bellman_ford: relax every edge until nothing changes, once per distinct source. No heap, no early
stop, no bit packing: a different method from main.py, used on small cases.

dijkstra_plain: a textbook Dijkstra over a dict of lists with (distance, node) tuples, run to the
end of each source's reach with no early stop. Used on large cases where Bellman-Ford is too slow.

Usage: python3 tools/brute.py <case.in> [bf|dij] > answers
"""
import heapq
import sys


def parse(data):
    it = iter(data.split())
    n, m, q = int(next(it)), int(next(it)), int(next(it))
    edges = [(int(next(it)), int(next(it)), int(next(it))) for _ in range(m)]
    queries = [(int(next(it)), int(next(it))) for _ in range(q)]
    return n, edges, queries


def bellman_ford(n, edges, queries):
    cache = {}
    out = []
    for s, t in queries:
        if s not in cache:
            dist = [None] * n
            dist[s] = 0
            changed = True
            while changed:
                changed = False
                for u, v, w in edges:
                    du = dist[u]
                    if du is not None:
                        nd = du + w
                        if dist[v] is None or nd < dist[v]:
                            dist[v] = nd
                            changed = True
            cache[s] = dist
        d = cache[s][t]
        out.append(-1 if d is None else d)
    return out


def dijkstra_plain(n, edges, queries):
    adj = {}
    for u, v, w in edges:
        adj.setdefault(u, []).append((v, w))
    cache = {}
    out = []
    for s, t in queries:
        if s not in cache:
            dist = {s: 0}
            done = set()
            heap = [(0, s)]
            while heap:
                d, u = heapq.heappop(heap)
                if u in done:
                    continue
                done.add(u)
                for v, w in adj.get(u, ()):
                    nd = d + w
                    if v not in dist or nd < dist[v]:
                        dist[v] = nd
                        heapq.heappush(heap, (nd, v))
            cache[s] = dist
        out.append(cache[s].get(t, -1))
    return out


def main():
    data = open(sys.argv[1], 'rb').read()
    how = sys.argv[2] if len(sys.argv) > 2 else 'bf'
    n, edges, queries = parse(data)
    f = bellman_ford if how == 'bf' else dijkstra_plain
    sys.stdout.write(''.join('%d\n' % a for a in f(n, edges, queries)))


if __name__ == '__main__':
    main()
