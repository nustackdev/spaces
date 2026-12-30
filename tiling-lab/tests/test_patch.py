import math

import numpy as np
import pytest
import shapely

from tiling_lab import patch as P
from tiling_lab import wang
from tiling_lab.lang import parse, placed, spell, with_rule, Wrong

JR = [tuple(map(str, t)) for t in [(2,4,2,1),(2,2,2,0),(1,1,3,1),(1,2,3,2),(3,1,3,3),(0,1,3,1),(0,0,0,1),(3,1,0,2),(0,2,1,2),(1,2,1,4),(3,3,1,2)]]


def cover(patch):
    """(sum of the tile areas, area of their union)"""
    polys = []
    for _, _, z in patch.corners():
        polys += list(shapely.polygons(np.stack([z.real, z.imag], -1)))
    return sum(p.area for p in polys), shapely.union_all(polys, grid_size=1e-7).area


CHAIR = """name Chair
inflate 2
tile L: (0,0), (2,0), (2,1), (1,1), (1,2), (0,2)
rule L:
  L at (0,0)
  L at (1,1)
  L at (4,0) turn 90
  L at (0,4) turn 270
"""


def test_chair():
    p = P.grow(parse(CHAIR), 5)
    assert len(p) == 4**5
    a, b = cover(p)
    assert a == pytest.approx(3 * 4**5) and b == pytest.approx(a)


@pytest.mark.parametrize("a,b", [(1, 1), (1, 3**0.5), (3**0.5, 1), (1, 0.4), (0.3, 1)])
def test_spectre_and_hats_do_not_overlap(a, b):
    p = P.grow(parse(f"spectre\nedges {a} {b}"), 3)
    s, u = cover(p)
    assert u == pytest.approx(s, rel=1e-6)


def test_spectre_counts():
    # The metatile substitution: 9 spectres at one step from Delta, then the linear recurrence x -> 8x - y.
    n = [len(P.spectre_cells("Delta", k)[0]) for k in range(5)]
    assert n[:3] == [1, 9, 71] and all(n[k + 1] == 8 * n[k] - n[k - 1] for k in range(1, 4))


@pytest.mark.parametrize("n", [5, 7, 8, 12])
def test_grid(n):
    off = " ".join(f"{0.137 * (k + 1) % 1:.3f}" for k in range(n))
    p = P.grow(parse(f"grid {n}\noffsets {off}"), 5)
    s, u = cover(p)
    assert u == pytest.approx(s, rel=1e-6) and not p.note


def test_wang_periods():
    assert all(wang.period(JR, p) is False for p in range(1, 6))
    one = [("a", "b", "a", "b")]
    assert wang.period(one, 1) is True
    swap = [("a", "c", "a", "b"), ("a", "b", "a", "c")]
    assert wang.period(swap, 1) is False and wang.period(swap, 2) is True


def test_wang_fill():
    got = wang.fill(JR, 20, 20).cells
    for y in range(20):
        for x in range(20):
            t = JR[got[y, x]]
            assert x == 19 or t[0] == JR[got[y, x + 1]][2]
            assert y == 19 or t[1] == JR[got[y + 1, x]][3]


def test_round_trip():
    d = parse(CHAIR)
    again = parse(with_rule(CHAIR, "L", d.rules["L"]))
    assert [spell(k) for k in again.rules["L"]] == [spell(k) for k in d.rules["L"]]
    k = placed("L at (phi, sqrt(3)/2) turn 36 flip")
    assert spell(k) == "L at (phi, sqrt(3)/2) turn 36 flip"


@pytest.mark.parametrize("bad", ["inflate 2", "inflate 2\ntile A: 0, 1", "tile A: 0,1,i", "inflate __import__('os')\n",
                                 "inflate 9**9**9", "wang\ntile 1: a b c", "inflate 2\ntile A: 0,1,i\nrule A:\n  B at 0"])
def test_errors_are_said(bad):
    with pytest.raises(Wrong):
        parse(bad)
