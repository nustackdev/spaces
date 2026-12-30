"""A document: texts to edit in place, and a chart beside a table. The kind is the plain Page of nuspace."""

from __future__ import annotations

import nu
import nustd.kv as kv
from nucell.cell import Cell
from nucell_std.state import state
from nuspace.page.arrangement import LayoutState
from nuspace.std.pages import DOC

from .recipe import page_recipe, put_new


__all__ = ["RECIPES", "SPECS"]


TITLE = """\
# Rate limits for the public API

Status: **in review** · Owner: Ada Park · Last edit: March 3"""

WHY = """\
## Why

One customer's export loop took the API down twice last month. Limits per plan keep one heavy caller \
from slowing everyone, and tell people what they can count on."""

ROLLOUT = """\
## Rollout

1. Count and log for two weeks, block nothing.
2. Send the limit headers on every response.
3. Block above the burst, Free first, then Team, then Business."""

QUESTIONS = """\
## Open questions

- Does an export count once, or once per page it streams?
- Should a burst carry over from a quiet minute?"""

COLUMNS = [
    {"key": "plan", "label": "Plan"},
    {"key": "read", "label": "Reads", "align": "end"},
    {"key": "write", "label": "Writes", "align": "end"},
    {"key": "burst", "label": "Burst", "align": "end"},
]
LIMITS = [
    {"plan": "Free", "read": 60, "write": 10, "burst": "2x"},
    {"plan": "Team", "read": 600, "write": 120, "burst": "3x"},
    {"plan": "Business", "read": 3000, "write": 600, "burst": "5x"},
]
REQUESTS = [["Read", 60, 600, 3000], ["Write", 10, 120, 600], ["Export", 1, 10, 60]]


@nu.host
def _Rows(blocks: list[str]) -> list[dict]:  # noqa: N802
    """Each Block in a row of its own, but the third and the fourth side by side."""
    title, why, chart, table, *rest = ({"kind": "block", "block": id} for id in blocks)
    pair = [{"blocks": [one["block"]], "share": 0.5} for one in (chart, table)]
    return [title, why, {"kind": "strip", "columns": pair}, *rest]


def fill(page: nu.Ref) -> nu.Nu:
    """The Blocks from top to bottom, and where they sit."""

    def prose(text: str) -> nu.Nu:
        return put_new("nuspace.markdown", page, text=text)

    chart = put_new(
        "showcase.bars",
        page,
        title="Requests a minute",
        subtitle="By plan and kind",
        series=["Free", "Team", "Business"],
        rows=REQUESTS,
    )
    table = put_new("showcase.table", page, label="Limits", columns=COLUMNS, rows=LIMITS)
    rows = _Rows(Cell.from_id(page).children().to_list())
    sit = nu.let(lambda rows: kv.atomic(state(LayoutState, page).rows.set(rows)), rows=rows)
    return prose(TITLE) >> prose(WHY) >> chart >> table >> prose(ROLLOUT) >> prose(QUESTIONS) >> sit


SPECS = ()

RECIPES = (
    page_recipe(
        "document",
        "Texts to edit in place, and a chart beside a table.",
        title="Document",
        icon="lucide:file-text",
        kind=DOC,
        package="nuspace",
        fill=fill,
    ),
)
