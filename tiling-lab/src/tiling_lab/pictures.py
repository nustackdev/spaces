"""Pictures of a tiling and of a wallpaper group, for an ``img`` or a frame.

They are asked for by the text of the tiling. A patch that is grown once is kept for a while, as the
Blocks of a page draw and measure the same one.
"""

from __future__ import annotations

import math
import threading
from collections import OrderedDict
from functools import wraps
from typing import TYPE_CHECKING

import numpy as np

# All of these here and now: two threads that import one for the first time can break each other.
import pysat.solvers  # noqa: F401
import scipy.ndimage
import scipy.spatial  # noqa: F401
import shapely.geometry  # noqa: F401
import sympy  # noqa: F401

from . import draw, measure
from .lang import Wrong, parse
from .patch import LIMIT, SPECTRE, Patch, grow, stretch


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = [
    "GRID",
    "diffraction",
    "grid_spectrum",
    "motif",
    "once",
    "patch",
    "picture",
    "spectre",
    "spectrum",
    "swatch",
    "tile_set",
    "viewer",
]


#: How many answers of all that is asked :func:`once` are kept.
KEPT = 160

_answers: OrderedDict = OrderedDict()
_asking: dict = {}
_guard = threading.Lock()


def once(fn: Callable) -> Callable:
    """Keep the last answers of ``fn``. Two threads that ask the same at once wait for one answer."""

    @wraps(fn)
    def ask(*args: object) -> object:
        key = (fn.__name__, *args)
        with _guard:
            if key in _answers:
                _answers.move_to_end(key)
                return _answers[key]
            lock = _asking.setdefault(key, threading.Lock())
        with lock:
            if key not in _answers:
                got = fn(*args)
                with _guard:
                    _answers[key] = got
                    _asking.pop(key, None)
                    while len(_answers) > KEPT:
                        _answers.popitem(last=False)
                return got
        return ask(*args)

    return ask


# --- a tiling ---


@once
def patch(text: str, steps: int, limit: int = LIMIT) -> Patch:
    """The tiling, grown that many steps, or as many as ``limit`` tiles allow."""
    return grow(parse(text), int(steps), limit)


def _colour(p: Patch) -> str:
    """One kind of tile says nothing in one colour: show how the tiles lie instead."""
    return "direction" if len(p.kinds) == 1 and not p.kinds[0].parts else "kind"


def viewer(text: str, steps: int, **look: object) -> dict:
    """A document to drag and zoom the patch in, how many ``tiles`` it has, and a ``note`` on it.

    One that can't grow yet, as a rule is missing, says so in the document.
    """
    try:
        p = patch(text, steps)
    except Wrong as error:
        return {"html": draw.message(str(error)), "tiles": 0, "note": ""}
    return {"html": draw.viewer(p, _colour(p), **look), "tiles": len(p), "note": p.note}


@once
def picture(text: str, steps: int, aspect: float, zoom: float) -> str:
    """A small picture of the middle of it."""
    p = patch(text, steps, 3000)
    return draw.uri(draw.svg(p, _colour(p), 360, float(aspect), float(zoom)))


@once
def diffraction(text: str, steps: int, limit: int, size: int) -> tuple[object, int, float]:
    """The diffraction of its corners, and the order and the score of the symmetry in it. None for too few."""
    image, _ = measure.diffraction(patch(text, steps, limit), size)
    return (image, *measure.symmetry(image)) if image is not None else (None, 0, 0.0)


def spectrum(text: str, steps: int) -> dict[str, str]:
    """The diffraction as a picture, and what it says."""
    image, order, score = diffraction(text, int(steps), LIMIT, 512)
    if not order:
        said = "Too few corners yet."
    elif order == 2:
        said = "No rotation beyond the half turn that every diffraction pattern has."
    else:
        said = f"{order}-fold, matching itself to {100 * score:.0f}% when turned."
    note = f"{said} From the corners of {len(patch(text, steps)):,} tiles."
    return {"src": draw.spectrum(image, 520), "note": note}


# --- a multigrid ---

#: How far one is grown for its page, and the most rhombs of it.
GRID = (9, 2600)


