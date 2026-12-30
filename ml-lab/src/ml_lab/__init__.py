"""A lab for training models. It has one so far: a small CNN on MNIST.

- :mod:`.lab`: the Recipe of the whole space.
- :mod:`.board`: what a Page of the lab is made with, and ``links``, the Block that shows its Pages.
- :mod:`.mnist`: the model, its training, and the Pages about it.
"""

from __future__ import annotations

from . import mnist
from .board import LINKS
from .lab import LAB_RECIPE


__all__ = ["RECIPES", "SPECS"]


SPECS = (LINKS, *mnist.SPECS)

RECIPES = (LAB_RECIPE, *mnist.RECIPES)
