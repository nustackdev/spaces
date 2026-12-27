"""Every way to cut an inflated tile into the tiles themselves.

The search is complete. Take the lowest corner (leftmost of those) of what is still uncovered: its angle is
below 180 degrees, so the tile that covers it along its first edge has a corner there and an edge on that
edge. That leaves finitely many placements to try, and the region that remains is smaller. When the search
runs to its end, the list it gives is all there is.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
import shapely
from shapely.geometry import MultiPolygon, Polygon

from .lang import Definition, Placed, Tile

GRID = 1e-7


@dataclass
class Found:
    ways: list[list[Placed]] = field(default_factory=list)
    complete: bool = True
    tried: int = 0
    seconds: float = 0.0


def _poly(z):
    return Polygon(np.column_stack([z.real, z.imag]))


def _key(z):
    """A footprint, whichever corner it is listed from."""
    q = np.round(z * 1e4)
    return tuple(sorted((int(p.real), int(p.imag)) for p in q))


def image(pts, u, flip, at):
    z = at + u * (np.conj(pts) if flip else pts)
    return z[::-1] if flip else z


def _reachable(areas, total, tol=1e-5):
    """Can ``total`` be a sum of tile areas? Remembers its answers."""
    seen: dict[int, bool] = {}
    areas = sorted(set(round(a, 9) for a in areas), reverse=True)

    def ask(x):
        if x < tol:
            return x > -tol
        k = round(x / tol / 4)
        if k not in seen:
            seen[k] = False
            seen[k] = any(x > a - tol and ask(x - a) for a in areas)
        return seen[k]

    return ask


def pieces(shape):
    if isinstance(shape, Polygon):
        return [shape] if shape.area > 1e-7 else []
    if hasattr(shape, "geoms"):
        return [g for s in shape.geoms for g in pieces(s)]
    return []


def _corner(poly):
    """The lowest-leftmost corner and the direction of the edge that leaves it counterclockwise."""
    ring = np.array(poly.exterior.coords)[:-1]
    if poly.exterior.is_ccw is False:
        ring = ring[::-1]
    z = ring[:, 0] + 1j * ring[:, 1]
    keep = []  # drop corners that are not
    n = len(z)
    for i in range(n):
        a, b = z[i] - z[i - 1], z[(i + 1) % n] - z[i]
        if abs((a.conjugate() * b).imag) > 1e-6 * max(abs(a) * abs(b), 1e-12) or (a.conjugate() * b).real < 0:
            keep.append(i)
    z = z[keep]
    low = z.imag.min()
    i = min((k for k in range(len(z)) if z[k].imag < low + 1e-6), key=lambda k: z[k].real)
    out = z[(i + 1) % len(z)] - z[i]
    return z[i], out / abs(out)


def dissections(d: Definition, tile: str, max_ways: int = 400, seconds: float = 20.0, flips: bool = True) -> Found:
    """All dissections of ``inflate * tile`` into the tiles of ``d``, by footprint.

    ``flips=False`` uses the tiles only as drawn, never mirrored.
    """
    t0, out = time.monotonic(), Found()
    lam = complex(d.inflate)
    target = shapely.set_precision(_poly(lam * d.tiles[tile].pts), GRID)
    options = []  # (tile, flip, corner offset, unit along the edge that leaves the corner)
    for t in d.tiles.values():
        for flip in (False, True) if flips else (False,):
            z = image(t.pts, 1, flip, 0)
            n, seen = len(z), []
            for i in range(n):
                e = z[(i + 1) % n] - z[i]
                turned = (z - z[i]) * (abs(e) / e)
                k = _key(turned)
                if k not in seen:  # a symmetric tile fills the same place in several ways: one is enough here
                    seen.append(k)
                    options.append((t, flip, z[i], abs(e) / e, turned, t.area))
    unique, met = [], set()
    for o in options:
        k = (o[0].name, _key(o[4]))
        if k not in met:
            met.add(k)
            unique.append(o)
    unique.sort(key=lambda o: -o[5])
    fits = _reachable([o[5] for o in unique], target.area)
    slack = 4e-6 * max(1.0, target.length)

    exact = [lam * d.tiles[tile].pts]  # the corners as computed, not as clipped

    def true(at, along):
        """The corner and direction the clipped ones stand for: a corner and an edge of something placed."""
        z = np.concatenate(exact)
        e = np.concatenate([np.roll(p, -1) - p for p in exact])
        e = np.concatenate([e, -e]) / np.abs(np.concatenate([e, e]))
        i, j = np.argmin(np.abs(z - at)), np.argmin(np.abs(e - along))
        return (z[i] if abs(z[i] - at) < 1e-4 else at), (e[j] if abs(e[j] - along) < 1e-4 else along)

    def step(left, put):
        if time.monotonic() - t0 > seconds or len(out.ways) >= max_ways:
            out.complete = False
            return
        if not left:
            out.ways.append(list(put))
            return
        # Work on the component with least area: it fails soonest.
        left = sorted(left, key=lambda g: g.area)
        region, rest = left[0], left[1:]
        at, along = true(*_corner(region))
        shapely.prepare(region)
        for t, flip, corner, unit, turned, area in unique:
            if area > region.area + slack:
                continue
            z = at + turned * along
            poly = _poly(z)
            out.tried += 1
            if not region.contains(shapely.Point(poly.representative_point())):
                continue
            if poly.difference(region).area > slack:
                continue
            after = pieces(shapely.difference(region, shapely.set_precision(poly, GRID), grid_size=GRID))
            if not all(fits(g.area) for g in after):
                continue
            u = along * unit
            put.append(Placed(t.name, at - u * corner, math.degrees(np.angle(u)) % 360, flip))
            exact.append(z)
            step(rest + after, put)
            exact.pop()
            put.pop()

    if fits(target.area):
        step([target], [])
    out.ways.sort(key=lambda w: sum(k.flip for k in w))
    out.seconds = time.monotonic() - t0
    return out


def reseats(d: Definition, k: Placed) -> list[Placed]:
    """Every placed tile with the same footprint as ``k``, ``k`` first: its symmetries, and its congruent tiles."""
    from .lang import _unit

    foot = image(d.tiles[k.tile].pts, _unit(k.turn), k.flip, k.at)
    want, out = _key(foot), [k]
    for t in d.tiles.values():
        if len(t.pts) != len(foot):
            continue
        for flip in (False, True):
            z = image(t.pts, 1, flip, 0)
            for i in range(len(z)):
                e, g = z[(i + 1) % len(z)] - z[i], foot[1] - foot[0]
                if abs(abs(e) - abs(g)) > 1e-6:
                    continue
                u = g / e
                at = foot[0] - u * z[i]
                if _key(at + u * z) == want:
                    turn = math.degrees(np.angle(u)) % 360
                    turn = 0.0 if min(turn, 360 - turn) < 1e-7 else turn
                    same = t.name == k.tile and flip == k.flip and abs(np.exp(1j * math.radians(turn - k.turn)) - 1) < 1e-6
                    if not same:
                        out.append(Placed(t.name, at, turn, flip, k.line))
    return out


def fault(d: Definition, tile: str):
    """How a rule misses its inflated tile: (gap, overlap, outside) as shapes, all empty for a dissection."""
    from .lang import _unit

    target = _poly(complex(d.inflate) * d.tiles[tile].pts)
    polys = [_poly(image(d.tiles[k.tile].pts, _unit(k.turn), k.flip, k.at)) for k in d.rules.get(tile, [])]
    done, twice = Polygon(), []
    for p in polys:
        twice += [g for g in pieces(p.intersection(done)) if g.area > 1e-6]
        done = shapely.union(done, p, grid_size=GRID)
    big = lambda s: [g for g in pieces(s) if g.area > 1e-5 * max(target.area, 1) and g.buffer(-1e-5).area > 0]
    return big(target.difference(done)), twice, big(done.difference(target))




def meets(d: Definition, steps=(1, 2, 3, 4), limit: int = 1500) -> bool:
    """Do the tiles meet edge to edge in the patches grown from every tile, at each of ``steps``?"""
    from dataclasses import replace

    from .measure import vertices
    from .patch import grow, sizes

    for n in steps:
        for start in d.tiles:
            e = replace(d, start=start)
            if sizes(e, n)[-1] > limit:
                continue
            p = grow(e, n)
            if len(p) and _t_corners(p, vertices(p)[0]):
                return False
    return True


def _t_corners(patch, pts) -> bool:
    """Is some corner strictly inside some edge?"""
    from scipy.spatial import cKDTree

    tree = cKDTree(np.column_stack([pts.real, pts.imag]))
    for _, _, z in patch.corners():
        a, b = z.ravel(), np.roll(z, -1, axis=1).ravel()
        mid, half = (a + b) / 2, np.abs(b - a) / 2
        for r in np.unique(np.round(half, 6)):
            at = np.abs(half - r) < 1e-5
            pairs = tree.query_ball_point(np.column_stack([mid[at].real, mid[at].imag]), r + 1e-6)
            for i, vs in zip(np.flatnonzero(at), pairs):
                if len(vs) > 2:
                    w = (pts[vs] - a[i]) / (b[i] - a[i])
                    if ((np.abs(w.imag) < 1e-5) & (w.real > 1e-4) & (w.real < 1 - 1e-4)).any():
                        return True
    return False


@dataclass
class Rules:
    found: list[dict[str, list[Placed]]] = field(default_factory=list)
    complete: bool = True
    tried: int = 0
    total: int = 0


def edge_to_edge(d: Definition, seconds: float = 30.0, most: int = 60) -> Rules:
    """Every full set of rules, over all dissections and all ways to seat symmetric tiles, that stays edge to edge.

    Edge to edge is checked on the patches of steps 1 to 7 from each tile. A set that passes is a candidate,
    not a theorem; one that fails is out for good.
    """
    import itertools
    from dataclasses import replace

    t0, out, per = time.monotonic(), Rules(), []
    for name in d.tiles:
        got = dissections(d, name, seconds=seconds / 4)
        out.complete &= got.complete
        ways = []
        for w in got.ways:
            alone = replace(d, rules={name: w}, start=name)
            p = _one_step(alone, name)
            if _t_corners(p, np.concatenate([z.ravel() for _, _, z in p.corners()])):
                continue
            ways += [list(x) for x in itertools.product(*[reseats(d, k) for k in w])]
        per.append(ways)
    out.total = math.prod(len(w) for w in per)
    for pick in itertools.product(*per):
        if time.monotonic() - t0 > seconds or len(out.found) >= most:
            out.complete = False
            break
        out.tried += 1
        rules = dict(zip(d.tiles, pick))
        e = replace(d, rules=rules)
        if meets(e) and meets(e, steps=(5, 6, 7), limit=4000):
            out.found.append(rules)
    return out


def alike(d: Definition, sets: list[dict], limit: int = 1500) -> list[tuple[dict, int]]:
    """Rule sets grouped by the vertex stars they grow, counted with their shares and mirror images as one.

    Relabelling a symmetric tile gives a new rule for the same tiling; this puts such rules together. Two
    different tilings with the same counts would be put together too.
    """
    from dataclasses import replace

    from .measure import stars
    from .patch import grow

    seen: dict[tuple, list] = {}
    for rules in sets:
        key = []
        for start in d.tiles:
            s = stars(grow(replace(d, rules=rules, start=start), 7, limit), most=10**6)
            key.append(tuple(sorted((x["count"], x["degree"]) for x in s["stars"])))
        seen.setdefault(tuple(key), []).append(rules)
    return [(v[0], len(v)) for v in seen.values()]


def _one_step(d, name):
    from .patch import Kind, Patch, _arrays

    names = list(d.tiles)
    t, u, f, p = _arrays(d.rules[name], {n: i for i, n in enumerate(names)})
    return Patch([Kind(n, d.tiles[n].pts) for n in names], t, u, f, p)
