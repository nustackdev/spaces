"""What is measured about a tiling, in the words and rows that a page shows."""

from __future__ import annotations

import numpy as np

from . import draw, measure
from .dissect import fault
from .edits import seats
from .lang import Definition, parse, spell
from .patch import Patch
from .pictures import once, patch


__all__ = [
    "corners",
    "facts",
    "growth",
    "measures",
    "rule",
    "rule_picture",
    "side_by_side",
    "summary",
]


def _num(x: object, digits: int = 6) -> str:
    return f"{x:.{digits}f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def _yes(x: bool) -> str:
    return "yes" if x else "no"


def _no_rule(d: Definition) -> list[str]:
    return [name for name in d.tiles if not d.rules.get(name)]


@once
def _pairs(text: str) -> dict:
    """The neighbour closure, or nothing for a rule that is no dissection: there the argument fails."""
    d = parse(text)
    return {} if any(any(fault(d, name)) for name in d.tiles) else measure.neighbours(d)


@once
def _profile(text: str) -> list[dict]:
    return measure.profile(parse(text), 14, 3200)


# --- the table of measures ---


def _substitution(text: str, d: Definition, p: Patch) -> list[list[str]]:
    a = measure.algebra(d)
    root = f"root of {a['minpoly']}" if a["minpoly"] else "turned: a complex factor"
    rows = [["Inflation", _num(a["inflation"]), root]]
    if a["degree"]:
        kind = "Pisot" if a["pisot"] else "Salem" if a["salem"] else "not Pisot"
        if a["degree"] == 1:
            why = "an integer"
        elif a["pisot"]:
            why = "the other roots are inside the unit circle"
        else:
            why = f"the largest other root has size {_num(a['second'], 4)}"
        rows.append(["Kind of number", kind + (", a unit" if a["unimodular"] else ""), why])
    rows.append(["Characteristic polynomial", a["charpoly"], "of the substitution matrix"])
    mixes = "every tile ends up holding every tile"
    apart = "some tiles never appear inside others"
    rows.append(["Primitive", _yes(a["primitive"]), mixes if a["primitive"] else apart])
    if a["primitive"] and len(a["names"]) > 1:
        seen = np.bincount(p.t, minlength=len(p.kinds)) / max(len(p), 1)
        for name, share, here in zip(a["names"], a["frequency"], seen):
            in_patch = f"{_num(float(100 * here), 3)}% in this patch"
            rows.append([f"Share of {name}", f"{_num(100 * share, 3)}%", in_patch])
    if near := _pairs(text):
        closed = "closed under the rule: finite local complexity up to rotation"
        count = f"{near['pairs']:,}" if near["closed"] else f"over {near['pairs'] - 1:,}"
        why = closed if near["closed"] else "not closed when the count was stopped"
        rows.append(["Neighbour pairs", count, why])
    if bad := measure.scale_fault(d):
        why = "the pieces do not add up to the inflated tile"
        rows.insert(0, ["Areas do not match", ", ".join(bad), why])
    return rows


def _wang(text: str, d: Definition, p: Patch) -> list[list[str]]:
    colors = len({color for _, sides in d.wang for color in sides})
    return [
        ["Tiles", str(len(d.wang)), ""],
        ["Colours", str(colors), "sides never match tops, only each other"],
        ["Square filled", f"{p.depth} by {p.depth}", p.note],
    ]


def _grid(text: str, d: Definition, p: Patch) -> list[list[str]]:
    # Rounded, and with no minus on a zero.
    total = round(sum(d.offsets), 9) + 0.0
    penrose = d.order == 5 and abs(total - round(total)) < 1e-9
    return [
        ["Families of lines", str(d.order), ""],
        ["Sum of offsets", _num(total, 4), "an integer: a Penrose tiling" if penrose else ""],
        ["Kinds of rhomb", str(len(p.kinds)), ", ".join(kind.name[1:] + "°" for kind in p.kinds)],
    ]


