"""A board: numbers and charts, three to a row where there is room and one below the other where not."""

from __future__ import annotations

import nu
from nuspace.page import Page, arrangement, viewport

from .recipe import page_recipe, put_new


__all__ = ["RECIPES", "SPECS"]


class Board(Page, arrangement.Layout, viewport.Screen):
    """Lays its Blocks out by how wide it is on the screen, in each window on its own."""

    width = "board"

    @classmethod
    def reactions(cls, ref: nu.Ref) -> list[nu.Nu]:
        """One to a row, and three from 720 pixels on."""
        return [arrangement.reflow(ref, ((0, 1), (720, 3)))]


BOARD = Board.spec("board", "0.1.0")


NUMBERS = [
    {"label": "Requests today", "value": "48.2k", "delta": "+6.1%", "trend": "up"},
    {"label": "Error rate", "value": "0.14%", "delta": "-0.03 pts", "trend": "down"},
    {"label": "p95 latency", "value": "212 ms", "delta": "+9 ms", "trend": "up"},
]
HOURS = [
    ["09", 1180],
    ["10", 1640],
    ["11", 1910],
    ["12", 2250],
    ["13", 2010],
    ["14", 2380],
    ["15", 2120],
]
ERRORS = [["api", 41], ["worker", 17], ["auth", 6], ["db", 3]]


def fill(page: nu.Ref) -> nu.Nu:
    """Three numbers and two charts."""

    def stat(one: nu.Ref) -> nu.Nu:
        args = {name: one[name] for name in ("label", "value", "delta", "trend")}
        return put_new("showcase.stat", page, **args)

    hours = put_new(
        "showcase.line", page, title="Requests per hour", series=["Requests"], rows=HOURS
    )
    errors = put_new(
        "showcase.bars",
        page,
        title="Errors by service",
        series=["Errors"],
        rows=ERRORS,
        horizontal=True,
    )
    return nu.ForEachDo(NUMBERS, stat) >> hours >> errors


SPECS = (BOARD,)

RECIPES = (
    page_recipe(
        "board",
        "Numbers and charts, three to a row in a wide window and one in a narrow one.",
        title="Board",
        icon="lucide:layout-dashboard",
        kind=BOARD,
        fill=fill,
    ),
)
