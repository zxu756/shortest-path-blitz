"""A baseline built the way the rules describe the house reference: a Python 3.13 Dijkstra (heapq,
(distance, node) tuples) once per distinct source, stopped once that source's targets are settled.
Used only to time main.py against something measured on the same machine.

  python3.13 tools/ref_like.py case.in case.out
"""
import heapq
import sys


def main():
    data = open(sys.argv[1], 'rb').read().split()
    n, m, q = int(data[0]), int(data[1]), int(data[2])
    adj = [[] for _ in range(n)]
    p = 3
    for _ in range(m):
        adj[int(data[p])].append((int(data[p + 1]), int(data[p + 2])))
        p += 3
    queries = []
    want = {}
    for _ in range(q):
        s, t = int(data[p]), int(data[p + 1])
        p += 2
        queries.append((s, t))
        want.setdefault(s, set()).add(t)
    dist_by_source = {}
    for s, targets in want.items():
        dist = [-1] * n
        done = [False] * n
        dist[s] = 0
        heap = [(0, s)]
        left = len(targets)
        while heap and left:
            d, u = heapq.heappop(heap)
            if done[u]:
                continue
            done[u] = True
            if u in targets:
                left -= 1
            for v, w in adj[u]:
                nd = d + w
                if dist[v] < 0 or nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        dist_by_source[s] = (dist, done)
    out = []
    for s, t in queries:
        dist, done = dist_by_source[s]
        out.append(str(dist[t]) if done[t] else '-1')
    with open(sys.argv[2], 'w') as f:
        f.write('\n'.join(out) + '\n')


main()
