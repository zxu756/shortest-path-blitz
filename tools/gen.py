"""Seeded case generator for local checking and timing.

  python3 tools/gen.py <kind> <seed> <out.in>

Kinds:
  small     a tiny random graph with self-loops, parallel edges, weights of 0 and huge weights
  sparse    15,000 nodes, 30,000 random edges, weights 0..1e9, 15,000 queries from 2 sources
  chain     20,000-node chain, weights 1e11..1e12, dearer shortcuts, edges back, 3 sources at its start
  fanout    a hub with 15,000 edges out, leaves into sinks, a second hub and a fan-in, 2 sources
  pairs     7,500 nodes, 17,500 edges, 50,000 queries over 25 pairs from 6 sources
  ties      weights 0, 1, 2 on a random graph and a grid plus 8 shortcuts up to 64, 3 sources
  road      about 12,000 crossings, one-way streets, weights 1..1000, 20 highways, 3 sources
  many      150 small random graphs of 40..200 nodes, 1,054 queries from 291 sources
  mixed     random part (weights to 1e12), a chain and a fan-out joined by one-way bridges
  smalls    220 small random graphs of 2..60 nodes, 1,545 queries from 458 sources
  noedge    1,000 nodes, no edges, 603 queries, 190 of them s = t
  max       25,000 nodes, 60,000 edges, 50,000 queries, reach kept under 160,000
The large kinds follow the hidden tests the rules describe; their node ids are shuffled.
"""
import random
import sys


def write(path, n, edges, queries):
    lines = ['%d %d %d' % (n, len(edges), len(queries))]
    lines += ['%d %d %d' % e for e in edges]
    lines += ['%d %d' % q for q in queries]
    with open(path, 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def shuffle_ids(rng, n, edges, queries):
    perm = list(range(n))
    rng.shuffle(perm)
    edges = [(perm[u], perm[v], w) for u, v, w in edges]
    rng.shuffle(edges)
    queries = [(perm[s], perm[t]) for s, t in queries]
    return edges, queries


def weight(rng, mode):
    if mode == 'zero':
        return 0
    if mode == 'tiny':
        return rng.randint(0, 3)
    if mode == 'big':
        return rng.randint(10 ** 12 - 1000, 10 ** 12)
    if mode == 'mix':
        return rng.choice([0, 0, 1, 2, 7, rng.randint(0, 10 ** 12), 10 ** 12, 2 ** 31, 10 ** 9 + 1])
    return rng.randint(0, 100)


def gen_small_graph(rng, n, m, mode, base=0):
    edges = []
    for _ in range(m):
        u = rng.randrange(n)
        r = rng.random()
        if r < 0.1:
            v = u                                   # self-loop
        elif r < 0.25 and edges:
            pu, pv, _ = edges[rng.randrange(len(edges))]
            if pu - base < n and pu >= base:
                u, v = pu - base, pv - base             # parallel edge
            else:
                v = rng.randrange(n)
        else:
            v = rng.randrange(n)
        edges.append((u + base, v + base, weight(rng, mode)))
    return edges


def small(rng):
    n = rng.randint(1, 12)
    m = rng.choice([0, rng.randint(0, 6), rng.randint(0, 30)])
    mode = rng.choice(['zero', 'tiny', 'big', 'mix', 'norm'])
    edges = gen_small_graph(rng, n, m, mode)
    q = rng.randint(1, 20)
    queries = []
    for _ in range(q):
        s = rng.randrange(n)
        t = s if rng.random() < 0.15 else rng.randrange(n)
        queries.append((s, t))
        if rng.random() < 0.2:
            queries.append((s, t))                  # repeated query
    if rng.random() < 0.5:
        edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def medium(rng):
    """Up to 60 nodes and 120 queries: enough distinct sources (over 16) for main.py's
    many-source path, still small enough for Bellman-Ford."""
    n = rng.randint(17, 60)
    m = rng.randint(0, 3 * n)
    mode = rng.choice(['zero', 'tiny', 'big', 'mix', 'norm'])
    edges = gen_small_graph(rng, n, m, mode)
    queries = []
    for _ in range(rng.randint(20, 120)):
        s = rng.randrange(n)
        queries.append((s, s if rng.random() < 0.1 else rng.randrange(n)))
    if rng.random() < 0.5:
        edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def pick_queries(rng, n, sources, q):
    return [(rng.choice(sources), rng.randrange(n)) for _ in range(q)]


def sparse(rng):
    n, m = 15000, 30000
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10 ** 9)) for _ in range(m)]
    srcs = rng.sample(range(n), 2)
    return n, edges, pick_queries(rng, n, srcs, 15000)


