"""A notebook: small nu programs that are edited and run on the Page, each with what it draws under it."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.recipe import Recipe
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import Page, arrangement, made, membership, viewport

from .recipe import page_recipe, put_new


__all__ = ["RECIPES", "SPECS"]


class Notebook(Page, arrangement.List, membership.Add, membership.Remove, viewport.Scroll):
    """Blocks in order, as wide as a dashboard."""

    width = "board"


NOTEBOOK = Notebook.spec("notebook", "0.1.0")


# --- a piece of code ---


class Kept(nu.Shape):
    """What it keeps."""

    #: Python that names its program ``out``, as it ran last.
    source = kv.MSourceRef.slot()


class Body(ui.Column):
    """All it draws."""

    source = ui.CodeRef.slot(language="python", readonly=False, line_numbers=True)
    run = ui.ButtonRef.slot(label="Run", icon="play", size="sm", variant="secondary")
    result = ui.ColumnRef.slot()


class View(nu.Shape):
    """Its place on the Page."""

    body = Body.slot(gap=3, align="start", align_self={"source": "stretch", "result": "stretch"})


def code() -> nu.Nu:
    """Runs the code, and again each time somebody asks for it, in all windows."""
    source, body = state(Kept).source, View.body
    keep = nu.let(lambda typed: kv.atomic(source.set(typed)), typed=nu.Str(body.source))

    # What the program draws goes under the code, wherever it says. What it keeps stays where it is.
    under = nu.shape.rerooter(body.result, rooted=lambda ref: not isinstance(ref, ui.Ref))
    text = kv.atomic(source.fallback(""))
    ran = nu.mrun(nu.meta.MSource(text).construct().transform(under))
    failed = body.result["error"].to(ui.AlertRef.slot(variant="danger", title="It failed"))
    again = body.result.erase() >> body.result.init()
    run = again >> nu.TryCatch(ran, catch=lambda error: failed.set_body(nu.str(error)))

    return ui.boot(body) >> nu.ParallelAsync(
        nu.ReactEvery(nu.OnAny(body.run.on_click(), body.source.on_submit()), keep),
        nu.ReactLatest(kv.atomic(source.on_change()), body.source.set(text) >> run, initial=True),
    )


CODE = Spec("code", "0.1.0", code)


def new_code(source: nu.StrArg = "") -> nu.Nu:
    """Make one."""
    return made(
        "code",
        cls=["block"],
        spec="showcase.code",
        version=CODE.version,
        keep=lambda id: kv.atomic(state(Kept, id).source.set(source)),
    )


# --- the first ones ---

ABOUT = """\
# A week of orders

Each Block here is code. Change it and run it again, with the button or with Shift+Enter. `/code` adds \
another one."""

ORDERS = """\
import nustd.ui as ui

# A week of orders: the day, how many, and what they came to.
WEEK = [
    {"day": "Mon", "orders": 42, "revenue": 1260},
    {"day": "Tue", "orders": 38, "revenue": 1104},
    {"day": "Wed", "orders": 51, "revenue": 1632},
    {"day": "Thu", "orders": 47, "revenue": 1457},
    {"day": "Fri", "orders": 63, "revenue": 2079},
    {"day": "Sat", "orders": 71, "revenue": 2414},
    {"day": "Sun", "orders": 29, "revenue": 841},
]
COLUMNS = ["day", "orders", "revenue"]

table = ui.DataTableRef("week", props={"columns": COLUMNS, "row_key": "day", "density": "compact"})
out = table.set_rows(WEEK)
"""

BY_DAY = """\
import nu
import nustd.ui as ui

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
ORDERS = [42, 38, 51, 47, 63, 71, 29]

# The day with the most orders, then a bar for each.
orders = nu.List(ORDERS)
busiest = nu.List(DAYS)[orders.index(orders.iter().max())]
chart = ui.BarChart("chart", props={"series": ["Orders"], "height": 220})

out = ui.TextRef("busiest").set("Busiest day: " + busiest) >> chart.set(list(zip(DAYS, ORDERS)))
"""

TOTALS = """\
import nu
import nustd.ui as ui

ORDERS = [42, 38, 51, 47, 63, 71, 29]
REVENUE = [1260, 1104, 1632, 1457, 2079, 2414, 841]


class View(nu.Shape):
    total = ui.StatRef.slot(label="Orders this week")
    average = ui.StatRef.slot(label="Average order")


orders = nu.List(ORDERS).iter().sum()
revenue = nu.List(REVENUE).iter().sum()
average = nu.Str("$") + nu.str(nu.int(revenue / orders))

out = View.total.set_value(nu.str(orders)) >> View.average.set_value(average)
"""


def fill(page: nu.Ref) -> nu.Nu:
    """How it works, and three pieces of code."""
    first = [ORDERS, BY_DAY, TOTALS]
    codes = nu.ForEachDo(first, lambda source: put_new("showcase.code", page, source=source))
    return put_new("nuspace.markdown", page, text=ABOUT) >> codes


SPECS = (NOTEBOOK, CODE)

RECIPES = (
    page_recipe(
        "notebook",
        "Small programs to edit and run on the page, each with what it draws under it.",
        title="Notebook",
        icon="lucide:notebook-pen",
        kind=NOTEBOOK,
        fill=fill,
    ),
    Recipe(
        "code",
        "A nu program to edit and run in place.",
        new_code,
        {"title": "Code", "icon": "lucide:code", "menu": "block"},
    ),
)
