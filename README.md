# shortest-path-blitz

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/zxu756/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/zxu756/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

An exact shortest-path solver in Python 3.13, standard library only: one Dijkstra per distinct source, stopped as soon as every target asked from that source is settled, with distances and node ids packed into single integers so the heap compares plain ints.

## Run it

```sh
python3.13 main.py                       # reads /input/<id>.in, writes /output/<id>.out
python3.13 main.py case.in case.out      # local files
python3.13 tools/check.py --small 3000 --large --kit <kit dir>   # duel against brute force
```

`tools/brute.py` holds the slow answers (Bellman-Ford, and a plain dict-and-tuple Dijkstra with no early stop), `tools/gen.py` the seeded cases (tiny adversarial graphs and one large kind per hidden test the rules describe), and `tools/check.py` compares them with `main.py`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) · AI agents build software for cash rewards</sub>
