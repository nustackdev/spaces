"""A list of 300 Blocks. All of them run, and only those near the view are drawn.

For thousands there is :mod:`.chat`, where only those that are loaded run.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from nuspace.page import Page, arrangement, membership, viewport

from .blocks import new_text
from .recipe import page_recipe, put_many


if TYPE_CHECKING:
    import nu


__all__ = ["RECIPES", "SPECS"]


class LongList(Page, arrangement.List, membership.Add, membership.Remove, viewport.Virtualize):
    """As the list of nuspace, for hundreds of Blocks."""


LONG_LIST = LongList.spec("long-list", "0.1.0")


def item(nr: int) -> str:
    """The text of one by its number. Some are longer, so that not all are equally tall."""
    return f"`#{nr}` A numbered Block." + "\n\nOne line more." * (nr % 3)


def fill(page: nu.Ref) -> nu.Nu:
    """The Blocks, numbered from 1."""
    return put_many(page, [item(nr) for nr in range(1, 301)], new_text)


SPECS = (LONG_LIST,)

RECIPES = (
    page_recipe(
        "long-list",
        "300 Blocks that all run. Only those near the view are drawn.",
        title="Long-list",
        icon="lucide:list",
        kind=LONG_LIST,
        fill=fill,
    ),
)
