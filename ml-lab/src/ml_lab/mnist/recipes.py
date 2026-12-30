"""The Recipes: one run, and the Page of the model with all that is around its runs."""

from __future__ import annotations

import nu
import nustd.kv as kv
from nucell.cell import add
from nucell.recipe import Recipe
from nucell_std.state import state

from ml_lab.board import LINKS, board, place

from . import compare, new_run, read_digits, run_page
from .state import MNIST, RUN, Run
from .training import TRAIN


__all__ = ["MNIST_RECIPE", "RUN_RECIPE"]


ABOUT = """\
### A small CNN that learns to read handwritten digits

Start a run and it trains in the background, with a page of its own to watch and steer it. Close the space while it trains and open it again: the run goes on from its last checkpoint.
"""


def make_run(
    name: nu.StrArg = "run",
    optimizer: nu.StrArg = "adam",
    lr: nu.FloatArg = 1e-3,
    batch_size: nu.IntArg = 64,
    channels: nu.IntArg = 16,
    epochs: nu.IntArg = 3,
    dropout: nu.FloatArg = 0.25,
    seed: nu.IntArg = 0,
) -> nu.Nu:
    """The Page of one run, with the Cell that trains it. ``state.start`` starts it."""
    settings = nu.Dict.of(
        optimizer=optimizer,
        lr=lr,
        batch_size=batch_size,
        channels=channels,
        epochs=epochs,
        dropout=dropout,
        seed=seed,
    )

    def fill(id: nu.Ref) -> nu.Nu:
        run = state(Run, id)
        kept = kv.atomic(run.settings.set(settings) >> run.lr.set(lr) >> run.status.set("ready"))
        # Training has a process of its own.
        job = add(id, "train", cls=["mp-proc"], spec=f"ml_lab.{TRAIN.name}", version=TRAIN.version)
        return kept >> job

    return board(name, run_page.BLOCKS, icon="activity", cls=[RUN], fill=fill)


def make_mnist() -> nu.Nu:
    """The Page of the model: starting runs, comparing them, and reading digits with them."""

    def fill(id: nu.Ref) -> nu.Nu:
        pages = (
            board(
                "new-run",
                new_run.BLOCKS,
                icon="rocket",
                about="Pick the settings and start a run, or three to compare",
            ),
            board(
                "compare-runs",
                compare.BLOCKS,
                icon="trophy",
                about="Every run side by side: a table, their curves, the best one",
            ),
            board(
                "read-digits",
                read_digits.BLOCKS,
                icon="pencil",
                about="Draw a digit and the model of a run reads it, also while it trains",
            ),
        )
        return nu.Sequential(*(place(page, id) for page in pages))

    return board(
        "mnist",
        {"best-run": compare.BEST_RUN, "pages": LINKS},
        icon="network",
        about="A small CNN that learns to read handwritten digits",
        text=ABOUT,
        cls=[MNIST],
        fill=fill,
    )


RUN_RECIPE = Recipe(
    "mnist.run", "A training run on MNIST with these settings, not started yet.", make_run
)

MNIST_RECIPE = Recipe(
    "mnist", "A small CNN on MNIST: start runs, compare them, read digits with them.", make_mnist
)