def _spectre(text: str, d: Definition, p: Patch) -> list[list[str]]:
    a, b = d.edges
    return [
        ["Edges", f"{_num(a, 4)} and {_num(b, 4)}", ""],
        ["Odd ones", str(int((p.t == 1).sum())), "turned by an odd multiple of 30°"],
    ]


def _periodic(text: str, d: Definition, p: Patch) -> list[list[str]]:
    return [["Tiles in a lattice cell", str(len(d.cell)), ""]]


_ROWS = {
    "substitution": _substitution,
    "wang": _wang,
    "grid": _grid,
    "spectre": _spectre,
    "periodic": _periodic,
}


def measures(text: str, steps: int) -> dict:
    """What the rule says exactly and the patch shows: ``rows`` of measure, value and meaning, and the matrix."""
    d = parse(text)
    if d.kind == "substitution" and (missing := _no_rule(d)):
        return {"rows": [["Still without a rule", ", ".join(missing), ""]], "matrix": ""}
    p = patch(text, steps)
    turned = [
        "Directions",
        f"{measure.orientations(p):,}",
        "ways the tiles are turned in this patch",
    ]
    rows, matrix = [*_ROWS[d.kind](text, d, p), turned], ""
    if d.kind == "substitution":
        held = measure.algebra(d)["matrix"]
        width = max(len(str(x)) for row in held for x in row)
        matrix = "\n".join("  ".join(str(x).rjust(width) for x in row) for row in held)
    return {"rows": rows, "matrix": matrix}


# --- step by step ---


def growth(text: str) -> dict:
    """Kinds of corner and directions at each step, and whether local complexity is finite, as ``note``."""
    d = parse(text)
    if d.kind != "substitution" or _no_rule(d):
        other = "Counted step by step for substitutions only."
        note = "Counted once every tile has a rule." if d.kind == "substitution" else other
        return {"corners": [], "directions": [], "note": note}
    steps = _profile(text)
    return {
        "corners": [[one["step"], one["stars"]] for one in steps],
        "directions": [[one["step"], one["ways"]] for one in steps],
        "note": _complexity(steps, _pairs(text)),
    }


def _complexity(steps: list[dict], pairs: dict) -> str:
    if pairs and not pairs["closed"]:
        return (
            f"The neighbour pairs had not closed up at {pairs['pairs']:,}. "
            "That suggests infinite local complexity, and does not prove it."
        )
    if pairs:
        turning = len(steps) > 1 and steps[-1]["ways"] != steps[-2]["ways"]
        said = (
            f"Finite local complexity{' up to rotation' if turning else ''}: under the rule the neighbour "
            f"pairs close up at {pairs['pairs']:,}, after {pairs['rounds']} rounds."
        )
        more = " New directions keep coming, so it is not finite up to translation."
        return said + (more if turning else "")
    if len(steps) < 3:
        return "Too few steps fit to say."
    before, last = steps[-2], steps[-1]
    if before["stars"] != last["stars"]:
        return (
            f"New corners still appear, {last['stars'] - before['stars']} at step {last['step']}. "
            "Either it needs more steps or local complexity is infinite."
        )
    if before["ways"] != last["ways"]:
        return (
            f"Corners settle at {last['stars']} kinds, but new directions keep coming: "
            "finite up to rotation, not up to translation."
        )
    return (
        f"Both counts stood still at the last step, at {last['stars']} and {last['ways']}. "
        "That points to finite local complexity."
    )


# --- corners ---


def corners(text: str, steps: int) -> dict[str, str]:
    """Every way the tiles meet around a corner, as a picture, and how many there are."""
    p = patch(text, steps, 5000)
    found = measure.stars(p)
    kinds = found.get("kinds", 0)
    note = f"{kinds} kind{'s' * (kinds != 1)} of corner among {found['inside']:,} that are surrounded, up to rotation."
    if found["edge_to_edge"] is False:
        note += " Some corners lie inside another tile's edge."
    elif found["edge_to_edge"]:
        note += " The tiles meet edge to edge."
    return {"src": draw.uri(draw.star_sheet(p, found["stars"][:18])), "note": note}


# --- a rule ---


