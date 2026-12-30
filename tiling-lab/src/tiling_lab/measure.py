"""What can be computed about a tiling: from its rule exactly, from a grown patch by looking."""

from __future__ import annotations

import math
from collections import Counter, defaultdict

import numpy as np
from scipy.spatial import cKDTree

from .lang import Definition
from .patch import Patch, grow, matrix, sizes

# --- From the substitution matrix ----------------------------------------------------------------


def algebra(d: Definition) -> dict:
    """The substitution matrix and what follows from it. Factors are exact (sympy over the integers)."""
    import sympy as sp

    m = matrix(d)
    names = list(d.tiles)
    x = sp.symbols("x")
    poly = sp.Matrix(m.tolist()).charpoly(x).as_expr()
    w, v = np.linalg.eig(m.astype(float))
    lead = int(np.argmax(np.abs(w)))
    pf = float(abs(w[lead]))
    freq = np.abs(np.real(v[:, lead]))
    freq = freq / freq.sum() if freq.sum() else freq
    prim = _primitive(m)
    lam = complex(d.inflate)
    out = {
        "names": names, "matrix": m.tolist(), "charpoly": pretty(sp.factor(poly)),
        "growth": pf, "inflation": abs(lam), "turned": abs(lam.imag) > 1e-12,
        "frequency": freq.tolist() if prim else None, "primitive": prim,
    }
    # The algebraic integer behind the inflation: the factor of the characteristic polynomial of the
    # lengths, found from |lam|^2 = growth.
    factors = [f for f, _ in sp.factor_list(poly)[1]]
    mine = min(factors, key=lambda f: min((abs(complex(r) - pf) for r in sp.Poly(f, x).nroots()), default=9e9)) if factors else x
    min_growth = sp.Poly(mine, x)
    lift = [f for f, _ in sp.factor_list(min_growth.as_expr().subs(x, x**2))[1]]
    if not out["turned"]:
        near = lambda f: min(abs(complex(r) - abs(lam)) for r in sp.Poly(f, x).nroots(n=20))
        mine = min(lift, key=near)
        exact = near(mine) < 1e-9
        p = sp.Poly(mine, x)
        others = sorted((complex(r) for r in p.nroots(n=20)), key=lambda r: abs(r - abs(lam)))[1:]
    else:
        # A turned inflation is a complex number. Its own minimal polynomial needs its exact form.
        exact, p, others = False, None, []
    if exact:
        size = max((abs(r) for r in others), default=0.0)
        out |= {
            "minpoly": pretty(p.as_expr()), "degree": p.degree(), "conjugates": [[r.real, r.imag] for r in others],
            "second": size, "pisot": bool(size < 1 - 1e-9), "salem": bool(abs(size - 1) < 1e-9),
            "unimodular": abs(int(p.eval(0))) == 1,
        }
    else:
        out |= {"minpoly": None, "degree": None, "conjugates": [], "second": None, "pisot": None, "salem": None, "unimodular": None}
    return out


SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def pretty(e) -> str:
    import re

    s = str(e)
    s = re.sub(r"\*\*(\d+)", lambda m: m[1].translate(SUP), s)
    return s.replace("*", "").replace("-", "−")


def _primitive(m) -> bool:
    a = (m > 0).astype(int)
    b = a.copy()
    for _ in range(len(m) ** 2 - 2 * len(m) + 2):
        if (b > 0).all():
            return True
        b = ((b @ a) > 0).astype(int)
    return bool((b > 0).all())


def scale_fault(d: Definition) -> list[str]:
    """Tiles whose rule has the wrong total area."""
    a = np.array([t.area for t in d.tiles.values()])
    got = a @ matrix(d)
    want = abs(complex(d.inflate)) ** 2 * a
    return [n for n, g, w in zip(d.tiles, got, want) if d.rules.get(n) and abs(g - w) > 1e-6 * w]


# --- Vertices and their stars ---------------------------------------------------------------------


