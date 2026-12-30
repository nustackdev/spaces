"""The engine as host functions: text in, pictures and numbers out. Everything is cached by what it depends on."""

from __future__ import annotations

import asyncio
import json
import threading
from collections import OrderedDict

import nu

# All of these here and now: two threads importing one of them for the first time can break each other.
import pysat.solvers  # noqa: F401
import scipy.ndimage  # noqa: F401
import scipy.spatial  # noqa: F401
import shapely.geometry  # noqa: F401
import sympy  # noqa: F401

from . import atlas, draw, measure, worker
from . import wallpaper as W
from .lang import Definition, Placed, Wrong, parse, placed, spell, with_name, with_rule
from .patch import Patch, grow, sizes

_kept: OrderedDict = OrderedDict()
_locks: dict = {}
_guard = threading.Lock()


def once(fn):
    """Remember the last answers, and let two cells that ask the same thing at once share one computation."""

    def ask(*key):
        k = (fn.__name__, *key)
        with _guard:
            if k in _kept:
                _kept.move_to_end(k)
                return _kept[k]
            lock = _locks.setdefault(k, threading.Lock())
        with lock:
            if k not in _kept:
                got = fn(*key)
                with _guard:
                    _kept[k] = got
                    while len(_kept) > 160:
                        _kept.popitem(last=False)
                    _locks.pop(k, None)
            return _kept[k] if k in _kept else fn(*key)

    ask.__name__ = fn.__name__
    return ask


@once
def patch(text: str, steps: int, limit: int = 9000) -> Patch:
    return grow(parse(text), int(steps), limit)


def off(fn):
    """A host function that runs in a thread, and answers ``{"error": ...}`` when the text is wrong."""

    async def call(*args):
        try:
            return await asyncio.to_thread(fn, *args)
        except Wrong as e:
            return {"error": str(e)}
        except Exception as e:  # a hole in the engine should show itself on the page, not end the cell
            return {"error": f"{type(e).__name__}: {e}"}

    call.__name__ = fn.__name__
    return nu.host(call, name=f"Lab{fn.__name__.title().replace('_', '')}")


NO = {"error": ""}


# --- Pictures ---


@off
def view(text, steps, by):
    p = patch(text, steps)
    return NO | {"html": draw.viewer(p, by or _colour(p)), "tiles": len(p), "steps": p.depth, "note": p.note}


@off
def hero(text, steps):
    p = patch(text, steps)
    if p.depth < 1 or len(p) < 40:
        p = patch(atlas.PENROSE_KD, 7)
    d = parse(text)
    return NO | {"html": draw.viewer(p, _colour(p), intro=True, bare=True, zoom=1.0, aspect=2.8), "name": d.name, "tiles": len(p), "steps": p.depth}


def _colour(p: Patch) -> str:
    """One kind of tile says nothing in one colour: show how the tiles lie instead."""
    return "direction" if len(p.kinds) == 1 and not p.kinds[0].parts else "kind"


@once
def _thumb(text, steps, px, aspect, zoom):
    p = patch(text, steps, 3000)
    return draw.uri(draw.svg(p, _colour(p), px, aspect, zoom))


@off
def thumb(text, steps, aspect, zoom):
    return NO | {"src": _thumb(text, int(steps), 360, float(aspect), float(zoom))}


@off
def rule_thumb(text, tile):
    d = parse(text)
    return NO | {"src": draw.uri(draw.rule(d, tile, 0, 240, 1.35, numbers=False))}


@off
def rule_view(text, tile, piece):
    d = parse(text)
    if d.kind != "substitution":
        return NO | {"tiles": [], "src": "", "said": "Rules are for substitutions. This one is made another way.", "bad": False, "pieces": 0, "tile": ""}
    names = list(d.tiles)
    tile = tile if tile in names else names[0]
    kids = d.rules.get(tile, [])
    piece = max(0, min(int(piece), len(kids)))
    said, bad = _verdict(d, tile)
    where = f"{piece}: {spell(kids[piece - 1])}" if piece else "Pick a piece to turn or drop it."
    seats = len(_seats(d, kids[piece - 1])) if piece else 0
    return NO | {
        "tiles": names, "tile": tile, "piece": piece, "pieces": len(kids), "src": draw.uri(draw.rule(d, tile, piece, 480, 1.3)),
        "said": said, "bad": bad, "where": where, "seats": seats,
    }


