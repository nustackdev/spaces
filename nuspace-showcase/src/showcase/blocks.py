"""Blocks that only draw what they were made with: a text, a number, a chart, a table.

One Spec each, and what it draws is in its args. Such a program ends, and what it drew stays.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

import nustd.ui as ui
from nucell.recipe import Recipe
from nucell.spec import Spec
from nuspace.page import made, spec_args


if TYPE_CHECKING:
    import nu


__all__ = ["RECIPES", "SPECS", "new_text"]


def text(text: str) -> nu.Nu:
    """A text to read, written as markdown."""
    return ui.MarkdownRef("text").set(text)


def stat(label: str, value: str, delta: str = "", trend: str = "flat") -> nu.Nu:
    """One number on a card, and how it changed."""
    card = ui.CardRef("stat", props={"size": "sm"})
    return card[0].to(ui.StatRef.slot(label=label, value=value, delta=delta, trend=trend)).init()


def bars(
    title: str, series: list[str], rows: list, subtitle: str = "", horizontal: bool = False
) -> nu.Nu:
    """A bar chart on a card. A row is a name and a number for each of the series."""
    card = ui.CardRef("bars", props={"title": title, "subtitle": subtitle})
    kind = ui.BarChart.slot(series, horizontal=horizontal, height=200, legend=len(series) > 1)
    return card[0].to(kind).set(rows)


def line(title: str, series: list[str], rows: list) -> nu.Nu:
    """A line chart on a card, with rows as :func:`bars` has them."""
    card = ui.CardRef("line", props={"title": title})
    kind = ui.LineChart.slot(series, x_type="category", smooth=True, height=200)
    return card[0].to(kind).set(rows)


def table(label: str, columns: list[dict], rows: list[dict]) -> nu.Nu:
    """Rows and columns, to read. The first column names the row."""
    key = columns[0]["key"]
    kind = ui.DataTableRef.slot(columns=columns, row_key=key, density="compact", label=label)
    return ui.ColumnRef("table")[0].to(kind).set_rows(rows)


TEXT = Spec("text", "0.1.0", text)

SPECS = (
    TEXT,
    Spec("stat", "0.1.0", stat),
    Spec("bars", "0.1.0", bars),
    Spec("line", "0.1.0", line),
    Spec("table", "0.1.0", table),
)


def _new(spec: Spec, **args: object) -> nu.Nu:
    """Make a Block of one of them, with what the Spec takes."""
    name = f"showcase.{spec.name}"
    return made(spec.name, cls=["block"], spec=name, version=spec.version, args=spec_args(**args))


def new_text(text: nu.StrArg) -> nu.Nu:
    """Make a text."""
    return _new(TEXT, text=text)


RECIPES = tuple(
    Recipe(one.name, one.body.__doc__.splitlines()[0], partial(_new, one)) for one in SPECS
)