def vertices(patch: Patch):
    """The distinct corners, as (points, for every tile corner: (tile, corner number, vertex number))."""
    zs, tiles, nums = [], [], []
    for _, at, z in patch.corners():
        zs.append(z.ravel())
        tiles.append(np.repeat(at, z.shape[1]))
        nums.append(np.tile(np.arange(z.shape[1]), len(at)))
    if not zs:
        return np.zeros(0, complex), (np.zeros(0, int),) * 3
    z, tiles, nums = map(np.concatenate, (zs, tiles, nums))
    # Cells of 1e-4, shifted by an odd amount so round coordinates never sit on a cell's edge.
    q = np.floor(np.column_stack([z.real, z.imag]) * 1e4 + 0.38196601).astype(np.int64)
    _, first, which = np.unique(q, axis=0, return_index=True, return_inverse=True)
    return z[first], (tiles, nums, which.ravel())


def _marks(kinds) -> dict:
    """A number for each corner of each tile as it lies: (kind, corner, mirrored) -> what it looks like from there.

    Walk the outline counterclockwise from the corner and note angles and lengths. Corners that a symmetry of
    the tile exchanges get the same number, so a rhomb has two kinds of corner and a square one.
    """
    seen, out = {}, {}
    for k, kind in enumerate(kinds):
        for flip in (False, True):
            z = np.conj(kind.pts)[::-1] if flip else kind.pts
            n = len(z)
            e = np.roll(z, -1) - z
            word = [(round(float(np.angle(-e[i - 1] / e[i]) % (2 * math.pi)), 5), round(float(abs(e[i])), 5)) for i in range(n)]
            for i in range(n):
                w = (kind.name, *word[i:], *word[:i])
                out[k, n - 1 - i if flip else i, flip] = seen.setdefault(w, len(seen))
    return out


def stars(patch: Patch, most: int = 24) -> dict:
    """The vertex stars: how the tiles meet around a corner, up to rotation, mirror images apart.

    Tiles count by shape and kind: turning a symmetric tile into itself changes nothing here.

    A corner that lies inside another tile's edge counts that tile as a straight angle there, with how far
    along it lies. Only corners surrounded on all sides are counted.
    """
    pts, (tiles, nums, which) = vertices(patch)
    if not len(pts):
        return {"stars": [], "inside": 0, "edge_to_edge": None, "vertices": 0}
    at = defaultdict(list)  # vertex -> [(start angle, width, label, tile)]
    n_kind = [len(k.pts) for k in patch.kinds]
    where = np.zeros(len(tiles), int)
    tree = cKDTree(np.column_stack([pts.real, pts.imag]))
    broken, marks = 0, _marks(patch.kinds)
    for k, ids, z in patch.corners():
        n = n_kind[k]
        fl = patch.f[ids]
        for c in range(n):
            here, nxt, prv = z[:, c], z[:, (c + 1) % n], z[:, c - 1]
            a, b = np.where(fl, prv - here, nxt - here), np.where(fl, nxt - here, prv - here)
            start = np.angle(a)
            wide = np.angle(b / a) % (2 * math.pi)
            q = tree.query(np.column_stack([here.real, here.imag]))[1]
            for i in range(len(ids)):
                at[q[i]].append((start[i], wide[i], (marks[k, c, bool(fl[i])], 0), ids[i]))
            # Corners strictly inside this edge.
            mid, half = (here + nxt) / 2, np.abs(nxt - here) / 2
            near = tree.query_ball_point(np.column_stack([mid.real, mid.imag]), half + 1e-6)
            for i, vs in enumerate(near):
                if len(vs) <= 2:
                    continue
                e = nxt[i] - here[i]
                for v in vs:
                    r = (pts[v] - here[i]) / e
                    if abs(r.imag) * abs(e) < 1e-5 and 1e-4 < r.real * abs(e) and r.real < 1 - 1e-4 / abs(e):
                        s = np.angle(-e if fl[i] else e)
                        # The edge by the corner it leaves counterclockwise, and how far from there.
                        mark = marks[k, (c + 1) % n if fl[i] else c, bool(fl[i])]
                        at[v].append((s, math.pi, (mark, round(1 - r.real if fl[i] else r.real, 4)), ids[i]))
                        broken += 1
    count, sample = Counter(), {}
    for v, parts in at.items():
        if abs(sum(p[1] for p in parts) - 2 * math.pi) > 1e-4:
            continue
        parts.sort()
        word = [p[2] for p in parts]
        n = len(word)
        best = min(tuple(word[(i + j) % n] for j in range(n)) for i in range(n))
        count[best] += 1
        sample.setdefault(best, (v, [p[3] for p in parts]))
    inside = sum(count.values())
    kinds = []
    for word, c in count.most_common(most):
        v, ids = sample[word]
        kinds.append({"count": c, "share": c / inside, "at": pts[v], "tiles": ids, "degree": len(ids)})
    return {"stars": kinds, "kinds": len(count), "inside": inside, "edge_to_edge": broken == 0, "vertices": len(pts)}


