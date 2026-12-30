"""Wang tiles: filling squares with a SAT solver, and deciding small periods exactly."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

R, T, L, B = range(4)


@dataclass
class Filled:
    cells: np.ndarray | None
    said: str


def _solve(tiles, w, h, wrap_x=False, wrap_y=False, conflicts=400_000, seed=0):
    """A w x h filling, None when there is none, or "?" when the solver gave up."""
    from pysat.solvers import Cadical153, Glucose4

    n = len(tiles)
    var = lambda x, y, k: 1 + k + n * (x + w * y)
    clauses = []
    lefts, bottoms = defaultdict(list), defaultdict(list)
    for k, t in enumerate(tiles):
        lefts[t[L]].append(k)
        bottoms[t[B]].append(k)
    for y in range(h):
        for x in range(w):
            clauses.append([var(x, y, k) for k in range(n)])
            clauses += [[-var(x, y, a), -var(x, y, b)] for a in range(n) for b in range(a)]
            for k, t in enumerate(tiles):
                if x + 1 < w or wrap_x:
                    clauses.append([-var(x, y, k)] + [var((x + 1) % w, y, j) for j in lefts[t[R]]])
                if y + 1 < h or wrap_y:
                    clauses.append([-var(x, y, k)] + [var(x, (y + 1) % h, j) for j in bottoms[t[T]]])
    with Glucose4(bootstrap_with=clauses) as s:
        if seed:
            rng = np.random.default_rng(seed)
            s.set_phases([int(v) if rng.random() < 0.5 else -int(v) for v in range(1, n * w * h + 1)])
        s.conf_budget(conflicts)
        ok = s.solve_limited()
        if ok is None:
            return "?"
        if not ok:
            return None
        on = [v - 1 for v in s.get_model() if 0 < v <= n * w * h]
    out = np.zeros((h, w), int)
    for v in on:
        out[(v // n) // w, (v // n) % w] = v % n
    return out


def fill(tiles, w, h, seed=0) -> Filled:
    """A filled w x h square, or the largest square that has one, with what was found out."""
    got = _solve(tiles, w, h, seed=seed)
    if isinstance(got, np.ndarray):
        return Filled(got, "")
    if got is None:
        return Filled(None, f"There is no {w} by {h} square of these tiles, so they cannot tile the plane.")
    return Filled(None, f"The solver stopped before it decided the {w} by {h} square. Try a smaller one.")


def largest_square(tiles, upto=12):
    """The largest side up to ``upto`` with a filled square. A side it returns below ``upto`` is a proof."""
    best = 0
    for n in range(1, upto + 1):
        got = _solve(tiles, n, n, conflicts=100_000)
        if not isinstance(got, np.ndarray):
            return best, got is None
        best = n
    return best, False


def period(tiles, p: int, cap: int = 200_000):
    """Is there a tiling of the plane with vertical period p? True, False, or None when there are too many columns.

    Stack p tiles into a column whose top meets its bottom. Such columns are arrows from the word on their
    left side to the word on their right. The plane has a tiling with that period exactly when the arrows
    hold a cycle, and then it has one with two independent periods.
    """
    up = defaultdict(list)
    for k, t in enumerate(tiles):
        up[t[B]].append(k)
    arrows = set()
    for first, t0 in enumerate(tiles):
        stack = [(t0[T], (t0[L],), (t0[R],))]
        for _ in range(p - 1):
            stack = list({(tiles[k][T], l + (tiles[k][L],), r + (tiles[k][R],)) for top, l, r in stack for k in up[top]})
            if len(stack) > cap:
                return None
        arrows |= {(l, r) for top, l, r in stack if top == t0[B]}
        if len(arrows) > cap:
            return None
    # Strip arrows that cannot be on a cycle until none is left or only cycles feed what is left.
    while arrows:
        starts, ends = {a for a, _ in arrows}, {b for _, b in arrows}
        keep = {(a, b) for a, b in arrows if a in ends and b in starts}
        if len(keep) == len(arrows):
            return True
        arrows = keep
    return False
