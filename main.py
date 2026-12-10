"""64-Maze Blitz solver: fewest steps from S to E per maze, or -1.

Algorithm
---------
Bidirectional breadth-first search, bit-parallel: each maze's open cells
become one Python int bitmask (bit N-1-i for cell i in row-major order),
and a whole BFS layer expands with a few big-int shifts/ORs, so a layer
costs O(cells/wordsize) C-speed work instead of per-cell Python work.
Both ends expand alternately, always the side whose frontier has fewer
cells; that makes "S or E boxed in a small pocket" unreachable mazes
finish in a few layers instead of exploring the whole open area.

Meeting rule: the two visited sets stay disjoint until an expansion
first reaches a cell the other side visited. With dA/dB the completed
layer counts, that first contact proves the answer is dA + dB + 1
(any shorter path would put a cell in both visited sets).

Corridor switch: on one-cell-wide corridor mazes (perfect/serpentine)
the frontier stays at 1-3 cells while layers run into the thousands,
and per-cell BFS is then cheaper per layer than full-width bit ops.
The solver watches the frontier sizes; when the recent average frontier
is small and stable enough that per-cell expansion beats the estimated
bit-layer cost, it converts the bit state to padded bytearrays and
finishes with bidirectional per-cell BFS under the same meeting rule.

I/O: grading mounts one /input/<id>.in file and expects
/output/<id>.out; the listing's free-sample check pipes stdin/stdout.
This program supports both: file mode when /input holds a file,
otherwise stdin -> stdout. Optional argv: main.py <in> <out>.
"""

import os
import sys

# bytes.translate tables: '#' (35) -> '0' (48) / 1, everything else -> '1' / 0
_TAB_BITS = bytes(48 if i == 35 else 49 for i in range(256))
_TAB_WALL = bytes(1 if i == 35 else 0 for i in range(256))


def _cell_finish(rows, R, C, visA, visB, fA, fB, dA, dB, N):
    """Continue bidirectional BFS per-cell from a converted bit state.

    visA/visB/fA/fB are bitmasks in the masked layout (bit N-1-i);
    dA/dB are the completed layer counts. Returns the distance or -1.
    """
    W = C + 2
    wall = bytearray(b"\x01" * ((R + 2) * W))
    for r, row in enumerate(rows):
        base = (r + 1) * W + 1
        wall[base:base + C] = row.translate(_TAB_WALL)
    seenA = bytearray(wall)
    seenB = bytearray(wall)

    def to_cells(bits, seen):
        cells = []
        ap = cells.append
        x = bits
        while x:
            lsb = x & -x
            i = N - lsb.bit_length()
            r, c = divmod(i, C)
            idx = (r + 1) * W + c + 1
            seen[idx] = 1
            ap(idx)
            x ^= lsb
        return cells

    # Mark every visited cell; frontier lists come from the frontier bits.
    to_cells(visA, seenA)
    to_cells(visB, seenB)
    fA = to_cells(fA, seenA)
    fB = to_cells(fB, seenB)

    while fA and fB:
        if len(fA) <= len(fB):
            nf = []
            ap = nf.append
            for u in fA:
                v = u - 1
                if not seenA[v]:
                    if seenB[v]:
                        return dA + dB + 1
                    seenA[v] = 1
                    ap(v)
                v = u + 1
                if not seenA[v]:
                    if seenB[v]:
                        return dA + dB + 1
                    seenA[v] = 1
                    ap(v)
                v = u - W
                if not seenA[v]:
                    if seenB[v]:
                        return dA + dB + 1
                    seenA[v] = 1
                    ap(v)
                v = u + W
                if not seenA[v]:
                    if seenB[v]:
                        return dA + dB + 1
                    seenA[v] = 1
                    ap(v)
            fA = nf
            dA += 1
        else:
            nf = []
            ap = nf.append
            for u in fB:
                v = u - 1
                if not seenB[v]:
                    if seenA[v]:
                        return dA + dB + 1
                    seenB[v] = 1
                    ap(v)
                v = u + 1
                if not seenB[v]:
                    if seenA[v]:
                        return dA + dB + 1
                    seenB[v] = 1
                    ap(v)
                v = u - W
                if not seenB[v]:
                    if seenA[v]:
                        return dA + dB + 1
                    seenB[v] = 1
                    ap(v)
                v = u + W
                if not seenB[v]:
                    if seenA[v]:
                        return dA + dB + 1
                    seenB[v] = 1
                    ap(v)
            fB = nf
            dB += 1
    return -1


