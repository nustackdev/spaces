import pytest

from tiling_lab.dissect import dissections, fault, reseats
from tiling_lab.lang import parse, with_rule

SPHINX = "name Sphinx\ninflate {}\ntile S: 0, 3, 2+e(60), 1+e(60), 2*e(60)\n"


@pytest.mark.parametrize("n,count", [(2, 1), (3, 4), (4, 16)])
def test_sphinx_orders_match_oeis_a279887(n, count):
    d = parse(SPHINX.format(n))
    got = dissections(d, "S", seconds=60)
    assert got.complete and len(got.ways) == count
    for way in got.ways:
        e = parse(with_rule(d.text, "S", way))
        assert fault(e, "S") == ([], [], [])


def test_domino_squares():
    # An 8 x 4 board of dominoes: a 2 x 1 domino inflated by 4 has 2245 tilings, by 2 it has 5.
    d = parse("inflate 2\ntile D: 0, 2, 2+i, i\n")
    assert len(dissections(d, "D").ways) == 5


def test_reseats():
    d = parse("inflate 2\ntile Q: 0, 1, 1+i, i\nrule Q:\n  Q at 0\n")
    assert len(reseats(d, d.rules["Q"][0])) == 8


def test_fault_finds_the_gap():
    d = parse("inflate 2\ntile Q: 0, 1, 1+i, i\nrule Q:\n  Q at 0\n  Q at 1\n  Q at 1\n  Q at 2\n")
    gap, twice, outside = fault(d, "Q")
    assert sum(g.area for g in gap) == pytest.approx(2)
    assert sum(g.area for g in twice) == pytest.approx(1) and sum(g.area for g in outside) == pytest.approx(1)
