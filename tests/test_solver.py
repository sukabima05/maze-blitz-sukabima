"""Correctness tests: solver vs a plain reference BFS, plus the public examples.

Run: python3 tests/test_solver.py
"""
import os
import random
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import solve, solve_maze


def ref_bfs(rows):
    R = len(rows)
    C = len(rows[0])
    s = e = None
    for r in range(R):
        for c in range(C):
            if rows[r][c] == 83:
                s = (r, c)
            elif rows[r][c] == 69:
                e = (r, c)
    dist = {s: 0}
    dq = deque([s])
    while dq:
        r, c = dq.popleft()
        d = dist[(r, c)]
        if (r, c) == e:
            return d
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < R and 0 <= nc < C and rows[nr][nc] != 35 \
                    and (nr, nc) not in dist:
                dist[(nr, nc)] = d + 1
                dq.append((nr, nc))
    return -1


def serpentine(R, C):
    g = [bytearray(b"#" * C) for _ in range(R)]
    for r in range(0, R, 2):
        for c in range(C):
            g[r][c] = 46
    for r in range(1, R, 2):
        g[r][C - 1 if (r // 2) % 2 == 0 else 0] = 46
    g[0][0] = 83
    last = R - 1 if R % 2 == 1 else R - 2
    g[last][C - 1 if (last // 2) % 2 == 0 else 0] = 69
    return [bytes(r) for r in g]


def main():
    # Public examples from the bounty kit (brief + edge mazes).
    ex1 = b"2\n4 5\nS.#..\n..#..\n.#..E\n.....\n3 3\nS#E\n###\n...\n"
    assert solve(ex1) == b"8\n-1\n", solve(ex1)

    rng = random.Random(20261211)
    checked = 0
    unreachable = 0
    for trial in range(600):
        R = rng.randint(2, 60)
        C = rng.randint(2, 60)
        p = rng.choice([0.0, 0.15, 0.3, 0.42, 0.5])
        g = [bytearray(35 if rng.random() < p else 46 for _ in range(C))
             for _ in range(R)]
        cells = [(r, c) for r in range(R) for c in range(C)]
        s, e = rng.sample(cells, 2)
        g[s[0]][s[1]] = 83
        g[e[0]][e[1]] = 69
        rows = [bytes(r) for r in g]
        ref = ref_bfs(rows)
        got = solve_maze(rows, R, C)
        assert got == ref, (trial, R, C, ref, got)
        checked += 1
        unreachable += ref == -1
    for R, C in [(30, 117), (60, 120), (117, 30), (119, 119)]:
        rows = serpentine(R, C)
        ref = ref_bfs(rows)
        got = solve_maze(rows, R, C)
        assert got == ref, (R, C, ref, got)
        checked += 1
    print(f"OK: {checked} mazes match reference BFS "
          f"({unreachable} unreachable), public example passes")


if __name__ == "__main__":
    main()
