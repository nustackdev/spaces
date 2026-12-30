"""A kanban: three lanes of cards. Drag a card to another lane, or add one with ``/card``."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import Page, arrangement, made, membership
from nuspace.page.arrangement import LayoutState

from .recipe import page_recipe, put_new


__all__ = ["RECIPES", "SPECS"]


class Kanban(Page, arrangement.Layout, membership.Add, membership.Remove):
    """The lanes are the columns of one row, as wide as the window."""

    width = "full"


KANBAN = Kanban.spec("kanban", "0.1.0")


# --- a card ---


class Task(nu.Shape):
    """What a card keeps."""

    #: The markdown on it.
    text = kv.StrRef.slot()


class Face(ui.Card):
    """What it draws."""

    text = ui.MarkdownRef.slot(readonly=False, placeholder="What is to be done")


class View(nu.Shape):
    """Its place on the Page."""

    card = Face.slot(size="sm")


def card() -> nu.Nu:
    """A task, written on it in place."""
    kept, shown = state(Task).text, View.card.text
    return ui.boot(View.card) >> nu.ParallelAsync(
        nu.ReactEvery(shown.on_change(), lambda said: kv.atomic(kept.set(said["value"]))),
        nu.Reconcile(kv.atomic(kept.on_change()), shown.set(kv.atomic(kept.fallback("")))),
    )


CARD = Spec("card", "0.1.0", card)


def new_card(text: nu.StrArg = "") -> nu.Nu:
    """Make one."""
    return made(
        "card",
        cls=["block"],
        spec="showcase.card",
        version=CARD.version,
        keep=lambda id: kv.atomic(state(Task, id).text.set(text)),
    )


# --- the first ones ---

LANES = {
    "To do": (
        "**Rate limit the export endpoint**\n\nAda · `api`",
        "**Empty state for the billing page**\n\nLin · `web`",
        "**Retry the webhook on a 502**\n\nSam · `api`",
        "**Move the nightly report to streaming**\n\nAda · `data`",
    ),
    "Doing": (
        "**Dark mode contrast on cards**\n\nLin · `web`",
        "**Split the settings page in three tabs**\n\nNoor · `web`",
    ),
    "Done": (
        "**Index orders by customer**\n\nSam · `data`",
        "**Fix the flaky login test**\n\nNoor · `tests`",
        "**Cache search by query and index version**\n\nAda · `api`",
    ),
}


CARDS = [text for cards in LANES.values() for text in cards]


@nu.host
def _Rows(blocks: list[str]) -> list[dict]:  # noqa: N802
    """One row with a column for each lane: its name, then its cards. The names are the first Blocks."""
    names, cards = blocks[: len(LANES)], iter(blocks[len(LANES) :])
    lanes = [
        [name, *(next(cards) for _ in texts)]
        for name, texts in zip(names, LANES.values(), strict=True)
    ]
    columns = [{"blocks": lane, "share": 1 / len(lanes)} for lane in lanes]
    return [{"kind": "strip", "columns": columns}]


def fill(page: nu.Ref) -> nu.Nu:
    """The names of the lanes, all cards, and where they sit."""
    heads = [f"#### {lane}" for lane in LANES]
    names = nu.ForEachDo(heads, lambda text: put_new("showcase.text", page, text=text))
    cards = nu.ForEachDo(CARDS, lambda text: put_new("showcase.card", page, text=text))
    rows = _Rows(Cell.from_id(page).children().to_list())
    sit = nu.let(lambda rows: kv.atomic(state(LayoutState, page).rows.set(rows)), rows=rows)
    return names >> cards >> sit


SPECS = (KANBAN, CARD)

RECIPES = (
    page_recipe(
        "kanban",
        "Three lanes of cards. Drag a card to another lane, click one to edit it.",
        title="Kanban",
        icon="lucide:square-kanban",
        kind=KANBAN,
        fill=fill,
    ),
    Recipe(
        "card",
        "A task for a kanban.",
        new_card,
        {"title": "Card", "icon": "lucide:sticky-note", "menu": "block"},
    ),
)
