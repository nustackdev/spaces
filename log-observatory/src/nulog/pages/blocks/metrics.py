"""One series over a window, as a chart, live."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.time
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.std.blocks.editor import both_ways

from .. import reads, shown
from ..opening import with_store
from ..settings import WINDOWS, Log, settings


__all__ = ["METRICS", "Picked"]


class Picked(nu.Shape):
    """What it keeps."""

    #: Nothing for the first one there is.
    series = kv.StrRef.slot()


class Drawn(nu.Shape):
    """What this window shows by now, to draw again only what changed."""

    names = nu.ObjectRef.slot()
    chart = nu.ObjectRef.slot()


# --- the view ---------------------------------------------------------------


class Chart(ui.Card):
    """The points."""

    line = ui.LineChart.slot(
        x_type="time", height=360, area=True, legend=False, max_points=reads.POINTS
    )


class Body(ui.Column):
    """What it draws: the pickers, and below them the chart or why there is none."""

    pickers = ui.RowRef.slot(gap=3, align="end", stack_below=560, grow={0: 2, 1: 1}, max_width=560)
    empty = ui.EmptyStateRef.slot()
    results = ui.GridRef.slot(cols="3fr 1fr", gap=4, stack_below=900)


class View(nu.Shape):
    """Its place on the Page."""

    body = Body.slot(gap=4)


_body = View.body


_series = (
    _body.pickers[0]
    .to(ui.FieldRef.slot(label="Series"))
    .control.to(ui.SelectRef.slot(placeholder="No series yet", searchable=True))
)
_window = (
    _body.pickers[1]
    .to(ui.FieldRef.slot(label="Window"))
    .control.to(ui.SelectRef.slot(options=list(WINDOWS)))
)

_chart = _body.results[0, 0].to(
    Chart.slot(
        title="No series yet", subtitle=f"Up to {reads.POINTS} points sampled from the window"
    )
)
_side = _body.results[0, 1].to(ui.ColumnRef.slot(gap=3))
_tiles = [
    _side[at].to(ui.CardRef.slot(size="sm"))[0].to(ui.StatRef.slot(label=label))
    for at, label in enumerate(("Latest", "Low", "High", "Mean", "Points drawn"))
]


# --- the program ------------------------------------------------------------


def _look(log: str) -> nu.Nu:
    """One look at the store: the names of the series, and a new sample of the one that is picked."""

    def show_names(names: nu.Ref, series: nu.Ref) -> nu.Nu:
        now = nu.Tuple.of(names, series)
        picker = _series.set_options(shown.Options(names)) >> _series.set(series)
        title = _chart.set_title(nu.If(nu.Str(series) == "", "No series yet", series))
        return nu.IfDo(Drawn.names != now, picker >> title >> Drawn.names.set(now))

    def show_chart(now: nu.Ref) -> nu.Nu:
        chart = nu.Dict(now)
        each = [
            tile.set(one["value"], delta=one["delta"], trend=one["trend"])
            for tile, one in ((tile, chart["tiles"][i]) for i, tile in enumerate(_tiles))
        ]
        line = _chart.set_caption(chart["empty"]) >> _chart.line.set(chart["points"])
        return nu.IfDo(Drawn.chart != now, line >> nu.Sequential(*each) >> Drawn.chart.set(now))

    def of(names: nu.Ref, series: nu.Ref) -> nu.Nu:
        points = reads.points(series, nu.int(settings(log)["window"]))
        sample = nu.If(nu.Str(series) == "", nu.List.of(), points)
        chart = nu.let(show_chart, now=shown.Chart(sample, nustd.time.time()))
        return show_names(names, series) >> chart

    def pick(names: nu.Ref) -> nu.Nu:
        series = shown.Picked(names, kv.atomic(state(Picked).series.fallback("")))
        return nu.let(lambda series: of(names, series), series=series)

    return nu.let(pick, names=reads.series())


def metrics(log: str) -> nu.Nu:
    """The pickers over what is kept, and the chart of what they say."""
    series, window = state(Picked).series, state(Log, log).window

    def follow(at: nu.Dict, every: nu.Float) -> nu.Nu:
        change = kv.atomic(nu.OnAny(series.on_change(), window.on_change()))
        going = nu.Reconcile(change, _look(log), every=every)
        return _body.empty.erase() >> nu.let(Drawn, going, names=None, chart=None)

    def without(at: nu.Dict) -> nu.Nu:
        return _body.results.erase() >> _body.empty.set(at["title"], at["note"])

    return ui.boot(_body) >> nu.ParallelAsync(
        # The one that shows is set as the store is read, which knows the series there are.
        both_ways(series, _series, nu.Noop()),
        both_ways(window, _window, _window.set(settings(log)["window"])),
        with_store(log, follow, without),
    )


METRICS = Spec("metrics", "0.1.0", metrics)
