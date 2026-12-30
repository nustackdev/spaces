"""Changes to the text of a tiling, each from a text to a new one, and what is asked before one."""

from __future__ import annotations

from .dissect import reseats
from .lang import Definition, Wrong, parse, placed, spell, with_rule
from .patch import LIMIT, sizes


__all__ = ["check", "dropped", "fitting", "reseated", "ruled", "same_tiles", "seats"]


def check(text: str) -> dict[str, str]:
    """The name of the tiling, and what is wrong with the text, ``""`` for nothing. Nothing is grown."""
    try:
        return {"name": parse(text).name, "error": ""}
    except Wrong as error:
        return {"name": "", "error": str(error)}


def fitting(text: str, steps: int) -> int:
    """``steps``, or the most this tiling can be drawn at."""
    d = parse(text)
    if d.kind == "substitution":
        fits = [step for step, tiles in enumerate(sizes(d, 20)) if tiles <= LIMIT]
        most = max(fits, default=1)
    else:
        most = 3 if d.kind == "spectre" else 10
    return max(1, min(int(steps), most))


# --- one rule ---


def seats(d: Definition, tile: str, piece: int) -> list:
    """All ways to put a tile where the piece is, itself among them. Pieces count from 1."""
    return reseats(d, d.rules[tile][piece - 1])


def reseated(text: str, tile: str, piece: int) -> str:
    """The piece in its next seat: turned or mirrored in place, or another tile of its shape."""
    d = parse(text)
    kids = list(d.rules[tile])
    ring = sorted(seats(d, tile, piece), key=lambda k: (k.tile, k.flip, round(k.turn, 6)))
    now = next(i for i, k in enumerate(ring) if spell(k) == spell(kids[piece - 1]))
    kids[piece - 1] = ring[(now + 1) % len(ring)]
    return with_rule(text, tile, kids)


def dropped(text: str, tile: str, piece: int) -> str:
    """The rule without that piece."""
    kids = list(parse(text).rules[tile])
    kids.pop(piece - 1)
    return with_rule(text, tile, kids)


# --- rules that a search found ---


def ruled(text: str, rules: dict[str, list[str]]) -> str:
    """The text with these rules in it, each a line for every piece."""
    for tile, kids in rules.items():
        text = with_rule(text, tile, [placed(kid) for kid in kids])
    return text


def same_tiles(text: str, other: str) -> bool:
    """Whether both have the same tiles and the same factor, so that rules of one are rules of the other."""
    try:
        a, b = parse(text), parse(other)
    except Wrong:
        return False

    def same(x, y) -> bool:
        return len(x.pts) == len(y.pts) and abs(x.pts - y.pts).max() < 1e-9

    return (
        a.kind == b.kind == "substitution"
        and list(a.tiles) == list(b.tiles)
        and abs(complex(a.inflate) - complex(b.inflate)) < 1e-9
        and all(same(a.tiles[name], b.tiles[name]) for name in a.tiles)
    )
