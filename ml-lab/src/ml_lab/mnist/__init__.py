"""A small CNN that learns to read handwritten digits.

What it is, plain Python with no nu in it:

- :mod:`.network`: the model, the data and the device.
- :mod:`.ink`: strokes from a pad, made into a digit as MNIST made its own.

What runs:

- :mod:`.trainer` and :mod:`.reader`: hold a model, to train it and to read digits with it.
- :mod:`.training`: ``train``, the job of one run.
- :mod:`.state`: what a run keeps, and how it is found, started and stopped.

What shows it, a module for each Page with its Blocks, and :mod:`.shown`, which turns
what a run keeps into what they draw:

- :mod:`.new_run`, :mod:`.run_page`, :mod:`.compare` and :mod:`.read_digits`.

And :mod:`.recipes`, which make a run and the Page of the model.
"""

from __future__ import annotations

from . import compare, new_run, read_digits, run_page
from .recipes import MNIST_RECIPE, RUN_RECIPE
from .training import TRAIN


__all__ = ["RECIPES", "SPECS"]


SPECS = (
    TRAIN,
    *new_run.BLOCKS.values(),
    *run_page.BLOCKS.values(),
    *compare.BLOCKS.values(),
    *read_digits.BLOCKS.values(),
)

RECIPES = (MNIST_RECIPE, RUN_RECIPE)
