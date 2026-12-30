"""Growing patches: a definition in, placed tiles out. Everything is plain numpy.

A placed tile is the map  z -> p + u * (conj z if flipped else z), kept as four
arrays, so a level of a substitution is one vectorised step.
"""

from __future__ import annotations

import math
from functools import lru_cache
from dataclasses import dataclass, field

import numpy as np

from .lang import METAS, PHI, Definition, Placed, Wrong

LIMIT = 9000  # tiles drawn and measured at once


@dataclass
class Kind:
    """One drawn tile kind: its polygon, and coloured pieces inside it if it has them."""

    name: str
    pts: np.ndarray
    color: int = 0
    parts: list = field(default_factory=list)  # [(points, colour index)]
    seams: tuple = ()


@dataclass
class Patch:
    kinds: list[Kind]
    t: np.ndarray
    u: np.ndarray
    f: np.ndarray
    p: np.ndarray
    depth: int = 0
    asked: int = 0
    levels: list = field(default_factory=list)  # [(k, t, u, f, p, scale)]: the level-k supertiles
    group: np.ndarray | None = None  # which first-level piece each tile came from
    note: str = ""

    def __len__(self):
        return len(self.t)

    def corners(self, i: int | None = None):
        """For each kind: (indices of its tiles, their corners as a 2-d array)."""
        for k, kind in enumerate(self.kinds):
            at = np.flatnonzero(self.t == k)
            if len(at):
                yield k, at, spread(kind.pts, self.u[at], self.f[at], self.p[at])


def spread(pts, u, f, p):
    z = np.where(f[:, None], np.conj(pts)[None, :], pts[None, :])
    return p[:, None] + u[:, None] * z


def _arrays(kids: list[Placed], index):
    from .lang import _unit

    return (
        np.array([index[k.tile] for k in kids], int),
        np.array([_unit(k.turn) for k in kids], complex),
        np.array([k.flip for k in kids], bool),
        np.array([k.at for k in kids], complex),
    )


def matrix(d: Definition) -> np.ndarray:
    """M[i, j]: how many tiles i the rule for j makes. Tiles in the order they are written."""
    names = list(d.tiles)
    m = np.zeros((len(names), len(names)), int)
    for j, name in enumerate(names):
        for k in d.rules.get(name, []):
            m[names.index(k.tile), j] += 1
    return m


def sizes(d: Definition, upto: int = 40) -> list[int]:
    """How many tiles the start tile holds after 0, 1, 2, ... steps."""
    m = matrix(d).astype(object)
    v = np.array([int(n == d.start) for n in d.tiles], object)
    out = []
    for _ in range(upto + 1):
        out.append(int(v.sum()))
        if out[-1] > 10**12:
            break
        v = m.dot(v)
    return out


def grow(d: Definition, depth: int, limit: int = LIMIT) -> Patch:
    return {
        "substitution": _substitution, "periodic": _periodic, "grid": _grid,
        "wang": _wang, "spectre": _spectre,
    }[d.kind](d, depth, limit)


def _substitution(d, depth, limit):
    names = list(d.tiles)
    index = {n: i for i, n in enumerate(names)}
    counts = sizes(d, depth)
    asked, depth = depth, max((i for i, c in enumerate(counts) if c <= limit), default=0)
    lam = complex(d.inflate)
    kids = [_arrays(d.rules[n], index) if d.rules.get(n) else None for n in names]
    bare = [n for n in names if not d.rules.get(n)]
    t, u, f, p = np.array([index[d.start]]), np.array([1 + 0j]), np.array([False]), np.array([0j])
    levels, group = [(0, t, u, f, p)], np.array([0])
    for step in range(depth):
        nt, nu_, nf, np_, ng = [], [], [], [], []
        turn = np.where(f, lam / lam.conjugate(), 1)
        for k, kid in enumerate(kids):
            at = np.flatnonzero(t == k)
            if not len(at):
                continue
            if kid is None:  # no rule: it only gets carried along, unscaled
                raise Wrong(f"tile {names[k]} has no rule yet, so nothing grows past it")
            ct, cu, cf, cp = kid
            ff = f[at][:, None]
            uu = (u[at] * turn[at])[:, None]
            nt.append(np.broadcast_to(ct, (len(at), len(ct))).ravel())
            nu_.append((uu * np.where(ff, np.conj(cu), cu)).ravel())
            nf.append((ff ^ cf).ravel())
            np_.append((lam * p[at][:, None] + uu * np.where(ff, np.conj(cp), cp)).ravel())
            ng.append(np.arange(len(at) * len(ct)) if step == 0 else np.repeat(group[at], len(ct)))
        t, u, f, p = map(np.concatenate, (nt, nu_, nf, np_))
        group = np.concatenate(ng)
        u = u / np.abs(u)
        levels.append((step + 1, t, u, f, p))
    over = [(depth - s, *lv, lam ** (depth - s)) for s, *lv in levels[:-1]][::-1]
    note = f"Step {asked} has {sizes(d, asked)[-1]:,} tiles or more. This is step {depth}." if asked > depth else ""
    if bare and depth:
        note = note or ""
    return Patch([Kind(n, d.tiles[n].pts, i, seams=d.tiles[n].seams) for i, n in enumerate(names)], t, u, f, p, depth, asked, over, group, note)


