"""The Page ``new-run``: a form that starts runs, and the runs there are."""

from __future__ import annotations

import nu
import nuspace
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nuspace.page import logged

from ml_lab.board import page_url

from .shown import Plan, Rows, Slug
from .state import mnist, run_view, runs, start


__all__ = ["BLOCKS"]


class Form(nu.Shape):
    """What ``form`` draws."""

    history = ui.HistoryRef.slot()
    card = ui.CardRef.slot(
        title="New run",
        subtitle="Start one run, or three with learning rates around the one you pick",
    )


_fields = Form.card["settings"].to(ui.GridRef.slot(cols=3, stack_below=640, gap=4))
_name = Form.card["name"].to(ui.InputRef.slot(placeholder="A name, or leave it empty"))
_buttons = Form.card["buttons"].to(ui.RowRef.slot(gap=2, wrap=True))
_one = _buttons["one"].to(ui.ButtonRef.slot(label="Start run", icon="play"))
_sweep = _buttons["sweep"].to(
    ui.ButtonRef.slot(
        label="Start 3 learning rates", variant="secondary", icon="sliders-horizontal"
    )
)


def _select(row: int, col: int, label: str, options: list[str], value: str) -> ui.SelectRef:
    field = _fields[row, col].to(ui.Field.slot(label=label))
    return field.control.to(ui.SelectRef.slot(options=options, value=value))


_optimizer = _select(0, 0, "Optimizer", ["adam", "adamw", "sgd"], "adam")
_lr = _select(0, 1, "Learning rate", ["1e-4", "3e-4", "1e-3", "3e-3", "1e-2", "3e-2"], "1e-3")
_batch = _select(0, 2, "Batch size", ["32", "64", "128", "256"], "64")
_channels = _select(1, 0, "Conv channels", ["8", "16", "32"], "16")
_epochs = _fields[1, 1].to(ui.NumberInputRef.slot(label="Epochs", min=1, max=20, step=1, value=3))
_dropout = _fields[1, 2].to(
    ui.SliderRef.slot(label="Dropout", min=0, max=0.6, step=0.05, value=0.25)
)


def form() -> nu.Nu:
    """Makes runs as it is filled in, and starts them. The Page of a single one opens."""
    settings = nu.Dict.of(
        optimizer=nu.Str(_optimizer),
        lr=nu.float(_lr),
        batch_size=nu.int(_batch),
        channels=nu.int(_channels),
        epochs=nu.int(_epochs),
        dropout=nu.float(_dropout),
    )

    def begin(how: str) -> nu.Nu:
        def one(asked: nu.Ref) -> nu.Nu:
            asked = nu.Dict(asked)
            args = {
                name: asked[name]
                for name in (
                    "name",
                    "optimizer",
                    "lr",
                    "batch_size",
                    "channels",
                    "epochs",
                    "dropout",
                )
            }
            opened = Form.history.push if how == "one" else lambda _: nu.Noop()
            return nu.let(
                lambda ids: start(nu.List(ids)[0]) >> opened(page_url(nu.List(ids)[0])),
                ids=nuspace.add("ml_lab.mnist.run", mnist(), **args),
            )

        asked = Plan(settings, Slug(_name), kv.atomic(runs().count()), how)
        made = nu.let(lambda asked: nu.ForEachDo(asked, one), asked=asked)
        return logged(made >> _name.reset())

    fields = (_optimizer, _lr, _batch, _channels, _epochs, _dropout, _name)
    return ui.boot(Form.history, Form.card, *fields, _one, _sweep) >> nu.ParallelAsync(
        nu.ReactEvery(_one.on_click(), lambda _: begin("one")),
        nu.ReactEvery(_sweep.on_click(), lambda _: begin("sweep")),
    )


_COLUMNS = [
    {"key": "run", "label": "Run", "cell": ui.PageLinkRef.slot(variant="inline")},
    {"key": "status", "label": "Status", "cell": ui.StatusPillRef, "width": 130},
    {"key": "lr", "label": "LR", "align": "end", "width": 80},
    {
        "key": "progress",
        "label": "Progress",
        "cell": ui.ProgressRef,
        "width": 140,
        "hide_below": 640,
    },
    {"key": "best", "label": "Best test", "align": "end", "width": 100},
]


class List(nu.Shape):
    """What ``run_list`` draws."""

    card = ui.CardRef.slot(title="Runs", subtitle="The newest first")


_table = List.card["runs"].to(
    ui.DataTableRef.slot(columns=_COLUMNS, row_key="id", density="compact", label="Runs")
)


def run_list() -> nu.Nu:
    """All runs, with how far each is."""
    rows = Rows(kv.atomic(runs().map(run_view).to_list()), [])
    # A look every other second shows how far they are.
    return ui.boot(List.card) >> nu.Reconcile(
        mnist().on_children_change(), nu.let(_table.set_rows, rows=rows), every=2.0
    )


BLOCKS = {
    "form": Spec("mnist.form", "0.1.0", form),
    "runs": Spec("mnist.run_list", "0.1.0", run_list),
}
