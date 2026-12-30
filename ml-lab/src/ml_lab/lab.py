"""The Recipe of the whole space."""

from __future__ import annotations

import nu
from nucell.recipe import Recipe, use

from .board import LINKS, board, place


__all__ = ["LAB_RECIPE"]


ABOUT = """\
### A lab for training models

Each model has a page of its own, with its runs under it. Training goes on in the background, also when no page is open.
"""


def new_lab() -> nu.Nu:
    """The first Page, with a Page for each model."""

    def fill(id: nu.Ref) -> nu.Nu:
        return place(use("ml_lab.mnist"), id)

    return board("ml-lab", {"models": LINKS}, icon="flask-conical", text=ABOUT, fill=fill)


LAB_RECIPE = Recipe(
    "lab",
    "Train a small CNN on MNIST, steer it while it trains, and compare every run.",
    new_lab,
    {"title": "ML lab", "icon": "lucide:flask-conical", "menu": "page"},
)