def orientations(patch: Patch) -> int:
    """The most directions that any one kind of tile takes in the patch, each hand by itself.

    A direction is how the tile lies as a shape: turning a domino by half a turn gives no new one, and a
    mirrored tile that is its own mirror image is the same tile.
    """
    if not len(patch):
        return 0
    marks, best = _marks(patch.kinds), 0
    for k, at, z in patch.corners():
        n, ways = z.shape[1], set()
        for flip in (False, True):
            z1 = z[patch.f[at] == flip]
            if not len(z1):
                continue
            low = min(marks[k, c, flip] for c in range(n))
            turns = []
            for c in range(n):
                if marks[k, c, flip] == low:
                    e = z1[:, c - 1 if flip else (c + 1) % n] - z1[:, c]
                    turns.append(np.round(np.angle(e * np.exp(0.01j)) * 1e4).astype(int))
            ways |= {(low, t) for t in np.min(turns, axis=0).tolist()}
        for low in {w for w, _ in ways}:
            best = max(best, sum(w == low for w, _ in ways))
    return best


def profile(d: Definition, depth: int, limit: int = 3000) -> list[dict]:
    """Vertex stars and orientations at each step: they stop growing when there is finite local complexity."""
    rows = []
    for n in range(1, depth + 1):
        if sizes(d, n)[-1] > limit or len(sizes(d, n)) <= n:
            break
        p = grow(d, n)
        s = stars(p)
        rows.append({"step": n, "tiles": len(p), "stars": s["kinds"], "ways": orientations(p)})
    return rows


# --- Neighbours ------------------------------------------------------------------------------------


