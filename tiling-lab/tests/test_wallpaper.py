import numpy as np
import pytest

from tiling_lab import wallpaper as W
from tiling_lab.lang import parse
from tiling_lab.patch import grow
from test_patch import cover

ORDER = dict(p1=1, p2=2, pm=2, pg=2, cm=4, pmm=4, pmg=4, pgg=4, cmm=8, p4=4, p4m=8, p4g=8, p3=3, p3m1=6, p31m=6, p6=6, p6m=12)


@pytest.mark.parametrize("g", W.GROUPS)
def test_group(g):
    _, ops, said = W.GROUPS[g]
    assert len(set(ops)) == ORDER[g]
    assert {W.compose(a, b) for a in ops for b in ops} == set(ops)  # closed
    A = W.basis(g)
    for w, _ in ops:  # and by isometries of its lattice
        L = A @ np.array(w, float) @ np.linalg.inv(A)
        assert np.allclose(L @ L.T, np.eye(2))
    assert W.signature(g) == said


@pytest.mark.parametrize("g", W.GROUPS)
def test_voronoi_tiles(g):
    p = grow(parse(W.as_text(g, (0.21, 0.13))), 2)
    a, b = cover(p)
    assert b == pytest.approx(a, rel=1e-5)
