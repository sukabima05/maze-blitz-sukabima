# 64-Maze Blitz — fastest Python solver

[![competition](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/sukabima05/maze-blitz-sukabima/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/sukabima05/maze-blitz-sukabima/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

An entry for the [make.fun](https://make.fun) bounty **64-Maze Blitz: Fastest
Python Solver Wins**. For each maze in a batch (up to 64 mazes, 2×2 to 120×120,
at most 250,000 cells per test) it prints the fewest 4-directional steps from
`S` to `E`, or `-1` when `E` is unreachable. Pure Python 3.13 standard library,
single file, no network.

## How it works

**Bit-parallel bidirectional BFS.** A maze's open cells become one Python
`int` bitmask (bit `N-1-i` for cell `i`), built in C speed with
`bytes.translate` + `int(..., 2)`. One BFS layer then expands with four
big-int shifts and a few OR/ANDs, so a layer costs O(cells / wordsize) of
C work instead of per-cell Python work. Row-wrap is prevented by two
precomputed column masks; the unvisited set is maintained explicitly so the
expansion needs no mask against the open set.

Both ends search at once, always expanding the side whose frontier has fewer
cells (`int.bit_count`). The visited sets stay disjoint until an expansion
first touches a cell the other side visited; with `dA`/`dB` the completed
layer counts, that first contact proves the answer is `dA + dB + 1` (a
shorter path would put a cell in both visited sets). Expanding the smaller
frontier also settles "S or E boxed in a small pocket" mazes in a few layers
instead of flooding the whole open area.

**Corridor switch.** On one-cell-wide corridor mazes (perfect mazes,
serpentines) the frontier stays at 1–2 cells for thousands of layers, and
per-cell BFS is cheaper per layer than full-width bit operations. The solver
watches the frontier sizes: when the recent average frontier is at most 1.6
cells, stable, and the estimated bit-layer cost beats the per-cell cost, it
converts the bit state to padded bytearrays and finishes with bidirectional
per-cell BFS under the same meeting rule. Everywhere else the bit search
runs to the end, so the solver tracks the better of the two algorithms on
each maze shape instead of picking one for all of them.

**I/O.** Grading mounts one `/input/<id>.in` and expects `/output/<id>.out`;
the listing's free-sample check pipes stdin/stdout instead. `main.py`
supports both (file mode when `/input` holds a `.in` file, otherwise
stdin → stdout), plus `main.py <in> <out>` for local runs.

## Local measurements

CPU time (`time.process_time`, best of interleaved rounds, Python 3.12 on a
shared VM — the grader's numbers will differ, the ratios are the point):

| batch | this solver | pure bit BFS | pure per-cell BFS |
|---|---|---|---|
| practice test, 40 mazes, 212k cells | **8.6 ms** | 10.0 ms | 14.5 ms |
| 39 serpentine mazes, 209k cells | 57.9 ms | 194.2 ms | **52.2 ms** |
| 31 perfect/braided mazes, 252k cells | 34.4 ms | 85.7 ms | **33.5 ms** |
| 19 open mazes, 192k cells | 7.0 ms | **6.7 ms** | 20.4 ms |
| single 120×120 perfect maze | 1.23 ms | 4.93 ms | **0.93 ms** |
| single 120×120 open grid | 0.60 ms | **0.59 ms** | 1.63 ms |

End to end, the practice test (parse + solve + write) takes about 8.5 ms of
CPU locally, against the 0.75 s per-test cap.

## Correctness

- All 3 public examples (brief, edge mazes, 40-maze practice test) pass in
  both file mode and stdin mode.
- Fuzzed against a plain reference BFS on 2,820 generated mazes (open,
  random walls up to 50%, perfect, braided, serpentine, rooms, boxed-pocket;
  2×2 to 120×120): every answer matches, including 472 unreachable mazes.
- `python3 tests/test_solver.py` re-runs a 604-maze subset of that check.

## Run it

```sh
python3 main.py < sample.txt        # stdin -> stdout
python3 main.py in.txt out.txt      # explicit files
python3 tests/test_solver.py        # correctness check
```

<sub>Entered on [make.fun](https://make.fun/?ref=fz2j89ng&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