def neighbours(d: Definition, cap: int = 2000, seconds: float = 12.0) -> dict:
    """All pairs of tiles that share a stretch of edge, up to rotation, found by closing up under the rule.

    Two neighbours in a deeper patch come from one supertile or from two neighbouring ones. So start with the
    pairs inside each supertile, and keep replacing pairs by the neighbours across their common edge. If that
    stops, the list is complete, and finitely many neighbour pairs mean finite local complexity up to
    rotation. If it passes the cap it says nothing for sure. Positions are floats, matched to 1e-4.
    """
    import time as clock

    from .patch import _arrays, spread

    t0, names = clock.monotonic(), list(d.tiles)
    index = {n: i for i, n in enumerate(names)}
    lam = complex(d.inflate)
    pts = [d.tiles[n].pts for n in names]
    kids = [_arrays(d.rules[n], index) for n in names]

    def split(k, u, f, p):
        """The pieces of a placed tile's supertile."""
        t, cu, cf, cp = kids[k]
        w = u * (lam / lam.conjugate() if f else 1)
        side = np.conj if f else (lambda z: z)
        return t, w * side(cu), cf ^ f, lam * p + w * side(cp)

    def edges(t, u, f, p):
        a, b, own = [], [], []
        for i in range(len(t)):
            z = spread(pts[t[i]], u[i : i + 1], f[i : i + 1], p[i : i + 1])[0]
            z = z[::-1] if f[i] else z
            a.append(z)
            b.append(np.roll(z, -1))
            own.append(np.full(len(z), i))
        return np.concatenate(a), np.concatenate(b), np.concatenate(own)

    def touching(A, B):
        """Index pairs whose outlines run along each other, in opposite senses, for some length."""
        a0, a1, i = A
        b0, b1, j = B
        e = a1 - a0
        size = np.abs(e)
        w = e / size
        s, t = (b0[None, :] - a0[:, None]) / w[:, None], (b1[None, :] - a0[:, None]) / w[:, None]
        flat = (np.abs(s.imag) < 1e-5) & (np.abs(t.imag) < 1e-5) & (s.real > t.real)
        over = np.minimum(s.real, size[:, None]) - np.maximum(t.real, 0)
        m, n = np.nonzero(flat & (over > 1e-4))
        return {(int(x), int(y)) for x, y in zip(i[m], j[n])}

    def key(ka, ua, fa, pa, kb, ub, fb, pb):
        # b as a sees it, a moved home by a rotation and a shift. Its hand stays, mirror images are apart.
        u, p = ub / ua, (pb - pa) / ua
        r = round(float(np.angle(u * np.exp(0.01j))) * 1e4)
        return (ka, bool(fa), kb, bool(fb), r, math.floor(p.real * 1e4 + 0.382), math.floor(p.imag * 1e4 + 0.382)), (ka, 1 + 0j, bool(fa), 0j, kb, u, bool(fb), p)

    seen, todo = {}, []

    def meet(x, y):
        one, two = key(*x, *y), key(*y, *x)
        k, pair = min(one, two, key=lambda q: q[0])
        if k not in seen:
            seen[k] = True
            todo.append(pair)

    # Only tiles, and hands of them, that the start tile leads to.
    reach, new = set(), [(index[d.start], False)]
    while new:
        k, flip = new.pop()
        if (k, flip) in reach:
            continue
        reach.add((k, flip))
        parts = split(k, 1 + 0j, flip, 0j)
        new += [(int(t), bool(f)) for t, f in zip(parts[0], parts[2])]
        E = edges(*parts)
        for i, j in touching(E, E):
            if i < j:
                meet(tuple(q[i] for q in parts), tuple(q[j] for q in parts))
    rounds = 0
    while todo:
        now, todo[:] = list(todo), []
        rounds += 1
        for ka, ua, fa, pa, kb, ub, fb, pb in now:
            if len(seen) > cap or clock.monotonic() - t0 > seconds:
                return {"closed": False, "pairs": len(seen), "rounds": rounds}
            P, Q = split(ka, ua, fa, pa), split(kb, ub, fb, pb)
            for i, j in touching(edges(*P), edges(*Q)):
                meet(tuple(q[i] for q in P), tuple(q[j] for q in Q))
    return {"closed": True, "pairs": len(seen), "rounds": rounds}


# --- Diffraction ----------------------------------------------------------------------------------