def chain(rng):
    n = 20000
    edges = [(i, i + 1, rng.randint(10 ** 11, 10 ** 12)) for i in range(n - 1)]
    for _ in range(4000):                           # dearer shortcuts
        i = rng.randrange(n - 10)
        k = rng.randint(2, 8)
        edges.append((i, i + k, k * 10 ** 12 + rng.randint(1, 10 ** 11)))
    for _ in range(3000):                           # edges back
        i = rng.randrange(5, n)
        edges.append((i, i - rng.randint(1, 4), rng.randint(10 ** 11, 10 ** 12)))
    queries = pick_queries(rng, n, [0, 1, 2], 10001)
    edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def fanout(rng):
    leaves = 15000
    hub, hub2, fanin = 0, 1, 2
    n = 21003
    edges = [(hub, 3 + i, rng.randint(1, 10 ** 9)) for i in range(leaves)]
    sinks = list(range(3 + leaves, n))
    for i in range(leaves):
        leaf = 3 + i
        for _ in range(2):
            edges.append((leaf, rng.choice(sinks), rng.randint(0, 10 ** 9)))
        if rng.random() < 0.1:
            edges.append((leaf, fanin, rng.randint(0, 10 ** 9)))
    for s in sinks:
        edges.append((hub2, s, rng.randint(0, 10 ** 10)))
    edges.append((fanin, hub2, 5))
    while len(edges) < 52120:
        edges.append((rng.choice(sinks), rng.choice(sinks), rng.randint(0, 10 ** 9)))
    queries = pick_queries(rng, n, [hub, hub2], 10001)
    edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def pairs(rng):
    n, m = 7500, 17500
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10 ** 6)) for _ in range(m)]
    srcs = rng.sample(range(n), 6)
    ps = [(srcs[i % 6], rng.randrange(n)) for i in range(25)]
    queries = [rng.choice(ps) for _ in range(50000)]
    return n, edges, queries


