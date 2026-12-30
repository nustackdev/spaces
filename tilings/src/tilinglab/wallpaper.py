"""The seventeen wallpaper groups, from their generators: orbits, symmetry elements, signatures, tilings.

An operation is (W, w): x -> W x + w in lattice coordinates, W an integer matrix, w a fraction. The general
positions are those of the International Tables, volume A. Everything else here is worked out from them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction as F

import numpy as np

from .lang import number, point

OBLIQUE, RECT, RHOMBIC, SQUARE, HEX = "oblique", "rectangular", "rhombic", "square", "hexagonal"
_h = F(1, 2)


def _op(a, b, c, d, x=0, y=0):
    return ((a, b), (c, d)), (F(x) % 1, F(y) % 1)


_1, _2 = _op(1, 0, 0, 1), _op(-1, 0, 0, -1)
_C = _op(1, 0, 0, 1, _h, _h)
_4 = [_op(0, -1, 1, 0), _op(0, 1, -1, 0)]
_3 = [_op(0, -1, 1, -1), _op(-1, 1, -1, 0)]
_6 = [_op(0, 1, -1, 1), _op(1, -1, 1, 0)]
_M31 = [_op(0, -1, -1, 0), _op(-1, 1, 0, 1), _op(1, 0, 1, -1)]
_M13 = [_op(0, 1, 1, 0), _op(1, -1, 0, -1), _op(-1, 0, -1, 1)]


def _centred(ops):
    return ops + [(w, tuple((a + b) % 1 for a, b in zip(v, (_h, _h)))) for w, v in ops]


GROUPS = {
    "p1": (OBLIQUE, [_1], "o"),
    "p2": (OBLIQUE, [_1, _2], "2222"),
    "pm": (RECT, [_1, _op(-1, 0, 0, 1)], "**"),
    "pg": (RECT, [_1, _op(-1, 0, 0, 1, 0, _h)], "××"),
    "cm": (RHOMBIC, _centred([_1, _op(-1, 0, 0, 1)]), "*×"),
    "pmm": (RECT, [_1, _2, _op(-1, 0, 0, 1), _op(1, 0, 0, -1)], "*2222"),
    "pmg": (RECT, [_1, _2, _op(-1, 0, 0, 1, _h, 0), _op(1, 0, 0, -1, _h, 0)], "22*"),
    "pgg": (RECT, [_1, _2, _op(-1, 0, 0, 1, _h, _h), _op(1, 0, 0, -1, _h, _h)], "22×"),
    "cmm": (RHOMBIC, _centred([_1, _2, _op(-1, 0, 0, 1), _op(1, 0, 0, -1)]), "2*22"),
    "p4": (SQUARE, [_1, _2, *_4], "442"),
    "p4m": (SQUARE, [_1, _2, *_4, _op(-1, 0, 0, 1), _op(1, 0, 0, -1), _op(0, 1, 1, 0), _op(0, -1, -1, 0)], "*442"),
    "p4g": (SQUARE, [_1, _2, *_4, _op(-1, 0, 0, 1, _h, _h), _op(1, 0, 0, -1, _h, _h), _op(0, 1, 1, 0, _h, _h), _op(0, -1, -1, 0, _h, _h)], "4*2"),
    "p3": (HEX, [_1, *_3], "333"),
    "p3m1": (HEX, [_1, *_3, *_M31], "*333"),
    "p31m": (HEX, [_1, *_3, *_M13], "3*3"),
    "p6": (HEX, [_1, *_3, _2, *_6], "632"),
    "p6m": (HEX, [_1, *_3, _2, *_6, *_M31, *_M13], "*632"),
}
NOTES = {
    "p1": "Translations only.", "p2": "Half turns, four classes of them.", "pm": "Parallel mirrors, two classes.",
    "pg": "Glide reflections and nothing else but translations. No fixed point anywhere.",
    "cm": "Mirrors with glides halfway between them.", "pmm": "The kaleidoscope of a rectangle.",
    "pmg": "Mirrors one way, half turns off the mirrors.", "pgg": "Glides both ways, half turns between them.",
    "cmm": "Two ways of mirrors, and half turns that lie off them.", "p4": "Quarter turns, no reflection.",
    "p4m": "The kaleidoscope of the 45-45-90 triangle.", "p4g": "Quarter turns off the mirrors. The group of the Cairo tiling.",
    "p3": "Three classes of third turns, no reflection.", "p3m1": "The kaleidoscope of the equilateral triangle: every centre is on a mirror.",
    "p31m": "One class of third turns lies off the mirrors.", "p6": "Sixth turns, no reflection.",
    "p6m": "The kaleidoscope of the 30-60-90 triangle, the largest group there is.",
}


def basis(name: str, stretch: float = 0.62, lean: float = 72.0) -> np.ndarray:
    """The lattice basis as columns. ``stretch`` and ``lean`` move only what the group leaves free."""
    kind = GROUPS[name][0]
    r = math.radians
    if kind == OBLIQUE:
        return np.array([[1, stretch * math.cos(r(lean))], [0, stretch * math.sin(r(lean))]]) * 1.25
    if kind in (RECT, RHOMBIC):
        return np.array([[1, 0], [0, stretch * 1.6]]) * (1.1 if kind == RECT else 1.4)
    if kind == SQUARE:
        return np.eye(2) * 1.3
    return np.array([[1, -0.5], [0, 3**0.5 / 2]]) * 1.35


def compose(a, b):
    (W, w), (V, v) = a, b
    m = tuple(tuple(sum(W[i][k] * V[k][j] for k in range(2)) for j in range(2)) for i in range(2))
    return m, tuple((sum(W[i][k] * v[k] for k in range(2)) + w[i]) % 1 for i in range(2))


@dataclass
class Element:
    kind: str  # "2".."6", "mirror", "glide"
    at: tuple  # a point, lattice coordinates
    along: tuple | None = None  # an axis direction, lattice coordinates
    order: int = 0


def elements(name: str) -> list[Element]:
    """The rotation centres and the axes that meet one cell. Each centre once, with its full order."""
    ops = GROUPS[name][1]
    turns: dict[tuple, int] = {}
    lines: dict[tuple, str] = {}
    for W, w in ops:
        (a, b), (c, d) = W
        det, tr = a * d - b * c, a + d
        for i in range(-2, 3):
            for j in range(-2, 3):
                v = (w[0] + i, w[1] + j)
                if det == 1 and tr != 2:
                    # (1 - W) x = v
                    p, q, r, s = 1 - a, -b, -c, 1 - d
                    k = p * s - q * r
                    x = (F(s * v[0] - q * v[1]) / k, F(p * v[1] - r * v[0]) / k)
                    if 0 <= x[0] < 1 and 0 <= x[1] < 1:
                        turns[x] = max(turns.get(x, 0), {-1: 3, 0: 4, 1: 6, -2: 2}[tr])
                elif det == -1:
                    g = ((a * v[0] + b * v[1] + v[0]) / 2, (c * v[0] + d * v[1] + v[1]) / 2)  # along the axis
                    t = (v[0] - g[0], v[1] - g[1])  # across it, so the axis passes t/2
                    at = (t[0] / 2, t[1] / 2)
                    way = _axis(W)
                    # Name the line by where it is: the value of its normal form there.
                    n = (-way[1], way[0])
                    key = (way, n[0] * at[0] + n[1] * at[1])
                    kind = "mirror" if g == (0, 0) else "glide"
                    if lines.get(key) != "mirror":
                        lines[key] = kind
    # A 6-fold centre is also a 3-fold and a 2-fold one, a 4-fold also 2-fold: the largest order was kept,
    # but a centre met by both a 3 and a 2 is a 6.
    out = [Element(str(o), x, order=o) for x, o in turns.items()]
    for (way, k), kind in lines.items():
        n = (-way[1], way[0])
        at = (k / n[0], F(0)) if n[0] else (F(0), k / n[1])
        out.append(Element(kind, at, way))
    return out


def _axis(W):
    """A primitive lattice vector fixed by the reflection W."""
    (a, b), (c, d) = W
    v = (a + 1, c) if (a + 1, c) != (0, 0) else (b, d + 1)
    g = math.gcd(*v)
    v = (v[0] // g, v[1] // g)
    return v if v > (0, 0) else (-v[0], -v[1])


def signature(name: str) -> str:
    """Conway's orbifold signature, counted from the elements: the centres, the mirrors, the glides, up to the group."""
    ops, els = GROUPS[name][1], elements(name)
    act = lambda op, x: tuple((sum(op[0][i][k] * x[k] for k in range(2)) + op[1][i]) % 1 for i in range(2))
    mirrors = [e for e in els if e.kind == "mirror"]
    on = lambda x: any(
        (-(m.along[1]) * (x[0] + i - m.at[0]) + m.along[0] * (x[1] + j - m.at[1])) == 0
        for m in mirrors for i in range(-2, 3) for j in range(-2, 3))
    free, corner, seen = [], [], set()
    for e in els:
        if e.order and e.at not in seen:
            seen |= {act(op, e.at) for op in ops}
            (corner if on(e.at) else free).append(e.order)
    # Mirror lines up to the group, grouped into the boundary circles of the orbifold.
    circles = _circles(name, mirrors, bool(corner))
    s = "".join(map(str, sorted(free, reverse=True)))
    s += "*" * circles + "".join(map(str, sorted(corner, reverse=True)))
    # What is left of the Euler characteristic, which is 0 here, is made up by crosscaps and handles.
    left = F(2) - sum(F(n - 1, n) for n in free) - circles - sum(F(n - 1, 2 * n) for n in corner)
    if left == 2:
        # No points, no mirrors: a torus, or a Klein bottle when there is a glide.
        return "××" if any(e.kind == "glide" for e in els) else "o"
    return s + "×" * int(left)


