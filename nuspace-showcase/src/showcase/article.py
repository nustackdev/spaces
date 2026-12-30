"""An article: a Page that is only read. Nothing can be added, removed or moved."""

from __future__ import annotations

import nu
from nuspace.page import Page, arrangement

from .recipe import page_recipe, put_new


__all__ = ["RECIPES", "SPECS"]


class Article(Page, arrangement.List):
    """Blocks one below the other, and nothing else. The smallest kind of Page there is."""

    arrangement_enabled = False
    frame = "bare"
    gutter = False


ARTICLE = Article.spec("article", "0.1.0")


PARTS = (
    "# A Page is a program\n\n"
    "*Why a document, a chat and a dashboard are one thing with different settings.*",
    "Whatever you open in a space is a Page: some Blocks, and a program that arranges them. A chat, a "
    "document and a board differ in a handful of choices, not in how they are made.",
    "## Three choices\n\n"
    "How the Blocks sit, in a list or in rows. Who may add or remove them. What the program hears of "
    "the screen: the scroll, the size, the end.",
    "> What a Page can do is in its class line. How it does it is a setting.",
    "## Only to read\n\n"
    "This article is a List with nothing else: no adding, no removing, and nothing moves.",
)


def fill(page: nu.Ref) -> nu.Nu:
    """The text, a Block for each part."""
    return nu.ForEachDo(PARTS, lambda text: put_new("showcase.text", page, text=text))


SPECS = (ARTICLE,)

RECIPES = (
    page_recipe(
        "article",
        "A page that is only read: nothing to add, remove or move.",
        title="Article",
        icon="lucide:newspaper",
        kind=ARTICLE,
        fill=fill,
    ),
)
