"""The Page of a run: how it does, live, and what steers it."""

from __future__ import annotations

import math

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from .network import LAYERS
from .shown import Curves, Digits, Heatmaps, Summary, rate
from .state import Run, beside, run_view, sampled, start, stop


__all__ = ["BLOCKS"]


_run = state(Run, beside())


# --- summary ---


class Overview(nu.Shape):
    """What ``summary`` draws."""

    section = ui.PageSectionRef.slot()


_pill = Overview.section.actions["status"].to(ui.StatusPillRef)
_facts = Overview.section["facts"].to(ui.TextRef.slot(tone="muted"))
_progress = Overview.section["progress"].to(ui.ProgressRef)
_tiles = Overview.section["tiles"].to(ui.GridRef.slot(max_columns=6, min_cell_width=140, gap=3))


def _stat(key: str, label: str) -> ui.StatRef:
    return _tiles[key].to(ui.CardRef.slot(size="sm"))["stat"].to(ui.StatRef.slot(label=label))


_STATS = {
    "step": _stat("step", "Step"),
    "epoch": _stat("epoch", "Epoch"),
    "loss": _stat("loss", "Train loss"),
    "acc": _stat("acc", "Train accuracy"),
    "test": _stat("test", "Best test"),
    "speed": _stat("speed", "Steps a second"),
}


def summary() -> nu.Nu:
    """How the run was set up, how far it is and how well it does."""

    def draw(now: nu.Ref) -> nu.Nu:
        now = nu.Dict(now)
        return nu.Sequential(
            Overview.section.set_title(now["name"]),
            _pill.set(now["status"], tone=now["tone"]),
            _facts.set(now["facts"]),
            _progress.set(now["progress"], caption=now["caption"]),
            *(stat.set_value(now[key]) for key, stat in _STATS.items()),
            _STATS["test"].set_label(now["test_label"]),
        )

    change = nu.OnAny(_run.step.on_change(), _run.status.on_change(), beside().on_change())
    read = Summary(kv.atomic(run_view(beside())))
    # Nothing in State tells that its job was cut off, so it looks now and then.
    return ui.boot(Overview.section) >> nu.Reconcile(
        kv.atomic(change), nu.let(draw, now=read), every=3.0
    )


# --- controls ---


class Controls(nu.Shape):
    """What ``controls`` draws."""

    card = ui.CardRef.slot(
        title="Controls", subtitle="A new learning rate counts from the next few steps on"
    )


_line = Controls.card["line"].to(ui.RowRef.slot(gap=4, align="center", grow={"lr": 1}))
#: On a log scale: it holds the exponent.
_slider = _line["lr"].to(
    ui.SliderRef.slot(min=-4.5, max=-1.0, step=0.05, label="Learning rate", show_value=False)
)
_shown_lr = _line["shown"].to(ui.BadgeRef.slot(variant="info"))
_button = Controls.card.actions["button"].to(ui.ButtonRef.slot(label="Start", icon="play"))

_Exponent = nu.host(math.log10, name="Exponent")
_Rate = nu.host(rate, name="Rate")


def controls() -> nu.Nu:
    """The learning rate, and one button that starts, stops or resumes the run."""

    def show_lr(lr: nu.Ref) -> nu.Nu:
        return _slider.set(_Exponent(lr)) >> _shown_lr.set(nu.Str("lr ") + nu.Str(_Rate(lr)))

    def show_button(status: nu.Ref) -> nu.Nu:
        resume = _button.set("Resume", variant="primary", icon="play", disabled=False)
        looks = {
            "ready": _button.set("Start", variant="primary", icon="play", disabled=False),
            "stopped": resume,
            "down": resume,
            "stopping": _button.set("Stopping", variant="secondary", icon="square", disabled=True),
            "done": _button.set("Done", variant="ghost", icon="check", disabled=True),
        }
        running = _button.set("Stop", variant="secondary", icon="square", disabled=False)
        steers = _slider.set_disabled(nu.Str(status) == "done")
        return nu.SwitchDo(status, looks, default=running) >> steers

    status = nu.Str(kv.atomic(run_view(beside())["status"]))
    idle = nu.List(["ready", "stopped", "down"]).contains(status)
    picked = nu.let(
        lambda lr: kv.atomic(_run.lr.set(lr)), lr=nu.Round(nu.Pow(10.0, nu.float(_slider)), 7)
    )
    return ui.boot(Controls.card, _slider, _shown_lr, _button) >> nu.ParallelAsync(
        nu.Reconcile(kv.atomic(_run.lr.on_change()), nu.let(show_lr, lr=kv.atomic(_run.lr))),
        nu.Reconcile(
            kv.atomic(_run.status.on_change()), nu.let(show_button, status=status), every=3.0
        ),
        nu.ReactEvery(_slider.on_change(), lambda _: picked),
        nu.ReactEvery(_button.on_click(), lambda _: nu.IfDo(idle, start(beside()), stop(beside()))),
    )


# --- curves ---


#: The most points of a series in a chart, however long the run.
POINTS = 300


class Charts(nu.Shape):
    """What ``curves`` draws."""

    grid = ui.GridRef.slot(max_columns=3, min_cell_width=280, gap=4)


def _chart(key: str, title: str, chart: ui.LineChart) -> ui.LineChart:
    return Charts.grid[key].to(ui.CardRef.slot(title=title, size="sm"))["chart"].to(chart)


