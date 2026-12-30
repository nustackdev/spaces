"""The Page ``compare-runs``: every run side by side, and the best one in a sentence."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ml_lab.board import page_url

from .shown import Best, Overlay, Rows
from .state import Run, beside, mnist, run_view, runs, sampled


__all__ = ["BEST_RUN", "BLOCKS"]


class Picked(nu.Shape):
    """What the Page keeps, for all its Blocks and every window."""

    #: The ids of the runs that are ticked in the table.
    runs = kv.PrimitiveListRef.slot()


_picked = state(Picked, beside()).runs
_views = kv.atomic(runs().map(run_view).to_list())


# --- best run ---


class Leader(ui.Column):
    """What ``best_run`` draws."""

    text = ui.MarkdownRef.slot()
    open = ui.LinkRef.slot(arrow=True)


class BestView(nu.Shape):
    """Its place."""

    leader = Leader.slot(gap=2)


def best_run() -> nu.Nu:
    """The best run, how it was trained, and a link to it."""

    def draw(best: nu.Ref) -> nu.Nu:
        best, shown = nu.Dict(best), BestView.leader
        link = shown.open.set(href=page_url(best["id"]), label=best["label"])
        return shown.text.set(best["text"]) >> nu.IfDo(nu.Str(best["id"]) != "", link)

    return ui.boot(BestView.leader.text) >> nu.Reconcile(
        mnist().on_children_change(), nu.let(draw, best=Best(_views)), every=2.0
    )


# --- table ---


def _column(key: str, label: str, **more: object) -> dict:
    return {"key": key, "label": label, "editable": False, **more}


_COLUMNS = [
    {"key": "plot", "label": "Plot", "kind": "bool", "width": 60},
    _column("run", "Run", cell=ui.PageLinkRef.slot(variant="inline")),
    _column("status", "Status", cell=ui.StatusPillRef, width=120),
    _column("optimizer", "Optimizer", hide_below=900),
    _column("lr", "LR", align="end", width=80),
    _column("batch_size", "Batch", align="end", hide_below=900),
    _column("channels", "Channels", align="end", hide_below=1100),
    _column("dropout", "Dropout", align="end", hide_below=1100),
    _column("epochs", "Epochs", align="end", hide_below=1100),
    _column("progress", "Progress", cell=ui.ProgressRef, width=120, hide_below=640),
    _column("loss", "Train loss", align="end"),
    _column("best", "Best test", align="end"),
    _column("final", "Final test", align="end"),
]


class TableView(nu.Shape):
    """What ``run_table`` draws."""

    table = ui.DataTableRef.slot(
        columns=_COLUMNS, row_key="id", editable=True, density="compact", label="Runs"
    )


def run_table() -> nu.Nu:
    """The settings and scores of all runs. The ticked ones are in the charts."""
    table = TableView.table

    def tick(edit: nu.Ref) -> nu.Nu:
        id = nu.Str(edit["key"])
        others = nu.List(_picked.fallback([])).iter().filter(lambda one: nu.Str(one) != id)
        kept = others.to_list()
        return kv.atomic(_picked.set(nu.If(edit["value"], kept + nu.List.of(id), kept)))

    change = nu.OnAny(mnist().on_children_change(), kv.atomic(_picked.on_change()))
    rows = Rows(_views, kv.atomic(_picked.fallback([])))
    return ui.boot(table) >> nu.ParallelAsync(
        nu.Reconcile(change, nu.let(table.set_rows, rows=rows), every=2.0),
        nu.ReactEvery(table.on_edit(), tick),
    )


# --- curves ---


#: The most points of a line, however long the run.
POINTS = 300


class Charts(nu.Shape):
    """What ``run_curves`` draws."""

    grid = ui.GridRef.slot(cols=2, stack_below=800, gap=4)


#: The names of the runs are long, so they are under the lines.
_UNDER = {
    "legend": {"type": "plain", "top": "auto", "bottom": 0},
    "grid": {"top": 24, "bottom": 84},
}

_acc = (
    Charts.grid[0, 0]
    .to(ui.CardRef.slot(title="Test accuracy"))["chart"]
    .to(ui.LineChart.slot(y_format="{value}%", legend=True, height=340, option=_UNDER))
)
_loss = (
    Charts.grid[0, 1]
    .to(ui.CardRef.slot(title="Train loss"))["chart"]
    .to(ui.LineChart.slot(legend=True, height=340, option=_UNDER))
)


def run_curves() -> nu.Nu:
    """The test accuracy and the train loss of the runs, a line each."""

    def one(run: nu.Nu) -> nu.Nu:
        kept = state(Run, run)
        return nu.Dict.of(
            id=run.id,
            name=run.name,
            acc=sampled(kept.test_acc, POINTS),
            loss=sampled(kept.loss, POINTS),
        )

    def draw(now: nu.Ref) -> nu.Nu:
        now = nu.Dict(now)
        drawn = _acc.set(now["acc"]) >> _loss.set(now["loss"])
        return drawn >> _acc.merge(now["legend"]) >> _loss.merge(now["legend"])

    read = Overlay(kv.atomic(runs().map(one).to_list()), kv.atomic(_picked.fallback([])))
    change = nu.OnAny(mnist().on_children_change(), kv.atomic(_picked.on_change()))
    return ui.boot(Charts.grid) >> nu.Reconcile(change, nu.let(draw, now=read), every=2.0)


BEST_RUN = Spec("mnist.best_run", "0.1.0", best_run)

BLOCKS = {
    "best-run": BEST_RUN,
    "runs": Spec("mnist.run_table", "0.1.0", run_table),
    "curves": Spec("mnist.run_curves", "0.1.0", run_curves),
}