def _periodic(d, depth, limit):
    names = list(d.tiles)
    t, u, f, p = _arrays(d.cell, {n: i for i, n in enumerate(names)})
    a, b = d.lattice
    r = max(1, min(depth, int(math.sqrt(limit / len(t)) - 1) // 2 or 1)) * 1
    m = np.arange(-r, r + 1)
    shift = (m[:, None] * a + m[None, :] * b).ravel()
    n = len(shift)
    grown = Patch(
        [Kind(x, d.tiles[x].pts, i) for i, x in enumerate(names)],
        np.tile(t, n), np.tile(u, n), np.tile(f, n), (p[None, :] + shift[:, None]).ravel(), r, depth,
    )
    grown.group = np.tile(np.arange(len(t)), n)
    return grown


def _grid(d, depth, limit):
    """de Bruijn's dual: each crossing of two grid lines is a rhomb, placed by which lines it is past."""
    n = d.order
    # For even n the directions j*pi/n are already n distinct lines; for odd n use the full turn.
    ang = np.arange(n) * (2 * math.pi / n if n % 2 else math.pi / n)
    e = np.exp(1j * ang)
    g = np.array(d.offsets)
    pairs = n * (n - 1) // 2
    lines = max(1, min(depth, int((math.sqrt(limit / pairs) - 1) / 2)))
    m = np.arange(-lines, lines + 1)
    kinds: list[Kind] = []
    by_angle: dict[int, int] = {}
    ts, us, ps = [], [], []
    regular = True
    for j in range(n):
        for k in range(j + 1, n):
            det = (e[j].conjugate() * e[k]).imag
            if abs(det) < 1e-9:
                continue
            r, s = np.meshgrid(m, m, indexing="ij")
            a, b = r.ravel() + g[j], s.ravel() + g[k]
            # z . e_j = a and z . e_k = b
            z = (a * e[k] - b * e[j]) * (-1j) / det
            along = np.real(z[:, None] * np.conj(e)[None, :]) - g[None, :]
            near = np.abs(along - np.round(along)) < 1e-7
            near[:, [j, k]] = False
            regular &= not near.any()
            kk = np.ceil(along - 1e-9)
            kk[:, j], kk[:, k] = r.ravel(), s.ravel()
            keep = np.abs(z) < lines - 1.0 if lines > 2 else np.ones(len(z), bool)
            corner = (kk[keep] @ e)
            x, y = (e[j], e[k]) if det > 0 else (e[k], e[j])
            wide = math.degrees(np.angle(y / x))
            if wide > 90 + 1e-9:  # name each rhomb by its acute angle
                corner, x, y, wide = corner + x, y, -x, 180 - wide
            key = round(wide * 1000)
            if key not in by_angle:
                by_angle[key] = len(kinds)
                w = np.exp(1j * math.radians(wide))
                kinds.append(Kind(f"R{round(wide, 2):g}", np.array([0, 1, 1 + w, w]), 0))
            ts.append(np.full(len(corner), by_angle[key]))
            us.append(np.full(len(corner), x))
            ps.append(corner)
    order = np.argsort([float(k.name[1:]) for k in kinds])
    rank = np.argsort(order)
    kinds = [kinds[i] for i in order]
    for i, k in enumerate(kinds):
        k.color = i
    t = rank[np.concatenate(ts)]
    p = np.concatenate(ps)
    p = p - p.mean()
    note = "" if regular else "Three or more grid lines meet in a point here: a singular grid, so some rhombs overlap. Nudge an offset."
    return Patch(kinds, t, np.concatenate(us), np.zeros(len(t), bool), p, lines, depth, note=note)


SQUARE = np.array([0, 1, 1 + 1j, 1j])


def _wang(d, depth, limit):
    from .wang import fill

    n = max(2, min(depth * 4, 40))
    got = fill([c for _, c in d.wang], n, n)
    colors = sorted({x for _, c in d.wang for x in c})
    c0 = 0.5 + 0.5j
    kinds = []
    for name, (r, top, l, b) in d.wang:
        z = SQUARE
        parts = [((z[1], z[2], c0), r), ((z[2], z[3], c0), top), ((z[3], z[0], c0), l), ((z[0], z[1], c0), b)]
        kinds.append(Kind(name, z, len(kinds), [(np.array(q), colors.index(c)) for q, c in parts]))
    if got.cells is None:
        return Patch(kinds, np.zeros(0, int), np.zeros(0, complex), np.zeros(0, bool), np.zeros(0, complex), n, depth, note=got.said)
    y, x = np.mgrid[0:n, 0:n]
    return Patch(kinds, got.cells.ravel(), np.ones(n * n, complex), np.zeros(n * n, bool), (x + 1j * y).ravel().astype(complex), n, depth, note=got.said)


# --- The spectre, in exact arithmetic ------------------------------------------------------------
#
# Every vertex of a Tile(1,1) tiling is an integer combination of the twelfth roots of unity.
# Write one as (a, b, c, d) = a + b w + c w^2 + d w^3 with w = e(30). The even part (a, c) is spanned by
# the edges at multiples of 60 degrees, the odd part (b, d) by the others, so scaling them apart by two
# lengths is a linear map: it turns the same tiling into one by Tile(a,b) and Tile(b,a), hats and turtles.
# Rules: Smith, Myers, Kaplan, Goodman-Strauss, "A chiral aperiodic monotile" (2023), as in Kaplan's spectre.js.

_W = np.zeros((12, 4), int)  # w^k in the basis 1, w, w^2, w^3, by w^4 = w^2 - 1
_W[0] = [1, 0, 0, 0]
for _k in range(1, 12):
    _a, _b, _c, _d = _W[_k - 1]
    _W[_k] = [-_d, _a, _b + _d, _c]

_TURNS = [0, -2, 1, 3, 0, 2, 5, 7, 4, 6, 6, 8, 11, 9]  # the 14 edges, in twelfths of a turn
SPECTRE = np.zeros((14, 4), int)
for _k in range(1, 14):
    SPECTRE[_k] = SPECTRE[_k - 1] + _W[_TURNS[_k - 1] % 12]
_KEYS = (3, 5, 7, 11)
_RULES = {
    "Gamma": "Pi Delta - Theta Sigma Xi Phi Gamma", "Delta": "Xi Delta Xi Phi Sigma Pi Phi Gamma",
    "Theta": "Psi Delta Pi Phi Sigma Pi Phi Gamma", "Lambda": "Psi Delta Xi Phi Sigma Pi Phi Gamma",
    "Xi": "Psi Delta Pi Phi Sigma Psi Phi Gamma", "Pi": "Psi Delta Xi Phi Sigma Psi Phi Gamma",
    "Sigma": "Xi Delta Xi Phi Sigma Pi Lambda Gamma", "Phi": "Psi Delta Psi Phi Sigma Pi Phi Gamma",
    "Psi": "Psi Delta Psi Phi Sigma Psi Phi Gamma",
}


def _turned(v, k):
    """v * w^k for rows of integer 4-vectors; k an int or one per row."""
    v, k = np.atleast_2d(v), np.broadcast_to(np.asarray(k) % 12, (len(np.atleast_2d(v)),))
    out = np.zeros_like(v)
    for b in range(4):
        out += v[:, b : b + 1] * _W[(k + b) % 12]
    return out


def _mirror(v):
    """The reflection x -> -x: z -> -conj z, so w^k -> w^(6-k)."""
    v = np.atleast_2d(v)
    return sum(v[:, b : b + 1] * _W[(6 - b) % 12] for b in range(4))


def _apply(k, m, q, v):
    """Reflect (when m), turn by k, move by q."""
    v = np.atleast_2d(v)
    w = np.where(np.broadcast_to(np.asarray(m), (len(v),))[:, None], _mirror(v), v)
    return _turned(w, k) + q


@lru_cache(maxsize=16)
def spectre_cells(start: str, steps: int):
    """The spectres of a metatile after ``steps`` rounds: turns, mirrored, integer positions, metatile labels.

    Each round is Kaplan's: place eight pieces by their key points, then reflect the lot.
    """
    zero = np.zeros((1, 4), int)
    base = (np.array([0]), np.array([False]), zero)
    mystic_at = SPECTRE[8:9]
    sys = {}
    for i, name in enumerate(METAS):
        if name == "Gamma":
            sys[name] = (np.array([0, 1]), np.array([False, False]), np.vstack([zero, mystic_at]), np.array([0, 9]))
        else:
            sys[name] = (*base, np.array([i]))
    quad = SPECTRE[list(_KEYS)]
    for _ in range(steps):
        places, total = [(0, np.zeros(4, int))], 0
        tq = quad.copy()
        for turn, frm, to in ((2, 3, 1), (0, 2, 0), (2, 3, 1), (2, 3, 1), (0, 2, 0), (2, 3, 1), (-4, 3, 3)):
            total += turn
            k0, q0 = places[-1]
            tq = _turned(quad, total)
            places.append((total % 12, _apply(k0, False, q0, quad[frm : frm + 1])[0] - tq[to]))
        new = {}
        for name, row in _RULES.items():
            ks, ms, qs, ls = [], [], [], []
            for (k0, q0), child in zip(places, row.split()):
                if child == "-":
                    continue
                k, m, q, lab = sys[child]
                q2 = _mirror(_turned(q, k0) + q0)
                # reflect . turn(k0+k) . maybe mirror  =  turn(-(k0+k)) . reflect . maybe mirror
                ks.append((-(k0 + k)) % 12)
                ms.append(~m)
                qs.append(q2)
                ls.append(lab)
            new[name] = tuple(map(np.concatenate, (ks, ms, qs, ls)))
        at = lambda i, j: _mirror(_apply(*(places[i][0], False, places[i][1]), quad[j : j + 1]))[0]
        quad = np.array([at(6, 2), at(5, 1), at(3, 2), at(0, 1)])
        sys = new
    return sys[start]


def stretch(v, a: float, b: float):
    """Integer vectors to the plane, edges at even turns ``a`` long and at odd turns ``b``."""
    w = np.exp(1j * math.pi / 6)
    return a * (v[:, 0] + v[:, 2] * w**2) + b * (v[:, 1] * w + v[:, 3] * w**3)


def _spectre(d, depth, limit):
    steps = max(0, min(depth, 4))
    while True:
        k, m, q, lab = spectre_cells(d.start, steps)
        if len(k) <= limit:
            break
        steps -= 1
    a, b = d.edges
    odd = (k % 2 == 1)
    even_tile, odd_tile = stretch(SPECTRE, a, b), None
    # An odd tile sees the two lengths swapped in its own frame.
    odd_tile = stretch(SPECTRE, b, a)
    same = abs(a - b) < 1e-12
    names = ("Spectre", "Mystic") if same else (f"Tile({a:g},{b:g})", f"Tile({b:g},{a:g})")
    kinds = [Kind(names[0], even_tile, 0), Kind(names[1], odd_tile, 1)]
    # z -> -conj z is flip followed by a half turn.
    u = np.exp(1j * math.pi / 6 * (k + np.where(m, 6, 0)))
    out = Patch(kinds, odd.astype(int), u, m, stretch(q, a, b), steps, depth, group=lab)
    if depth > steps:
        out.note = f"Step {steps} is the largest drawn: {len(k):,} tiles."
    return out