def diffraction(patch: Patch, size: int = 1024, reach: float | None = None):
    """|sum over corners of exp(-i k x)|^2 / N^2 on a square of k, by FFT, with a smooth window.

    Returns (intensity, largest |k| on the axes in cycles per unit length).
    """
    pts, _ = vertices(patch)
    if len(pts) < 8:
        return None, 0.0
    c = pts.mean()
    r = np.abs(pts - c)
    # The largest disc that the patch fills, as seen from its middle: the outline must not diffract.
    ang = np.angle(pts - c)
    bins = np.floor((ang + math.pi) / (2 * math.pi) * 36).astype(int) % 36
    rim = np.array([r[bins == b].max() if (bins == b).any() else 0 for b in range(36)])
    radius = max(np.percentile(rim, 10), r.max() * 0.35)
    keep = r < radius
    x, w = pts[keep] - c, np.cos(r[keep] / radius * math.pi / 2) ** 2
    typical = math.sqrt(math.pi * radius**2 / max(keep.sum(), 1))  # spacing between corners
    reach = reach or 3.2 / typical
    step = 1 / (4 * reach)  # sampled at twice what is shown, so nothing folds in from outside
    grid = np.zeros((size * 2, size * 2))
    span = size * 2 * step
    if span < 2.1 * radius:
        size2 = int(2.1 * radius / step) + 2
        grid = np.zeros((size2, size2))
        span = size2 * step
    n = len(grid)
    fx, fy = x.real / step + n / 2, x.imag / step + n / 2
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    ax, ay = fx - ix, fy - iy
    for dx, wx in ((0, 1 - ax), (1, ax)):
        for dy, wy in ((0, 1 - ay), (1, ay)):
            np.add.at(grid, ((iy + dy) % n, (ix + dx) % n), w * wx * wy)
    a = np.fft.fftshift(np.abs(np.fft.fft2(np.fft.ifftshift(grid))) ** 2) / w.sum() ** 2
    k = np.fft.fftshift(np.fft.fftfreq(n, step))
    s = np.sinc(k * step) ** 4  # undo the linear binning
    a = a / np.maximum(np.outer(s, s), 1e-3)
    mid = np.abs(k) <= reach
    return a[np.ix_(mid, mid)], reach


def symmetry(a) -> tuple[int, float]:
    """The highest rotation order the diffraction shows, with how well (1 is perfect). 2 when there is none above it."""
    from scipy.ndimage import gaussian_filter, map_coordinates

    n = len(a)
    b = gaussian_filter(np.log10(a + 1e-3), 1.2 * n / 500)
    c = (n - 1) / 2
    rad, th = np.linspace(0.12, 0.92, 110) * c, np.linspace(0, 2 * math.pi, 1440, endpoint=False)
    rr, tt = np.meshgrid(rad, th, indexing="ij")
    ring = map_coordinates(b, [c + rr * np.sin(tt), c + rr * np.cos(tt)], order=1)
    ring = ring - ring.mean(axis=1, keepdims=True)
    power = (ring**2).sum()
    score = lambda m: float((ring * np.roll(ring, 1440 // m, axis=1)).sum() / power)
    # Order 2 is always there: |F(k)| = |F(-k)| for any set of points. So only higher orders say something.
    marks = {m: score(m) for m in (4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24)}
    seen = [m for m, v in marks.items() if v > 0.6]
    best = max(seen) if seen else max(marks, key=marks.get)
    return (best if seen else 2), marks[best]


# --- One flat record, what experiments keep and questions ask about -------------------------------


def facts(d: Definition, patch: Patch) -> dict:
    """Everything a question can ask about, as plain values. A key is absent when it does not apply."""
    s = stars(patch)
    out = {
        "kind": d.kind, "drawn": len(patch), "prototiles": len(patch.kinds), "steps": patch.depth,
        "vertices": s["vertices"], "vertex_stars": s.get("kinds", 0), "edge_to_edge": s["edge_to_edge"],
        "orientations": orientations(patch), "mirrored": bool(patch.f.any() and not patch.f.all()),
    }
    if d.kind == "substitution" and all(d.rules.get(n) for n in d.tiles):
        from .dissect import fault

        a = algebra(d)
        out |= {k: a[k] for k in ("inflation", "growth", "pisot", "unimodular", "primitive", "degree", "minpoly", "second")}
        out["valid"] = not any(any(fault(d, n)) for n in d.tiles)
        if out["valid"]:
            near = neighbours(d)
            out |= {"finite": near["closed"], "neighbours": near["pairs"]}
        rows = profile(d, max(patch.depth, 3))
        if len(rows) > 2:
            out["stars_settled"] = rows[-1]["stars"] == rows[-2]["stars"]
            out["ways_settled"] = rows[-1]["ways"] == rows[-2]["ways"]
    i, _ = diffraction(patch, 384)
    if i is not None:
        out["rotation"] = symmetry(i)[0]
    return out