@once
def grid_spectrum(text: str) -> str:
    """The diffraction of a multigrid."""
    return draw.spectrum(diffraction(text, *GRID, 420)[0], 460)


# --- the spectre ---


@once
def _middle_tile() -> int:
    p = patch("spectre\n", 4)
    centre, _ = draw.middle(p)
    return int(np.argmin(np.abs(p.p - centre)))


def spectre(angle: float) -> tuple[str, Patch]:
    """The spectre tiling with its edge lengths at ``angle``, its tiles kept at one area, and the patch."""
    a, b = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    areas = [abs(draw.area(stretch(SPECTRE, *edges))) for edges in ((a, b), (b, a))]
    size = math.sqrt(sum(areas) / 2)
    p = patch(f"spectre\nedges {round(a / size, 9)} {round(b / size, 9)}\n", 4)
    # One tile stays in the middle while the rest moves around it.
    centre, width = p.p[_middle_tile()], 25.0
    box = (centre.real - width / 2, centre.imag - width / 3.4, width, width / 1.7)
    return draw.uri(draw.svg(p, "kind", 900, 1.7, box=box)), p


# --- Wang tiles ---


def tile_set(text: str) -> str:
    """The tiles of a Wang set in rows of seven, their colours written on them."""
    tiles = parse(text).wang
    colors = sorted({color for _, sides in tiles for color in sides})
    columns, width, height = 7, 560, 280
    w, out = width / columns, []
    for i, (name, (right, top, left, bottom)) in enumerate(tiles):
        x, y, s = (i % columns) * w + 8, (i // columns) * (w + 22) + 6, w - 16
        cx, cy = x + s / 2, y + s / 2
        sides = (
            (right, (x + s, y), (x + s, y + s), (0.3, 0)),
            (top, (x, y), (x + s, y), (0, -0.3)),
            (left, (x, y), (x, y + s), (-0.3, 0)),
            (bottom, (x, y + s), (x + s, y + s), (0, 0.3)),
        )
        for color, p, q, (dx, dy) in sides:
            out.append(
                f'<path d="M{p[0]} {p[1]}L{q[0]} {q[1]}L{cx} {cy}Z" fill="{draw.glaze(colors.index(color))}" '
                f'stroke="{draw.GROUT}" stroke-width="1.4" stroke-linejoin="round"/>'
            )
            out.append(draw._label(np.array([complex(cx + dx * s, cy + dy * s)]), color, 0, 11))
        out.append(
            f'<text x="{cx}" y="{y + s + 14}" font-size="11" fill="#8b93a1" text-anchor="middle" '
            f'font-family="Inter,system-ui,sans-serif">{name}</text>'
        )
    used = ((len(tiles) - 1) // columns + 1) * (w + 22) + 6
    box = (
        f'width="{width}" height="{height}" viewBox="0 {(used - height) / 2:.0f} {width} {height}"'
    )
    return draw.uri(f'<svg xmlns="http://www.w3.org/2000/svg" {box}>{"".join(out)}</svg>')


# --- a wallpaper group ---


def motif(drawn: list[dict]) -> list[dict] | None:
    """What was drawn on a board, as lines for :func:`.draw.wallpaper`. None for nothing, which draws a leaf."""
    out = []
    for one in drawn:
        points = one.get("points") or []
        if one["type"] in ("rect", "ellipse"):
            x, y, w, h = (one[key] for key in "xywh")
            if one["type"] == "rect":
                points = [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]]
            else:
                around = [t / 12 * math.pi for t in range(25)]
                points = [
                    [x + w / 2 * (1 + math.cos(t)), y + h / 2 * (1 + math.sin(t))] for t in around
                ]
        if len(points) > 1:
            some = [*points[:: max(1, len(points) // 60)], points[-1]]
            filled = one.get("fill", "none") not in ("none", None, "")
            out.append({"points": [point[:2] for point in some], "fill": filled})
    return out or None


def swatch(group: str, drawn: list[dict]) -> str:
    """A small picture of the group, with this motif."""
    look = {"px": 220, "aspect": 1.3, "cells": 2.1, "show": False}
    return draw.uri(draw.wallpaper(group, strokes=motif(drawn), **look))
