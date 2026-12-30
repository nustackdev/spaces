"""A count that goes up once a second. The smallest live Block: a program between a store and the screen."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.recipe import Recipe
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import made
from nuspace.std.pages import DOC

from .recipe import page_recipe, put_new
from .ticking import every


__all__ = ["RECIPES", "SPECS"]


class Kept(nu.Shape):
    """What it keeps."""

    count = kv.IntRef.slot()


def counter() -> nu.Nu:
    """Counts, and shows the count, whoever changed it."""
    count, shown = state(Kept).count, ui.StatRef("count")
    now = kv.atomic(count.fallback(0))
    return shown.set_label("Count") >> nu.ParallelAsync(
        every(1.0, kv.atomic(count.set(count.fallback(0) + 1))),
        nu.Reconcile(kv.atomic(count.on_change()), shown.set_value(nu.str(now))),
    )


COUNTER = Spec("counter", "0.1.0", counter)


def new_counter(start: nu.IntArg = 0) -> nu.Nu:
    """Make one."""
    return made(
        "counter",
        cls=["block"],
        spec="showcase.counter",
        version=COUNTER.version,
        keep=lambda id: kv.atomic(state(Kept, id).count.set(start)),
    )


ABOUT = """\
### How it works

- The count is in the State of the Block. Close the Page or stop the space, and it goes on from there.
- Each window that shows it runs the program. When it counted last is kept beside the count, so all \
of them together count one a second.
- The number follows State, so every window shows the same one.
"""


def fill(page: nu.Ref) -> nu.Nu:
    """The counter, and how it works."""
    return put_new("showcase.count", page) >> put_new("showcase.text", page, text=ABOUT)


SPECS = (COUNTER,)

RECIPES = (
    page_recipe(
        "counter",
        "A count that goes up once a second, the same in all windows.",
        title="Counter",
        icon="lucide:hash",
        kind=DOC,
        package="nuspace",
        fill=fill,
    ),
    Recipe("count", "A count that goes up once a second.", new_counter),
)
