"""A series that grows for ever, and a chart of it that costs the same at a thousand points or a billion."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.math as math
import nustd.random as random
import nustd.ui as ui
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import made
from nuspace.std.pages import BOARD

from .recipe import page_recipe, put_new
from .ticking import every


__all__ = ["RECIPES", "SPECS"]


#: How many points come at once, twice a second.
BATCH = 25
#: How many are drawn, however many there are.
SAMPLE = 200


class Series(nu.Shape):
    """What the Page keeps, for the two Blocks on it."""

    #: The points by their number. It can give some at random without reading the rest.
    points = kv.Kh57Ref.slot(float)
    count = kv.IntRef.slot()


def _series() -> Series:
    return state(Series, Cell.from_id(Here.cell).parent())


def points() -> nu.Nu:
    """Adds points, and shows how many there are."""
    series, shown = _series(), ui.StatRef("points")

    def wave(nr: nu.Ref) -> nu.Float:
        return math.sin(nu.float(nr) / 200.0) * 10.0 + random.uniform(-1.0, 1.0)

    def add(count: nu.Ref) -> nu.Nu:
        end = nu.Int(count) + BATCH
        more = nu.ForRangeDo(count, end, lambda nr: series.points.set_item(nr, wave(nr)))
        return more >> series.count.set(end)

    now = kv.atomic(series.count.fallback(0))
    return shown.set_label("Points in the series") >> nu.ParallelAsync(
        every(0.5, kv.atomic(nu.let(add, count=series.count.fallback(0)))),
        nu.Reconcile(kv.atomic(series.count.on_change()), shown.set_value(nu.str(now))),
    )


def sample() -> nu.Nu:
    """Draws some of the points, at most once a second."""
    series, chart = _series(), ui.LineChart("chart", props={"height": 320})
    drawn = nu.let(
        lambda some: chart.set(some), some=kv.atomic(nu.sorted(series.points.sample(SAMPLE)))
    )
    draw = nu.IfDo(kv.atomic(series.points.exists()), drawn)
    return nu.Reconcile(kv.atomic(series.count.on_change()), draw >> nu.Delay(1.0))


POINTS = Spec("points", "0.1.0", points)
CHART = Spec("sample", "0.1.0", sample)


def new_points() -> nu.Nu:
    """Make the one that adds them."""
    return made("points", cls=["block"], spec="showcase.points", version=POINTS.version)


def new_sample() -> nu.Nu:
    """Make the chart."""
    return made("sample", cls=["block"], spec="showcase.sample", version=CHART.version)


ABOUT = """\
### How it works

- 50 points a second go into a series in the State of the Page, 25 to a commit. It has no end.
- The chart takes 200 of them at random, spread over the whole series, at most once a second.
- However many windows show it, only one of them adds the next points.
"""


def fill(page: nu.Ref) -> nu.Nu:
    """The number, the chart and how it works."""
    text = put_new("showcase.text", page, text=ABOUT)
    return put_new("showcase.points", page) >> put_new("showcase.sample", page) >> text


SPECS = (POINTS, CHART)

RECIPES = (
    page_recipe(
        "live-chart",
        "A series that grows for ever, charted from 200 of its points.",
        title="Live-chart",
        icon="lucide:chart-line",
        kind=BOARD,
        package="nuspace",
        fill=fill,
    ),
    Recipe("points", "Adds 50 points a second to the series of its Page.", new_points),
    Recipe("sample", "A chart of the series of its Page.", new_sample),
)
