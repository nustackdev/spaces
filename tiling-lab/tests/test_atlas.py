from dataclasses import replace
from fractions import Fraction

import pytest

from tiling_lab import atlas, measure as M
from tiling_lab.dissect import alike, dissections, edge_to_edge, fault
from tiling_lab.lang import parse
from tiling_lab.patch import grow
from test_patch import cover

SUBST = [e for e in atlas.ENTRIES if e.shelf == "substitution"]


@pytest.mark.parametrize("e", atlas.ENTRIES, ids=lambda e: e.key)
def test_every_entry_is_a_tiling(e):
    d = parse(e.text)
    if d.kind == "substitution":
        assert not M.scale_fault(d)
        for n in d.tiles:
            assert fault(d, n) == ([], [], []), n
    p = grow(d, e.depth)
    assert 100 < len(p) <= 9000 and not p.note
    a, b = cover(p)
    assert b == pytest.approx(a, rel=1e-5)


def al(key):
    return M.algebra(parse(atlas.BY_KEY[key].text))


def test_algebra():
    assert al("penrose-kd")["minpoly"] == "x² − x − 1" and al("penrose-kd")["pisot"] and al("penrose-kd")["unimodular"]
    assert al("ammann-beenker")["minpoly"] == "x² − 2x − 1"
    np_ = al("non-pisot")
    assert np_["minpoly"] == "x² − x − 3" and np_["pisot"] is False
    assert al("golden-bee")["degree"] == 4 and al("golden-bee")["pisot"] is False
    assert al("chair")["minpoly"] == "x − 2" and al("chair")["pisot"] and al("chair")["unimodular"] is False
    for k in ("penrose-kd", "ammann-beenker", "chair", "golden-bee"):
        a = al(k)
        assert a["growth"] == pytest.approx(a["inflation"] ** 2)


def test_stars_and_symmetry():
    kd = grow(parse(atlas.BY_KEY["penrose-kd"].text), 7)
    s = M.stars(kd)
    assert s["kinds"] == 7 and s["edge_to_edge"]  # Penrose's seven vertex stars
    assert M.symmetry(M.diffraction(kd, 512)[0])[0] == 10
    ab = grow(parse(atlas.BY_KEY["ammann-beenker"].text), 4)
    assert M.symmetry(M.diffraction(ab, 512)[0])[0] == 8
    snub = grow(parse(atlas.BY_KEY["snub"].text), 8)
    t = M.stars(snub)
    assert t["edge_to_edge"] and all(x["degree"] == 5 for x in t["stars"])
    assert M.symmetry(M.diffraction(snub, 512)[0])[0] == 4


def test_ammann_beenker_has_six_whole_stars():
    """Glue the half squares: the corner angles around a vertex then give the six known stars, mirror images one."""
    p = grow(parse(atlas.BY_KEY["ammann-beenker"].text), 5)
    seen = set()
    for s in M.stars(p, most=10**6)["stars"]:
        word = tuple(round(w) for w in whole(p, s))
        rots = [w[i:] + w[:i] for w in (word, word[::-1]) for i in range(len(word))]
        seen.add(min(rots))
    seen.discard(())
    assert len(seen) == 6


def whole(p, s):
    import numpy as np

    out = []
    for i in s["tiles"]:
        k = p.kinds[p.t[i]]
        z = p.p[i] + p.u[i] * (np.conj(k.pts) if p.f[i] else k.pts)
        c = int(np.argmin(np.abs(z - s["at"])))
        n = len(z)
        a, b = z[(c + 1) % n] - z[c], z[c - 1] - z[c]
        if p.f[i]:
            a, b = b, a
        seam_first, seam_last = c in k.seams, (c - 1) % n in k.seams
        if p.f[i]:
            seam_first, seam_last = seam_last, seam_first
        out.append((np.degrees(np.angle(b / a)) % 360, seam_first, seam_last))
    if any(x[1] and x[2] for x in out):
        return []
    # A half whose far side is a seam joins the next one.
    n = len(out)
    first = next((i for i in range(n) if not out[i][1]), 0)
    out = out[first:] + out[:first]
    words, i = [], 0
    while i < n:
        if out[i][2]:
            words.append(out[i][0] + out[(i + 1) % n][0])
            i += 2
        else:
            words.append(out[i][0])
            i += 1
    return words


def test_pinwheel_turns_and_its_twin_does_not():
    d = parse(atlas.PINWHEEL)
    ways = dissections(d, "T")
    assert ways.complete and len(ways.ways) == 2
    grown = []
    for w in ways.ways:
        d.rules["T"] = w
        grown.append([r["ways"] for r in M.profile(d, 4)])
    assert sorted(g[1:] for g in grown) == [[4, 4, 4], [8, 12, 16]]


def test_robinson_triangles_have_four_edge_to_edge_tilings():
    """256 labelled rules at the golden ratio; 16 stay edge to edge, four relabellings each of four tilings."""
    d = parse("inflate phi\ntile A: 0, phi, phi*e(36)\ntile O: 0, phi, e(36)\n")
    got = edge_to_edge(d, seconds=60)
    assert got.complete and got.total == 256 and len(got.found) == 16
    kinds = alike(d, got.found)
    assert [n for _, n in kinds] == [4, 4, 4, 4]
    assert sorted(M.stars(grow(replace(d, rules=r), 7))["kinds"] for r, _ in kinds) == [7, 11, 15, 15]