def _verdict(d: Definition, tile: str) -> tuple[bool, str]:
    """Whether the rule of ``tile`` is a dissection, in words too."""
    if not d.rules.get(tile):
        return False, f"{tile} has no rule yet. The search below can find every one there is."
    gap, overlap, overhang = (sum(shape.area for shape in part) for part in fault(d, tile))
    if not (gap or overlap or overhang):
        return True, f"The {len(d.rules[tile])} pieces fill the inflated {tile} exactly."
    parts = {"gap": gap, "overlap": overlap, "overhang": overhang}
    area = d.tiles[tile].area
    off = ", ".join(f"{size / area:.3g} tiles of {what}" for what, size in parts.items() if size)
    return False, f"Not a dissection: {off}."


def rule(text: str, tile: str, piece: int) -> dict:
    """The rule of ``tile`` with that piece picked, 0 for none. An unknown tile is the first one."""
    d = parse(text)
    if d.kind != "substitution":
        said = "Rules are for substitutions. This one is made another way."
        return {"tiles": [], "said": said, "tone": "neutral"}
    tile = tile if tile in d.tiles else next(iter(d.tiles))
    pieces = d.rules.get(tile, [])
    piece = max(0, min(int(piece), len(pieces)))
    good, said = _verdict(d, tile)
    return {
        "tiles": list(d.tiles),
        "tile": tile,
        "piece": piece,
        "pieces": len(pieces),
        "seats": len(seats(d, tile, piece)) if piece else 0,
        "src": draw.uri(draw.rule(d, tile, piece, 480, 1.3)),
        "where": f"{piece}: {spell(pieces[piece - 1])}"
        if piece
        else "Pick a piece to turn or drop it.",
        "said": said,
        "tone": "ok" if good else "danger",
    }


def rule_picture(text: str, tile: str) -> str:
    return draw.uri(draw.rule(parse(text), tile, 0, 240, 1.35, numbers=False))


# --- experiments ---


def facts(text: str, steps: int) -> dict:
    """What an experiment keeps, and a question may ask about, see :data:`.evidence.FACTS`."""
    return measure.facts(parse(text), patch(text, steps))


def summary(facts: dict) -> str:
    """The facts of an experiment in a line."""
    said = []
    if "inflation" in facts:
        said.append(f"inflation {_num(facts['inflation'], 4)}")
        if facts["pisot"] is not None:
            said.append("Pisot" if facts["pisot"] else "not Pisot")
    said.append(f"{facts['vertex_stars']} corners")
    if "finite" in facts:
        said.append(
            "finite local complexity" if facts["finite"] else "neighbour pairs do not close"
        )
    if not facts.get("ways_settled", True):
        said.append("directions rising")
    if facts.get("rotation", 0) > 2:
        said.append(f"{facts['rotation']}-fold")
    if not facts.get("valid", True):
        said.append("not a dissection")
    return ", ".join(said)


def side_by_side(experiments: dict[str, dict]) -> list[dict[str, str]]:
    """A row for each experiment, by its key."""

    def word(x: object) -> str:
        if isinstance(x, bool):
            return _yes(x)
        return "" if x is None else f"{x:.5g}" if isinstance(x, float) else str(x)

    def row(key: str, name: str, facts: dict) -> dict[str, str]:
        rising = {
            part: "" if facts.get(f"{part}_settled", True) else " ↑" for part in ("stars", "ways")
        }
        pairs = (
            ""
            if "finite" not in facts
            else str(facts["neighbours"])
            if facts["finite"]
            else "do not close"
        )
        return {
            "id": key,
            "name": name,
            "inflation": word(facts.get("inflation")),
            "root": facts.get("minpoly") or "",
            "pisot": word(facts.get("pisot")),
            "edge": word(facts["edge_to_edge"]),
            "corners": word(facts["vertex_stars"]) + rising["stars"],
            "pairs": pairs,
            "directions": word(facts["orientations"]) + rising["ways"],
            "rotation": word(facts.get("rotation")),
        }

    return [row(key, one["name"], one["facts"]) for key, one in experiments.items()]