def _seats(d, k):
    from .dissect import reseats

    return reseats(d, k)


def _verdict(d: Definition, tile: str) -> tuple[str, bool]:
    from .dissect import fault

    if not d.rules.get(tile):
        return f"{tile} has no rule yet. The search below can find every one there is.", True
    gap, twice, outside = (sum(g.area for g in s) for s in fault(d, tile))
    if not (gap or twice or outside):
        return f"The {len(d.rules[tile])} pieces fill the inflated {tile} exactly.", False
    a = d.tiles[tile].area
    said = [f"{x / a:.3g} tiles of {w}" for x, w in ((gap, "gap"), (twice, "overlap"), (outside, "overhang")) if x]
    return "Not a dissection: " + ", ".join(said) + ".", True


@off
def star_view(text, steps):
    p = patch(text, steps, 5000)
    s = measure.stars(p)
    k = s.get("kinds", 0)
    said = f"{k} kind{'s' * (k != 1)} of corner among {s['inside']:,} that are surrounded, up to rotation."
    if s["edge_to_edge"] is False:
        said += " Some corners lie inside another tile's edge."
    elif s["edge_to_edge"]:
        said += " The tiles meet edge to edge."
    return NO | {"src": draw.uri(draw.star_sheet(p, s["stars"][:18])), "said": said}


@once
def _spectrum(text, steps):
    p = patch(text, steps)
    a, reach = measure.diffraction(p, 512)
    order, score = measure.symmetry(a) if a is not None else (0, 0)
    return draw.spectrum(a, 520), order, score, reach, len(p)


@off
def spectrum(text, steps):
    src, order, score, reach, n = _spectrum(text, int(steps))
    if not order:
        said = "Too few corners yet."
    elif order == 2:
        said = "No rotation beyond the half turn that every diffraction pattern has."
    else:
        said = f"{order}-fold, matching itself to {100 * score:.0f}% when turned."
    return NO | {"src": src, "said": said, "name": parse(text).name, "order": order, "from": f"From the corners of {n:,} tiles."}


# --- The exploring planes ---


@off
def pattern(group, u, v, stretch, lean, show, strokes):
    on = set((show or "").split())
    at = (float(u), float(v))
    src = draw.wallpaper(group, at, float(stretch), float(lean), _strokes(strokes), 760, 1.45, 2.9, "symmetry" in on, "tiles" in on, "motif" in on)
    kind, ops, _ = W.GROUPS[group]
    els = W.elements(group)
    turns = {}
    for e in els:
        if e.order:
            turns[e.order] = turns.get(e.order, 0) + 1
    # Lines that differ by a lattice step count once.
    lines = {(e.kind, e.along, (-e.along[1] * e.at[0] + e.along[0] * e.at[1]) % 1) for e in els if e.along}
    m, g = sum(k == "mirror" for k, *_ in lines), sum(k == "glide" for k, *_ in lines)
    rows = [["Orbifold", W.signature(group), "counted from the elements below"], ["Lattice", kind, ""], ["Copies in a cell", str(len(ops)), "8 or 4 of them by centring" if kind == "rhombic" else ""],
            ["Rotation centres in a cell", ", ".join(f"{n} of order {o}" for o, n in sorted(turns.items(), reverse=True)) or "none", ""],
            ["Mirrors and glides", f"{m} and {g}" if m or g else "none", "up to lattice steps"]]
    rows[2][2] = "the centred cell is drawn" if kind == "rhombic" else ""
    got = W.dirichlet(group, at, float(stretch), float(lean))
    if got is not None:
        rows.append(["Tile", f"{len(got[0])} sides", "the Voronoi cell of the point"])
    return NO | {"src": draw.uri(src), "rows": rows, "free": kind in ("oblique", "rectangular", "rhombic"), "leans": kind == "oblique", "note": W.NOTES[group], "ok": got is not None}