_BOTH = ["train", "test"]
_CHARTS = {
    "loss": _chart("loss", "Loss", ui.LineChart.slot(_BOTH, height=240, symbols=False)),
    "acc": _chart("acc", "Accuracy", ui.LineChart.slot(_BOTH, height=240, y_format="{value}%")),
    "lr": _chart(
        *("lr", "Learning rate"),
        ui.LineChart.slot(step=True, height=240, option={"yAxis": {"type": "log"}}),
    ),
}


def curves() -> nu.Nu:
    """Loss, accuracy and the learning rate by step."""

    def draw(series: nu.Ref) -> nu.Nu:
        return nu.Sequential(*(chart.set(nu.Dict(series)[k]) for k, chart in _CHARTS.items()))

    kept = (_run.loss, _run.test_loss, _run.acc, _run.test_acc, _run.lrs)
    read = kv.atomic(Curves(*(sampled(series, POINTS) for series in kept)))
    # At most once a second: what comes meanwhile is one more pass.
    return ui.boot(Charts.grid) >> nu.Reconcile(
        kv.atomic(_run.step.on_change()), nu.let(draw, series=read) >> nu.Delay(1.0)
    )


# --- test digits ---


class Digit(nu.Shape):
    """What ``test_digits`` draws."""

    card = ui.CardRef.slot(title="Test digits")


_grid = Digit.card["digits"].to(ui.GridRef.slot(max_columns=6, min_cell_width=120, gap=2))
_SMALL = {
    "grid": {"left": 0, "right": 0, "top": 2, "bottom": 14},
    "xAxis": {"axisLabel": {"fontSize": 9}},
    "yAxis": {"show": False, "max": 100},
    "animation": False,
}


def test_digits() -> nu.Nu:
    """Some digits of the test set, and what the model reads in them as it learns."""

    def digit(i: nu.Ref, one: nu.Dict) -> nu.Nu:
        card = _grid[i].to(ui.CardRef.slot(size="sm"))
        image = card["image"].to(ui.ImageRef.slot(width=84, height=84, fit="contain", radius="md"))
        verdict = card["verdict"].to(ui.BadgeRef.slot(size="sm"))
        bars = card["bars"].to(ui.BarChart.slot(height=64, tooltip=False, option=_SMALL))
        return (
            card.set_title(one["title"])
            >> image.set(one["src"], alt=one["title"])
            >> verdict.set(one["verdict"], variant=one["variant"])
            >> bars.set(one["bars"])
        )

    def draw(now: nu.Ref) -> nu.Nu:
        cards = nu.List(nu.Dict(now)["cards"])
        return Digit.card.set_subtitle(nu.Dict(now)["head"]) >> nu.ForRangeDo(
            0, cards.len(), lambda i: digit(i, nu.Dict(cards[i]))
        )

    read = kv.atomic(Digits(_run.digits.fallback([]), _run.answers.fallback([])))
    return ui.boot(Digit.card) >> nu.Reconcile(
        kv.atomic(_run.looked.on_change()), nu.let(draw, now=read)
    )


# --- layers ---


#: The most histograms along a heatmap, sampled over the whole run.
SHOTS = 48


class Layers(nu.Shape):
    """What ``layers`` draws."""

    column = ui.ColumnRef.slot(gap=4)


def _heatmaps(kind: str, title: str, subtitle: str) -> dict[str, ui.HeatmapChart]:
    card = Layers.column[kind].to(ui.CardRef.slot(title=title, subtitle=subtitle))
    grid = card["layers"].to(ui.GridRef.slot(max_columns=4, min_cell_width=200, gap=2))
    looks = {
        "xAxis": {"axisLabel": {"show": False}},
        "yAxis": {"axisLabel": {"interval": 7}},
        "series": [{"itemStyle": {"borderWidth": 0}}],
    }
    return {
        layer: grid[layer].to(
            ui.HeatmapChart.slot(
                title=layer, legend=False, height=180, x_label="step", option=looks
            )
        )
        for layer in LAYERS
    }


_HEATMAPS = {
    "weights": _heatmaps(
        "weights", "Weights over training", "How many there are of each size, on a log scale"
    ),
    "gradients": _heatmaps(
        "gradients", "Gradients over training", "The same for those of the last batch"
    ),
}


def layers() -> nu.Nu:
    """How the weights and the gradients of each layer spread out over training."""

    def draw(now: nu.Ref) -> nu.Nu:
        return nu.Sequential(
            *(
                chart.merge(nu.Dict(now)[kind][layer])
                for kind, charts in _HEATMAPS.items()
                for layer, chart in charts.items()
            )
        )

    read = kv.atomic(Heatmaps(sampled(_run.histograms, SHOTS)))
    return ui.boot(Layers.column) >> nu.Reconcile(
        kv.atomic(_run.looked.on_change()), nu.let(draw, now=read) >> nu.Delay(2.0)
    )


BLOCKS = {
    "summary": Spec("mnist.summary", "0.1.0", summary),
    "controls": Spec("mnist.controls", "0.1.0", controls),
    "curves": Spec("mnist.curves", "0.1.0", curves),
    "test-digits": Spec("mnist.test_digits", "0.1.0", test_digits),
    "layers": Spec("mnist.layers", "0.1.0", layers),
}