def solve_maze(rows, R, C):
    N = R * C
    joined = b"".join(rows)
    op = int(joined.translate(_TAB_BITS), 2)
    full = (1 << N) - 1
    rep = full // ((1 << C) - 1)  # bits at positions 0, C, 2C, ... (last column)
    nm_last = full ^ rep          # cells that may move right (bit >> 1)
    nm_first = full ^ (rep << (C - 1))  # cells that may move left (bit << 1)
    si = joined.find(83)          # 'S'
    ei = joined.find(69)          # 'E'
    fA = 1 << (N - 1 - si)
    fB = 1 << (N - 1 - ei)
    visA = fA
    visB = fB
    unA = op ^ fA
    unB = op ^ fB
    dA = 0
    dB = 0
    cA = 1
    cB = 1
    # Corridor-switch bookkeeping: estimated microseconds per bit layer.
    est = ((N + 29) // 30) * 0.020 + 0.35
    track = est > 1.6
    fronts = []
    exp = 0
    while True:
        if cA <= cB:
            f = fA
            new = (((f & nm_last) >> 1) | ((f & nm_first) << 1)
                   | (f >> C) | (f << C)) & unA
            if new & visB:
                return dA + dB + 1
            if not new:
                return -1
            unA ^= new
            visA |= new
            fA = new
            dA += 1
            cA = new.bit_count()
            fc = cA
        else:
            f = fB
            new = (((f & nm_last) >> 1) | ((f & nm_first) << 1)
                   | (f >> C) | (f << C)) & unB
            if new & visA:
                return dA + dB + 1
            if not new:
                return -1
            unB ^= new
            visB |= new
            fB = new
            dB += 1
            cB = new.bit_count()
            fc = cB
        if track:
            fronts.append(fc)
            exp += 1
            if exp >= 32 and exp & 15 == 0:
                avg_last = sum(fronts[-16:]) * 0.0625
                avg_prev = sum(fronts[-32:-16]) * 0.0625
                if (avg_last <= 1.6 and avg_last * 1.15 < est * 0.75
                        and avg_last <= avg_prev * 1.35 + 0.5):
                    return _cell_finish(rows, R, C, visA, visB,
                                        fA, fB, dA, dB, N)


def solve(data):
    tokens = data.split()
    if not tokens:
        return b""
    t = int(tokens[0])
    out = []
    ap = out.append
    i = 1
    for _ in range(t):
        R = int(tokens[i])
        C = int(tokens[i + 1])
        rows = tokens[i + 2:i + 2 + R]
        i += 2 + R
        ap(str(solve_maze(rows, R, C)))
    return ("\n".join(out) + "\n").encode()


def main():
    argv = sys.argv
    if len(argv) > 2:
        with open(argv[1], "rb") as fh:
            data = fh.read()
        result = solve(data)
        with open(argv[2], "wb") as fh:
            fh.write(result)
        return
    names = []
    try:
        names = [n for n in os.listdir("/input")
                 if n.endswith(".in") and os.path.isfile("/input/" + n)]
    except OSError:
        names = []
    if names:
        names.sort()
        name = names[0]
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        result = solve(data)
        stem = name[:-3] if name.endswith(".in") else name
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + stem + ".out", "wb") as fh:
            fh.write(result)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve(data))


if __name__ == "__main__":
    main()