def _strokes(strokes):
    """What was drawn on the board, as the pattern's motif."""
    out = []
    for s in strokes or []:
        pts = s.get("points") or []
        if s.get("type") in ("rect", "ellipse"):
            import math

            x, y, w, h = (s[k] for k in "xywh")
            if s["type"] == "rect":
                pts = [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]]
            else:
                pts = [[x + w / 2 + w / 2 * math.cos(t / 12 * math.pi), y + h / 2 + h / 2 * math.sin(t / 12 * math.pi)] for t in range(25)]
        if len(pts) > 1:
            step = max(1, len(pts) // 60)
            out.append({"points": [p[:2] for p in pts[::step]] + [pts[-1][:2]], "fill": s.get("fill", "none") not in ("none", None, "")})
    return out or None


@off
def swatch(group, strokes):
    return NO | {"src": draw.uri(draw.wallpaper(group, px=220, aspect=1.3, cells=2.1, show=False, strokes=_strokes(strokes)))}


@nu.host
def voronoi(group, u, v, stretch, lean) -> str:
    try:
        return W.as_text(group, (float(u), float(v)), float(stretch), float(lean))
    except ValueError:
        return ""


@off
def morph(ratio):
    """The spectre tiling with its two edge lengths at the angle ``ratio`` (0 to 90), its tiles kept at one area."""
    import math

    import numpy as np

    t = math.radians(float(ratio))
    a, b = math.cos(t), math.sin(t)
    from .patch import SPECTRE, stretch

    size = math.sqrt((abs(draw.area(stretch(SPECTRE, a, b))) + abs(draw.area(stretch(SPECTRE, b, a)))) / 2)
    a, b = a / size, b / size
    p = _spectres(round(a, 9), round(b, 9))
    # One tile stays in the middle while the rest moves around it.
    c = p.p[_middle_tile()]
    w = 25.0
    box = (c.real - w / 2, c.imag - w / 3.4, w, w / 1.7)
    names = [(0, "comets with a few chevrons"), (45, "the spectre"), (math.degrees(math.atan(1 / 3**0.5)), "turtles with a few hats"), (60, "hats with a few turtles"), (90, "chevrons with a few comets")]
    at, name = min(names, key=lambda n: abs(n[0] - float(ratio)))
    said = f"Edges in the ratio 1 : {b / a:.3f}. " if a > 1e-6 else "Edges in the ratio 0 : 1. "
    said += (f"This is {name}." if abs(at - float(ratio)) < 0.6 else "Two tiles, Tile(a, b) and Tile(b, a), no longer congruent.")
    share = np.mean(p.t == 1)
    return NO | {"src": draw.uri(draw.svg(p, "kind", 900, 1.7, box=box)), "said": said + f" {100 * share:.1f}% of the {len(p)} tiles are turned by an odd multiple of 30°, in gold."}


@once
def _spectres(a, b):
    return patch(f"spectre\nedges {a} {b}\n", 4)


@once
def _middle_tile():
    import numpy as np

    p = patch("spectre\n", 4)
    c, _ = draw.middle(p)
    return int(np.argmin(np.abs(p.p - c)))


@off
def tileset(text):
    """The tiles of a Wang set in a row or two, their colours written on them."""
    import numpy as np

    d = parse(text)
    colors = sorted({x for _, c in d.wang for x in c})
    cols = 7
    w, out = 560 / cols, []
    for i, (name, (r, t, l, b)) in enumerate(d.wang):
        x, y, s = (i % cols) * w + 8, (i // cols) * (w + 22) + 6, w - 16
        c = (x + s / 2, y + s / 2)
        for (p, q), k, (dx, dy) in ((((x + s, y), (x + s, y + s)), r, (.3, 0)), (((x, y), (x + s, y)), t, (0, -.3)), (((x, y), (x, y + s)), l, (-.3, 0)), (((x, y + s), (x + s, y + s)), b, (0, .3))):
            out.append(f'<path d="M{p[0]} {p[1]}L{q[0]} {q[1]}L{c[0]} {c[1]}Z" fill="{draw.glaze(colors.index(k))}" stroke="{draw.GROUT}" stroke-width="1.4" stroke-linejoin="round"/>')
            out.append(draw._label(np.array([complex(c[0] + dx * s, c[1] + dy * s)]), k, 0, 11))
        out.append(f'<text x="{c[0]}" y="{y + s + 14}" font-size="11" fill="#8b93a1" text-anchor="middle" font-family="Inter,system-ui,sans-serif">{name}</text>')
    h = ((len(d.wang) - 1) // cols + 1) * (w + 22) + 6
    return NO | {"src": draw.uri(f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="280" viewBox="0 {(h - 280) / 2:.0f} 560 280">{"".join(out)}</svg>')}


@nu.host
def edges(ratio) -> str:
    import math

    from .lang import number

    t = math.radians(float(ratio))
    a, b = math.cos(t), math.sin(t)
    k = min(x for x in (a, b) if x > 1e-9)
    a, b = a / k, b / k
    name = "Spectre" if abs(a - b) < 1e-9 else "Hats and turtles" if abs(max(a, b) - 3**0.5) < 1e-3 else "Between spectre and hat"
    a, b = (3**0.5 if abs(x - 3**0.5) < 1e-3 else 0.0 if x < 1e-9 else round(x, 6) for x in (a, b))
    return f"name {name}\n# The spectre tiling with its two edge lengths pulled apart.\nspectre\nedges {number(a).replace(' ', '')} {number(b).replace(' ', '')}\nstart Delta\n"


def grid_text(order, total, phason) -> str:
    """Offsets with a given sum, moved along a direction that no shift of the plane makes: a phason."""
    import math

    n = int(order)
    step = 2 * math.pi / n if n % 2 else math.pi / n
    # A generic start, taken off its sum and off its shift, so that no three lines meet.
    raw = [math.sin(12.9898 * (j + 1)) * 0.41 for j in range(n)]
    mean = sum(raw) / n
    x = sum(r * math.cos(step * j) for j, r in enumerate(raw)) * 2 / n
    y = sum(r * math.sin(step * j) for j, r in enumerate(raw)) * 2 / n
    k = 2 if n % 2 else 3
    off = [r - mean - x * math.cos(step * j) - y * math.sin(step * j) + float(total) / n + float(phason) * math.cos(k * step * j + 0.7) for j, r in enumerate(raw)]
    off = [round(o, 9) for o in off]
    off[-1] = round(float(total) - sum(off[:-1]), 9)
    return f"name {n}-fold grid, sum {float(total):g}\ngrid {n}\noffsets {' '.join(f'{o:g}' if o == round(o, 4) else f'{o:.9f}' for o in off)}\n"


@off
def multigrid(order, total, phason):
    text = grid_text(order, total, phason)
    p = patch(text, 9, 2600)
    a, _ = measure.diffraction(p, 420)
    fold, score = measure.symmetry(a) if a is not None else (0, 0)
    s = measure.stars(p)
    n = int(order)
    said = f"{len(p):,} rhombs of {len(p.kinds)} kinds, {s['kinds']} kinds of corner. Diffraction {fold}-fold."
    if n == 5:
        whole = abs(float(total) - round(float(total))) < 1e-9
        said += " The sum is an integer: this is a Penrose rhomb tiling." if whole else " The sum is not an integer: same rhombs and same symmetry on average, but not Penrose."
    c = p.p.mean()
    w = 19 if n < 8 else 17
    return NO | {"text": text, "src": draw.uri(draw.svg(p, "kind", 720, 1.25, box=(c.real - w / 2, c.imag - w / 2.5, w, w / 1.25))), "spec": draw.spectrum(a, 460), "said": said, "note": p.note}


# --- Numbers ---


def _num(x, n=6):
    return f"{x:.{n}f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


@off
def measures(text, steps):
    d = parse(text)
    p = patch(text, steps)
    out = NO | {"tiles": f"{len(p):,}", "rows": [], "matrix": "", "name": d.name}
    rows = []
    if d.kind == "substitution":
        if missing := [n for n in d.tiles if not d.rules.get(n)]:
            return out | {"tiles": f"{len(p):,}", "rows": [["Still without a rule", ", ".join(missing), ""]]}
        a = measure.algebra(d)
        lam = a["inflation"]
        rows.append(["Inflation", _num(lam), f"root of {a['minpoly']}" if a["minpoly"] else "turned: a complex factor"])
        if a["degree"]:
            word = "Pisot" if a["pisot"] else "Salem" if a["salem"] else "not Pisot"
            why = "the other roots are inside the unit circle" if a["pisot"] else f"the largest other root has size {_num(a['second'], 4)}"
            if a["degree"] == 1:
                why = "an integer"
            rows.append(["Kind of number", word + (", a unit" if a["unimodular"] else ""), why])
        rows.append(["Characteristic polynomial", a["charpoly"], "of the substitution matrix"])
        rows.append(["Primitive", "yes" if a["primitive"] else "no", "every tile ends up holding every tile" if a["primitive"] else "some tiles never appear inside others"])
        if a["primitive"]:
            import numpy as np

            seen = np.bincount(p.t, minlength=len(p.kinds)) / max(len(p), 1)
            for n, f, s in zip(a["names"], a["frequency"], seen):
                if len(a["names"]) > 1:
                    rows.append([f"Share of {n}", _num(100 * f, 3) + "%", f"{_num(float(100 * s), 3)}% in this patch"])
        near = _pairs(text)
        if near:
            rows.append(["Neighbour pairs", f"{near['pairs']:,}" if near["closed"] else f"over {near['pairs'] - 1:,}", "closed under the rule: finite local complexity up to rotation" if near["closed"] else "not closed when the count was stopped"])
        w = max(len(str(x)) for r in a["matrix"] for x in r)
        out["matrix"] = "\n".join("  ".join(str(x).rjust(w) for x in r) for r in a["matrix"])
        bad = measure.scale_fault(d)
        if bad:
            rows.insert(0, ["Areas do not match", ", ".join(bad), "the pieces do not add up to the inflated tile"])
    elif d.kind == "wang":
        rows += [["Tiles", str(len(d.wang)), ""], ["Colours", str(len({c for _, t in d.wang for c in t})), "sides never match tops, only each other"], ["Square filled", f"{p.depth} by {p.depth}", p.note]]
    elif d.kind == "grid":
        import math

        s = sum(d.offsets)
        rows += [["Directions", str(d.order), ""], ["Sum of offsets", _num(s, 4), "an integer: a Penrose tiling" if d.order == 5 and abs(s - round(s)) < 1e-9 else ""], ["Kinds of rhomb", str(len(p.kinds)), ", ".join(k.name[1:] + "°" for k in p.kinds)]]
    elif d.kind == "spectre":
        a, b = d.edges
        rows += [["Edges", f"{_num(a, 4)} and {_num(b, 4)}", ""], ["Odd ones", str(int((p.t == 1).sum())), "turned by an odd multiple of 30°"]]
    else:
        rows += [["Tiles in a lattice cell", str(len(d.cell)), ""]]
    rows.append(["Directions", f"{measure.orientations(p):,}", "ways the tiles are turned in this patch"])
    return out | {"rows": rows}


@off
def growth(text, steps):
    """Stars and directions step by step: the test for finite local complexity by looking."""
    d = parse(text)
    if d.kind != "substitution" or any(not d.rules.get(n) for n in d.tiles):
        return NO | {"stars": [], "ways": [], "said": "Counted step by step for substitutions only."}
    rows = _profile(text)
    pairs = _pairs(text)
    if pairs:
        turning = len(rows) > 1 and rows[-1]["ways"] != rows[-2]["ways"]
        if pairs["closed"]:
            said = f"Finite local complexity{' up to rotation' if turning else ''}: under the rule the neighbour pairs close up at {pairs['pairs']:,}, after {pairs['rounds']} rounds."
            said += " New directions keep coming, so it is not finite up to translation." if turning else ""
        else:
            said = f"The neighbour pairs had not closed up at {pairs['pairs']:,}. That suggests infinite local complexity, and does not prove it."
        return NO | {"stars": [[r["step"], r["stars"]] for r in rows], "ways": [[r["step"], r["ways"]] for r in rows], "said": said}
    if len(rows) < 3:
        return NO | {"stars": [[r["step"], r["stars"]] for r in rows], "ways": [[r["step"], r["ways"]] for r in rows], "said": "Too few steps fit to say."}
    a, b = rows[-2], rows[-1]
    if a["stars"] == b["stars"] and a["ways"] == b["ways"]:
        said = f"Both counts stood still at the last step, at {b['stars']} and {b['ways']}. That points to finite local complexity."
    elif a["stars"] == b["stars"]:
        said = f"Corners settle at {b['stars']} kinds, but new directions keep coming: finite up to rotation, not up to translation."
    else:
        said = f"New corners still appear, {b['stars'] - a['stars']} at step {b['step']}. Either it needs more steps or local complexity is infinite."
    return NO | {"stars": [[r["step"], r["stars"]] for r in rows], "ways": [[r["step"], r["ways"]] for r in rows], "said": said}


@once
def _profile(text):
    return measure.profile(parse(text), 14, 3200)


@once
def _pairs(text):
    """The neighbour closure, or nothing for a rule that is no dissection: there the argument fails."""
    from .dissect import fault

    d = parse(text)
    return {} if any(any(fault(d, n)) for n in d.tiles) else measure.neighbours(d)


@off
def facts(text, steps):
    p = patch(text, steps)
    return NO | {"name": parse(text).name, "facts": json.dumps(measure.facts(parse(text), p))}


# --- Changing the text ---


@nu.host
def check(text) -> dict:
    """Is the text a definition? Its name, or what is wrong. Quick: nothing is grown."""
    try:
        d = parse(str(text))
        return {"error": "", "name": d.name, "kind": d.kind, "tiles": list(d.tiles)}
    except Wrong as e:
        return {"error": str(e), "name": "", "kind": "", "tiles": []}


@nu.host
def renamed(text, name) -> str:
    return with_name(str(text), str(name))


@nu.host
def reseated(text, tile, piece) -> str:
    """The piece in its next seat: same footprint, turned or mirrored, or a congruent tile."""
    d = parse(text)
    kids = list(d.rules[tile])
    i = int(piece) - 1
    ring = sorted(_seats(d, kids[i]), key=lambda k: (k.tile, k.flip, round(k.turn, 6)))
    now = next(j for j, k in enumerate(ring) if spell(k) == spell(kids[i]))
    kids[i] = ring[(now + 1) % len(ring)]
    return with_rule(text, tile, kids)


@nu.host
def dropped(text, tile, piece) -> str:
    kids = list(parse(text).rules[tile])
    kids.pop(int(piece) - 1)
    return with_rule(text, tile, kids)


@nu.host
def ruled(text, rules) -> str:
    """The text with these rules in it: {tile: [placed tiles as text]}."""
    for tile, kids in dict(rules).items():
        text = with_rule(text, tile, [placed(k) for k in kids])
    return text


@nu.host
def fits(text, searched) -> bool:
    """Were these results found for the tiles and the factor that are on the bench now?"""
    try:
        a, b = parse(text), parse(searched)
    except Wrong:
        return False
    same = lambda x, y: len(x.pts) == len(y.pts) and abs(x.pts - y.pts).max() < 1e-9
    return a.kind == b.kind and list(a.tiles) == list(b.tiles) and abs(complex(a.inflate) - complex(b.inflate)) < 1e-9 and all(same(a.tiles[n], b.tiles[n]) for n in a.tiles)


@nu.host
def pushed(past, text) -> list:
    return [*(past or []), text][-40:]


@nu.host
def upto(text, wanted) -> int:
    """A step count that this tiling can be drawn at."""
    try:
        d = parse(text)
    except Wrong:
        return int(wanted)
    if d.kind == "substitution":
        c = sizes(d, 20)
        fit = max((i for i, n in enumerate(c) if n <= 9000), default=1)
        return max(1, min(int(wanted), fit)) if fit else 1
    return max(1, min(int(wanted), 3 if d.kind == "spectre" else 10))


# --- Searches ---


async def _find(text, tile, flips):
    try:
        d = parse(text)
    except Wrong as e:
        return {"error": str(e)}
    if d.kind != "substitution":
        return {"error": "Dissections are for substitutions: say inflate and give the tiles."}
    tile = tile if tile in d.tiles else next(iter(d.tiles))
    r = await worker.run("find", text=text, tile=tile, flips=bool(flips), seconds=25)
    if r.get("error"):
        return r
    n = r["count"]
    said = f"{'There is' if n == 1 else 'There are'} exactly {n} way{'s' * (n != 1)}" if r["complete"] else f"At least {n} way{'s' * (n != 1)}, stopped early,"
    if not n:
        said = f"There is no way" if r["complete"] else "None found before the time ran out"
    said += f" to cut the inflated {tile} into these tiles. {r['tried']:,} placements tried in {r['seconds']:.1f} s."
    ways = [{"key": str(i), "title": f"Way {i + 1}", "note": f"{len(w['kids'])} pieces, {sum(k.endswith('flip') for k in w['kids'])} mirrored", "src": w["svg"], "rules": {tile: w["kids"]}} for i, w in enumerate(r["ways"])]
    return {"error": "", "said": said, "ways": ways}


async def _meet(text):
    try:
        d = parse(text)
    except Wrong as e:
        return {"error": str(e)}
    if d.kind != "substitution":
        return {"error": "This search is for substitutions."}
    r = await worker.run("meet", text=text, seconds=45)
    if r.get("error"):
        return r
    n, k = r["count"], len(r["ways"])
    said = f"{r['tried']:,} of {r['total']:,} full sets of rules tried. {n} stay{'s' * (n == 1)} edge to edge for seven steps, in {k} group{'s' * (k != 1)} with the same corners."
    if not r["complete"]:
        said += " Stopped early, so there may be more."
    ways = [{"key": str(i), "title": f"{w['stars']} kinds of corner", "note": f"{w['same']} labelling{'s' * (w['same'] != 1)}", "src": w["svg"], "rules": w["rules"]} for i, w in enumerate(r["ways"])]
    return {"error": "", "said": said, "ways": ways}


find = nu.host(_find, name="LabFind")
meet = nu.host(_meet, name="LabMeet")


async def _period(text):
    try:
        d = parse(text)
    except Wrong as e:
        return {"error": str(e)}
    r = await worker.run("period", tiles=[list(t) for _, t in d.wang], upto=6)
    if r.get("error"):
        return r
    say = {True: "yes", False: "no", None: "too many columns to decide"}
    rows = [[p, say[a]] for p, a in r["rows"]]
    last = r["rows"][-1]
    if last[1] is True:
        said = f"There is a tiling with vertical period {last[0]}, so this set is not aperiodic."
    elif r["stuck"]:
        said = f"No square of side {r['side'] + 1} can be filled, so these tiles do not tile the plane."
    else:
        no = [p for p, a in r["rows"] if a is False]
        said = f"No tiling of the plane by this set has a vertical period of {no[-1]} or less. This is decided exactly, not sampled." if no else "Not decided."
    return {"error": "", "rows": rows, "said": said}


period = nu.host(_period, name="LabPeriod")


# --- Questions that watch the experiments ---

import ast  # noqa: E402

FIELDS = {
    "kind": "substitution, periodic, grid, wang or spectre", "inflation": "the factor", "growth": "tiles per step, the leading eigenvalue",
    "degree": "of the inflation as an algebraic number", "second": "size of its largest other root", "pisot": "", "unimodular": "", "primitive": "",
    "valid": "every rule is an exact dissection", "prototiles": "", "vertex_stars": "kinds of surrounded corner", "edge_to_edge": "", "orientations": "directions seen",
    "mirrored": "both hands appear", "finite": "neighbour pairs close up, so local complexity is finite up to rotation; no means they had not by 2,000", "neighbours": "how many pairs",
    "stars_settled": "corner kinds stood still at the last step", "ways_settled": "directions stood still", "rotation": "order of the diffraction", "drawn": "tiles measured",
}


def judge(test: str, facts: dict):
    """The test on one experiment: True, False, or None when a fact it needs is not there."""
    tree = ast.parse(test, mode="eval")

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float, str, bool):
            return n.value
        if isinstance(n, ast.Name):
            if n.id not in FIELDS:
                raise Wrong(f"{n.id!r} is not measured; there is " + ", ".join(FIELDS))
            v = facts.get(n.id)
            if v is None:
                raise LookupError(n.id)
            return v
        if isinstance(n, ast.BoolOp):
            vals = [ev(v) for v in n.values]
            return all(vals) if isinstance(n.op, ast.And) else any(vals)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.Not, ast.USub)):
            return (not ev(n.operand)) if isinstance(n.op, ast.Not) else -ev(n.operand)
        if isinstance(n, ast.Compare):
            left = ev(n.left)
            for op, r in zip(n.ops, n.comparators):
                right = ev(r)
                f = {ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b, ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b}.get(type(op))
                if f is None or not f(left, right):
                    if f is None:
                        raise Wrong("compare with == != < <= > >=")
                    return False
                left = right
            return True
        raise Wrong("use the measured names with and, or, not and comparisons")

    try:
        return bool(ev(tree))
    except LookupError:
        return None
    except TypeError:
        raise Wrong("that compares a number with a word") from None


def _halves(test: str):
    """``if A then B`` as (A, B), else (None, test)."""
    t = test.strip()
    if t.startswith("if ") and " then " in t:
        a, b = t[3:].split(" then ", 1)
        return a.strip(), b.strip()
    return None, t


def tally(test: str, experiments: dict) -> dict:
    """Which experiments bear a test out and which break it."""
    out = {"error": "", "for": [], "against": [], "silent": 0}
    if not test.strip():
        return out
    given, then = _halves(test)
    for e in experiments.values():
        f = json.loads(e.get("facts") or "{}")
        try:
            if given is not None and judge(given, f) is not True:
                out["silent"] += 1
                continue
            v = judge(then, f)
        except (Wrong, SyntaxError) as x:
            return out | {"error": str(x) if isinstance(x, Wrong) else "that test does not read as an expression"}
        if v is None:
            out["silent"] += 1
        else:
            out["for" if v else "against"].append(e.get("name", "?"))
    return out


@nu.host
def weigh(test, experiments) -> dict:
    t = tally(str(test or ""), dict(experiments or {}))
    if t["error"]:
        return {"said": t["error"], "tone": "warn", "label": "test does not read", "detail": ""}
    a, b = t["for"], t["against"]
    if not str(test or "").strip():
        return {"said": "", "tone": "neutral", "label": "no test", "detail": ""}
    label = f"broken by {len(b)}" if b else f"holds in {len(a)}" if a else "nothing bears on it"
    names = lambda v: ", ".join(dict.fromkeys(v))
    detail = " ".join(x for x in (f"Against: {names(b)}." if b else "", f"For: {names(a)}." if a else "") if x)
    return {"said": "", "tone": "danger" if b else "ok" if a else "neutral", "label": label, "detail": detail}


@nu.host
def summary(facts_json) -> str:
    f = json.loads(facts_json or "{}")
    bits = []
    if "inflation" in f:
        bits.append(f"inflation {_num(f['inflation'], 4)}")
        if f.get("pisot") is not None:
            bits.append("Pisot" if f["pisot"] else "not Pisot")
    bits.append(f"{f.get('vertex_stars', 0)} corners")
    if "finite" in f:
        bits.append("finite local complexity" if f["finite"] else "neighbour pairs do not close")
    if "ways_settled" in f and not f["ways_settled"]:
        bits.append("directions rising")
    if f.get("rotation", 0) > 2:
        bits.append(f"{f['rotation']}-fold")
    if f.get("valid") is False:
        bits.append("not a dissection")
    return ", ".join(bits)