def _circles(name, mirrors, corners) -> int:
    if not mirrors:
        return 0
    if corners:
        return 1  # with corners on it: in the plane groups a cornered boundary is the only one
    ops, seen, n = GROUPS[name][1], set(), 0
    for m in mirrors:
        val = lambda way, at: (way, (-way[1] * at[0] + way[0] * at[1]) % 1)
        if val(m.along, m.at) in seen:
            continue
        n += 1
        for W, w in ops:
            way = tuple(sum(W[i][k] * m.along[k] for k in range(2)) for i in range(2))
            way = way if way > (0, 0) else (-way[0], -way[1])
            at = tuple(sum(W[i][k] * m.at[k] for k in range(2)) + w[i] for i in range(2))
            seen.add(val(way, at))
    return n


def dirichlet(name: str, at: tuple[float, float], stretch=0.62, lean=72.0):
    """The Voronoi cell of a point among its orbit. The group carries it to every other cell, so it tiles.

    Returns the cell's corners, and the operations (as z -> p + u * z or conj z) that place it once per orbit point
    in a lattice cell. None when the point is so close to a centre or mirror that its orbit collapses.
    """
    from scipy.spatial import Voronoi

    A = basis(name, stretch, lean)
    maps = []
    for W, w in GROUPS[name][1]:
        L = A @ np.array(W, float) @ np.linalg.inv(A)
        t = A @ np.array([float(x) for x in w])
        flip = np.linalg.det(L) < 0
        u = complex(L[0, 0], L[1, 0])
        maps.append((u / abs(u), bool(flip), complex(*t)))
    x = complex(*(A @ np.array(at)))
    a, b = complex(*A[:, 0]), complex(*A[:, 1])
    home = [p + u * (x.conjugate() if f else x) for u, f, p in maps]
    orbit = np.array([h + i * a + j * b for h in home for i in range(-3, 4) for j in range(-3, 4)])
    mine = int(np.argmin(np.abs(orbit - x)))
    if np.sort(np.abs(orbit - x))[1] < 0.02:
        return None
    v = Voronoi(np.column_stack([orbit.real, orbit.imag]))
    region = v.regions[v.point_region[mine]]
    z = np.array([complex(*v.vertices[i]) for i in region])
    z = z[np.argsort(np.angle(z - x))]
    keep = np.abs(z - np.roll(z, 1)) > 1e-7
    return z[keep], maps, (a, b)


def as_text(name: str, at, stretch=0.62, lean=72.0) -> str:
    """The Voronoi tiling of a point's orbit, as a definition for the workbench."""
    got = dirichlet(name, at, stretch, lean)
    if got is None:
        raise ValueError("the point sits on a symmetry of the group: move it off")
    z, maps, (a, b) = got
    c = z.mean()
    pt = lambda w: point(complex(round(w.real, 9), round(w.imag, 9)))
    out = [f"name {name} Voronoi tiling", f"# One tile, carried to every other by {name}.", f"lattice {pt(a)} {pt(b)}",
           "tile V: " + ", ".join(pt(w - c) for w in z), "place:"]
    for u, f, p in maps:
        q = p + u * (c.conjugate() if f else c)
        d = math.degrees(math.atan2(u.imag, u.real)) % 360
        out.append(f"  V at {pt(q)}" + (f" turn {number(round(d, 9))}" if d > 1e-7 else "") + (" flip" if f else ""))
    return "\n".join(out) + "\n"