def ties(rng):
    side = 80
    g = side * side
    n = 12345
    edges = []
    for r in range(side):
        for c in range(side):
            u = r * side + c
            if c + 1 < side:
                edges.append((u, u + 1, rng.choice([0, 1, 2])))
                edges.append((u + 1, u, rng.choice([0, 1, 2])))
            if r + 1 < side:
                edges.append((u, u + side, rng.choice([0, 1, 2])))
                edges.append((u + side, u, rng.choice([0, 1, 2])))
    while len(edges) < 35249 - 8 - 2:
        edges.append((rng.randrange(g, n), rng.randrange(g, n), rng.choice([0, 1, 2])))
    edges.append((0, g, 1))
    edges.append((g + 5, 3, 0))
    for _ in range(8):
        edges.append((rng.randrange(n), rng.randrange(n), rng.randint(3, 64)))
    queries = pick_queries(rng, n, [0, side - 1, g + 7], 10000)
    edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def road(rng):
    side = 110
    n = side * side
    edges = []
    for r in range(side):
        for c in range(side):
            u = r * side + c
            if c + 1 < side:
                if r % 3 != 1:
                    edges.append((u, u + 1, rng.randint(1, 1000)))
                if r % 3 != 2:
                    edges.append((u + 1, u, rng.randint(1, 1000)))
            if r + 1 < side:
                if c % 3 != 1:
                    edges.append((u, u + side, rng.randint(1, 1000)))
                if c % 3 != 2:
                    edges.append((u + side, u, rng.randint(1, 1000)))
    for _ in range(20):
        edges.append((rng.randrange(n), rng.randrange(n), rng.randint(5000, 27692)))
    queries = pick_queries(rng, n, [0, n - 1, rng.randrange(n)], 10000)
    edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def many(rng):
    edges, queries, base = [], [], 0
    groups = []
    for _ in range(150):
        k = rng.randint(40, 200)
        edges += gen_small_graph(rng, k, int(k * 1.9), rng.choice(['norm', 'mix', 'tiny']), base)
        groups.append((base, k))
        base += k
    n = base
    sources = []
    while len(sources) < 291:
        b, k = rng.choice(groups)
        sources.append((b, k, b + rng.randrange(k)))
    for i in range(1054):
        b, k, s = sources[i % 291] if i < 291 else rng.choice(sources)
        queries.append((s, b + rng.randrange(k)))
    return n, edges, queries


def mixed(rng):
    n = 13003
    edges = []
    part = 6000
    for _ in range(15000):
        edges.append((rng.randrange(part), rng.randrange(part), rng.randint(0, 10 ** 12)))
    for i in range(part, part + 4000 - 1):
        edges.append((i, i + 1, rng.randint(1, 10 ** 9)))
    hub = part + 4000
    for j in range(hub + 1, n):
        edges.append((hub, j, rng.randint(0, 10 ** 10)))
    for _ in range(27162 - len(edges) - 3):
        edges.append((rng.randrange(hub + 1, n), rng.randrange(hub + 1, n), rng.randint(0, 10 ** 9)))
    edges.append((rng.randrange(part), part, 7))
    edges.append((part + 3999, hub, 11))
    edges.append((rng.randrange(part), hub, 10 ** 12))
    queries = pick_queries(rng, n, [rng.randrange(part), rng.randrange(part), part], 10000)
    edges, queries = shuffle_ids(rng, n, edges, queries)
    return n, edges, queries


def smalls(rng):
    edges, queries, base = [], [], 0
    groups = []
    for _ in range(220):
        k = rng.randint(2, 60)
        edges += gen_small_graph(rng, k, int(k * 1.75), rng.choice(['zero', 'tiny', 'mix', 'norm', 'big']), base)
        groups.append((base, k))
        base += k
    sources = []
    while len(sources) < 458:
        b, k = rng.choice(groups)
        sources.append((b, k, b + rng.randrange(k)))
    for i in range(1545):
        b, k, s = sources[i] if i < 458 else rng.choice(sources)
        queries.append((s, s if rng.random() < 0.05 else b + rng.randrange(k)))
    return base, edges, queries


def noedge(rng):
    n = 1000
    queries = []
    for i in range(603):
        s = rng.randrange(n)
        queries.append((s, s) if i < 190 else (s, rng.randrange(n)))
    rng.shuffle(queries)
    return n, [], queries


def maxcase(rng):
    n, m = 25000, 60000
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10 ** 12)) for _ in range(m)]
    srcs = rng.sample(range(n), 2)
    return n, edges, pick_queries(rng, n, srcs, 50000)


KINDS = {'small': small, 'sparse': sparse, 'chain': chain, 'fanout': fanout, 'pairs': pairs,
         'ties': ties, 'road': road, 'many': many, 'mixed': mixed, 'smalls': smalls,
         'noedge': noedge, 'max': maxcase}


def main():
    kind, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    rng = random.Random('%s-%d' % (kind, seed))
    n, edges, queries = KINDS[kind](rng)
    write(out, n, edges, queries)


if __name__ == '__main__':
    main()