def test_reversed_row_breaks_local_complexity():
    flat = [r["stars"] for r in M.profile(parse(atlas.PLAIN), 4)]
    bent = [r["stars"] for r in M.profile(parse(atlas.SHEARED), 4)]
    assert flat == [4, 10, 10, 10] and bent == [8, 24, 40, 57]


def test_penrose_rhombs_two_ways():
    """The substitution and the dual of a pentagrid with integer sum agree: seven stars. Another sum has more."""
    from tiling_lab.families import grid_text

    seen = lambda text, n: M.stars(grow(parse(text), n))["kinds"]
    assert seen(atlas.PENROSE_RHOMBS, 7) == seen(grid_text(5, 0, 0), 9) == seen(grid_text(5, 1, 0.3), 9) == 7
    assert seen(grid_text(5, 0.5, 0), 9) > 7


def test_directions_are_of_shapes():
    ways = lambda text, n: M.orientations(grow(parse(text), n))
    assert ways(atlas.TABLE, 4) == 2 and ways(atlas.CHAIR, 4) == 4 and ways(atlas.HALF_HEX, 4) == 6
    assert ways(atlas.FIBONACCI, 5) == 1 and ways(atlas.PENROSE_RHOMBS, 6) == 10


def test_kari_culik_arithmetic():
    """Upwards a row is divided by 3 in the first six tiles and doubled in the rest, with the carry on the sides."""
    n = lambda c: Fraction(0 if c == "z" else c)
    for r, t, l, b in atlas.KARI_CULIK_TILES[:6]:
        assert n(b) / 3 + n(l) == n(t) + n(r)
    for r, t, l, b in atlas.KARI_CULIK_TILES[6:]:
        assert 2 * n(b) + n(l) == n(t) + n(r)


def test_what_the_searches_find_survives_being_written_down():
    """Text is what the bench keeps, so a rule must mean the same after a round trip through it."""
    from tiling_lab.lang import with_rule

    d = parse("inflate phi\ntile A: 0, phi, phi*e(36)\ntile O: 0, phi, e(36)\n")
    for rules in edge_to_edge(d, seconds=60).found:
        text = d.text
        for t, kids in rules.items():
            text = with_rule(text, t, kids)
        e = parse(text)
        for t in d.tiles:
            assert fault(e, t) == ([], [], [])
            for a, b in zip(rules[t], e.rules[t]):
                assert abs(a.at - b.at) < 1e-8 and abs((a.turn - b.turn + 180) % 360 - 180) < 1e-6 and a.flip == b.flip


@pytest.mark.parametrize("e", SUBST, ids=lambda e: e.key)
def test_every_dissection_survives_being_written_down(e):
    from tiling_lab.lang import with_rule

    d = parse(e.text)
    for t in d.tiles:
        for way in dissections(d, t, max_ways=12, seconds=3).ways:
            back = parse(with_rule(d.text, t, way))
            assert fault(back, t) == ([], [], [])


@pytest.mark.parametrize("key,n", [("penrose-kd", 7), ("penrose-rhombs", 7), ("ammann-beenker", 4), ("equithirds", 7), ("pinwheel", 5), ("chair", 5), ("sphinx", 5)])
def test_neighbour_closure_is_what_patches_show(key, n):
    """Count the pairs in a grown patch by another road, whole polygons and their common boundary, and compare."""
    import numpy as np
    import shapely

    d = parse(atlas.BY_KEY[key].text)
    p = grow(d, n)
    polys, who = [], []
    for _, at, z in p.corners():
        polys += list(shapely.polygons(np.stack([z.real, z.imag], -1)))
        who += list(at)
    who = np.array(who)
    i, j = shapely.STRtree(polys).query(polys, predicate="dwithin", distance=1e-6)
    i, j = i[i != j], j[i != j]
    arr = np.array(polys)
    grown = shapely.buffer(arr, 1e-4, join_style="mitre")
    long = shapely.area(shapely.intersection(grown[i], grown[j])) > 1e-5  # a common stretch, not a common point
    a, b = who[i[long]], who[j[long]]
    u, q = p.u[b] / p.u[a], (p.p[b] - p.p[a]) / p.u[a]
    k = np.column_stack([p.t[a], p.f[a], p.t[b], p.f[b], np.round(np.angle(u * np.exp(0.01j)) * 1e4), np.floor(q.real * 1e4 + 0.382), np.floor(q.imag * 1e4 + 0.382)])
    back = np.column_stack([p.t[b], p.f[b], p.t[a], p.f[a], np.round(np.angle(np.conj(u) * np.exp(0.01j)) * 1e4), np.floor((-q / u).real * 1e4 + 0.382), np.floor((-q / u).imag * 1e4 + 0.382)])
    pairs = {min(tuple(x), tuple(y)) for x, y in zip(k.tolist(), back.tolist())}
    got = M.neighbours(d)
    assert got["closed"] and len(pairs) == got["pairs"]


def test_reversed_row_never_closes():
    assert M.neighbours(parse(atlas.PLAIN))["closed"]
    assert not M.neighbours(parse(atlas.SHEARED))["closed"]
