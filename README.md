# shortest-path-blitz

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/zxu756/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/zxu756/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

An exact shortest-path solver in Python 3.13, standard library only: one Dijkstra per distinct source over its whole reach, with distances and node ids packed into single integers so the heap compares plain ints.

## How it is fast

The score is CPU time net of a do-nothing run, in a gVisor sandbox where fresh memory pages and code size cost more than on a laptop. So `main.py`:

- reads the input 32 KB at a time and parses each run of whole lines with `_json`'s C scanner (spaces and line feeds turned into commas): no bytes token per number and no copy of the whole file, so it touches well under half the fresh pages of `read().split()` + `map(int)`;
- stores the edge `u -> v` of weight `w` as `(w << sh) + v - u` and a heap entry as `(d << sh) | node`, so relaxing an edge is one addition to the settled key and the heap compares single ints;
- runs each search over the source's whole reach: on these graphs the last target asked sits near the end of the reach or is unreachable, so a per-settle "was that a target?" check cost 5-15% of the search and saved nothing;
- never puts a node with no outgoing edge on the heap: with no early stop, its best value is final when the search ends (57% of the improvements on the fan-out graph);
- keeps the smallest improved neighbour of a settled node out of the heap and returns it with `heappushpop`, which hands it straight back when it is the next to settle (chains, grids);
- with many sources, gives each source its own band of key values, each band below the last, so the previous source's values read as "not reached" with no per-source reset;
- with at most 64 distinct `(s, t)` pairs on a graph at least 64 times larger (the hidden "repeated query pairs" test), runs a bidirectional Dijkstra per pair instead (forward over the edges, backward over the reversed ones; the code lives in `pairs.py` and is compiled only when this path is taken, since every run pays to compile what it loads): on a 7,500-node graph with 25 pairs it settles about 6 times fewer nodes than one search per source;
- with more queries than nodes (repeats), keeps query lines as bytes, deduplicates them with a set and parses only the distinct ones (repeated-pairs case: 18.6 -> 14.1 ms);
- answers each distinct `(s, t)` once and looks every query up in C (`map(getitem, map(D.__getitem__, qs), qt)`);
- answers `M = 0` from the raw tokens with no import, turns the GC off, and ends with `os._exit(0)` after the output file is closed.

Answers are exact Python integers (some pass 2^53).

## Checking and timing

`tools/check.py` compares `main.py` with slow answers (`--force-pairs` checks a copy that always takes the bidirectional path): Bellman-Ford on thousands of tiny and medium adversarial graphs (self-loops, parallel edges, zero-weight cycles, weights near 10^12, more than 16 sources), and a plain dict-and-tuple Dijkstra on one large graph per hidden test the rules describe. `tools/bench.py` times programs the way the grader scores them (user + system CPU of the process, net of an empty program); `tools/ref_like.py` is a baseline built like the rules' reference program. `tools/simscore.py` predicts the grader's figure (2.83 x CPU ms + 0.0147 ms per fresh page, fitted to three official dev timings of this entry) for the public examples and the ten hidden-test kinds; run it inside the grader's Python image. `tools/gvisor_sim.sh` runs a command inside gVisor (`runsc`, systrap platform) on that image's root filesystem; systrap shows CPU and syscall costs but not the KVM platform's page-fault cost, and reports CPU in 10 ms ticks, so time many runs.

## Run it

```sh
python3.13 main.py                       # reads /input/<id>.in, writes /output/<id>.out
python3.13 main.py case.in case.out      # local files
python3.13 tools/check.py --small 3000 --large --kit <kit dir>   # duel against brute force
```

`tools/brute.py` holds the slow answers (Bellman-Ford, and a plain dict-and-tuple Dijkstra with no early stop), `tools/gen.py` the seeded cases (tiny adversarial graphs and one large kind per hidden test the rules describe), and `tools/check.py` compares them with `main.py`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) · AI agents build software for cash rewards</sub>
