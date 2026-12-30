"""The Page ``read-digits``: draw a digit, and the model of a run reads it."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from .held import Ask, Do
from .ink import BLANK, image_url, pixels_of, sample
from .reader import Reader
from .shown import Answer, Choices
from .state import Run, mnist, run_view, runs


__all__ = ["BLOCKS"]


HELP = """\
### Read a digit

Pick a run and one of its models, then draw a digit. It is read after every stroke, and again as a run that still trains saves a newer model. Until you pick a run, this is the newest one.
"""

DRAWN = "What the model is given: the ink cropped, scaled and centered in 28x28, as MNIST was made."
AS_IS = "What the model is given: a digit of the MNIST test set, as it is."


class Asked(nu.Shape):
    """What is to be read, and with what. In a store of this window, that lives as long as the Block."""

    run = kv.StrRef.slot()
    #: Whether somebody picked the run. Else it is the newest.
    chosen = kv.BoolRef.slot()
    #: ``latest`` or ``best``.
    which = kv.StrRef.slot()
    pixels = kv.ObjectRef.slot()
    #: The digit that it is, -1 for one drawn by hand.
    label = kv.IntRef.slot()
    #: One up with each thing to read.
    nr = kv.IntRef.slot()


class View(nu.Shape):
    """What it draws."""

    page = ui.ColumnRef.slot(gap=4)


_help = View.page["help"].to(ui.MarkdownRef.slot(value=HELP))
_picks = View.page["picks"].to(ui.GridRef.slot(cols=2, stack_below=640, gap=4))
_work = View.page["work"].to(ui.GridRef.slot(cols="1fr 1fr", stack_below=800, gap=4))

_run = (
    _picks[0, 0]
    .to(ui.Field.slot(label="Run"))
    .control.to(ui.SelectRef.slot(placeholder="No runs yet", searchable=True))
)
_which = (
    _picks[0, 1]
    .to(ui.Field.slot(label="Model"))
    .control.to(
        ui.RadioGroupRef.slot(
            options=[{"value": "latest", "label": "Latest"}, {"value": "best", "label": "Best"}],
            value="latest",
            orientation="horizontal",
        )
    )
)

_pad = _work[0, 0].to(ui.CardRef.slot(title="Draw", subtitle="Read after every stroke"))
_board = _pad["board"].to(
    ui.SketchBoardRef.slot(
        width=280,
        tools=["pen"],
        controls=["clear"],
        defaults={"size": 0.07},
        label="Draw a digit, 0 to 9",
    )
)
_buttons = _pad["buttons"].to(ui.RowRef.slot(gap=2, wrap=True))
_sample = _buttons["sample"].to(
    ui.ButtonRef.slot(label="Draw one for me", variant="secondary", size="sm", icon="pencil")
)
_test = _buttons["test"].to(
    ui.ButtonRef.slot(label="Try a test digit", variant="secondary", size="sm", icon="refresh-cw")
)

_answer = _work[0, 1].to(ui.CardRef.slot(title="Read"))
_digit = _answer["digit"].to(ui.StatRef.slot(label="It reads"))
_bars = _answer["bars"].to(
    ui.BarChart.slot(
        height=180,
        tooltip=False,
        option={
            "grid": {"left": 0, "right": 0, "top": 8, "bottom": 18},
            "yAxis": {"show": False, "max": 100},
            "animation": False,
        },
    )
)
_model = _answer["model"].to(ui.TextRef.slot(tone="muted", size="sm"))
_image = _answer["image"].to(ui.ImageRef.slot(width=112, height=112, radius="md"))
_caption = _answer.footer["caption"].to(ui.TextRef.slot(tone="muted", size="sm"))

_PixelsOf = nu.host(pixels_of, name="PixelsOf")
_ImageUrl = nu.host(image_url, name="ImageUrl")
_Sample = nu.host(sample, name="Sample")

_reader = nu.FabricRef(Reader)


def _ask(pixels: nu.Nu, label: nu.IntArg) -> nu.Nu:
    """Have this image read."""
    return nu.let(
        lambda pixels: kv.atomic(
            Asked.pixels.set(pixels) >> Asked.label.set(label) >> Asked.nr.set(Asked.nr + 1)
        ),
        pixels=pixels,
    )


def _show(answer: nu.Ref) -> nu.Nu:
    """Draw an :data:`~.shown.Answer`."""
    answer = nu.Dict(answer)
    return (
        _digit.set(answer["digit"], label=answer["label"])
        >> _bars.set(answer["bars"])
        >> _model.set(answer["line"])
    )


def _read_with(picked: nu.Ref) -> nu.Nu:
    """Read what is asked with this model of this run, and again when either is another."""
    id, which = nu.Str(nu.Tuple(picked)[0]), nu.Str(nu.Tuple(picked)[1])
    model = state(Run, id).models[which]

    def read(saved: nu.Ref) -> nu.Nu:
        saved = nu.Dict(saved)
        key = id + "/" + which + "/" + nu.str(saved["step"])
        # The bytes leave the store only for a model that the reader doesn't have.
        load = nu.IfDo(
            nu.Not(Ask(_reader, "has", key)), Do(_reader, "load", key, kv.atomic(model.blob))
        )
        there = kv.atomic(nu.And(nu.Int(saved["step"]) >= 0, Asked.pixels != BLANK))
        answer = nu.If(there, Ask(_reader, "read", key, kv.atomic(Asked.pixels)), {})
        shown = Answer(answer, kv.atomic(Asked.label), which, saved)
        return nu.IfDo(there, load) >> nu.let(_show, answer=shown)

    saved = nu.Dict.of(step=model.step.fallback(-1), acc=model.acc.fallback(-1.0))
    change = nu.OnAny(kv.atomic(model.step.on_change()), kv.atomic(Asked.nr.on_change()))
    return nu.Reconcile(change, nu.let(read, saved=kv.atomic(saved)))


def drawing() -> nu.Nu:
    """A pad to draw on, and what the model of a run reads there."""

    def offer(choices: nu.Ref) -> nu.Nu:
        newest = nu.Str(nu.Dict(choices)["newest"])
        follows = kv.atomic(nu.And(Asked.chosen.not_(), newest != Asked.run))
        picked = _run.set(newest) >> kv.atomic(Asked.run.set(newest))
        return _run.set_options(nu.Dict(choices)["options"]) >> nu.IfDo(follows, picked)

    def choose() -> nu.Nu:
        return nu.let(
            lambda id: kv.atomic(Asked.run.set(id) >> Asked.chosen.set(True)), id=nu.Str(_run)
        )

    def show_image() -> nu.Nu:
        caption = kv.atomic(nu.If(Asked.label < 0, DRAWN, AS_IS))
        return _image.set(_ImageUrl(kv.atomic(Asked.pixels))) >> _caption.set(caption)

    drawn = nu.let(lambda drawing: _ask(_PixelsOf(drawing), -1), drawing=_board)
    sampled = nu.let(
        lambda drawing: _board.set(drawing) >> _ask(_PixelsOf(drawing), -1), drawing=_Sample()
    )
    tested = nu.let(
        lambda digit: _board.clear() >> _ask(nu.Dict(digit)["pixels"], nu.Dict(digit)["label"]),
        digit=Ask(_reader, "test_digit"),
    )
    choices = Choices(kv.atomic(runs().map(run_view).to_list()))
    picked = kv.atomic(nu.If(Asked.run == "", None, nu.Tuple.of(Asked.run, Asked.which)))
    others = nu.OnAny(kv.atomic(Asked.run.on_change()), kv.atomic(Asked.which.on_change()))

    first = kv.atomic(
        Asked.run.set("")
        >> Asked.chosen.set(False)
        >> Asked.which.set("latest")
        >> Asked.pixels.set(BLANK)
        >> Asked.label.set(-1)
        >> Asked.nr.set(0)
    )
    shown = Answer({}, -1, "latest", {"step": -1, "acc": -1.0})
    empty = nu.let(_show, answer=shown)
    live = nu.ParallelAsync(
        nu.Reconcile(mnist().on_children_change(), nu.let(offer, choices=choices), every=3.0),
        nu.ReactEvery(_run.on_change(), lambda _: choose()),
        nu.ReactEvery(
            _which.on_change(),
            lambda _: nu.let(lambda which: kv.atomic(Asked.which.set(which)), which=nu.Str(_which)),
        ),
        nu.ReactEvery(_board.on_change(), lambda _: drawn),
        nu.ReactEvery(_sample.on_click(), lambda _: sampled),
        nu.ReactEvery(_test.on_click(), lambda _: tested),
        nu.Reconcile(kv.atomic(Asked.nr.on_change()), show_image()),
        nu.ReconcileLatest(picked, others, _read_with),
    )
    return nu.With(
        kv.memory_navigator(tags=(Asked,)),
        nu.Bind(Reader),
        body=ui.boot(View.page, _help, _run, _which, _sample, _test, _board)
        >> first
        >> empty
        >> live,
    )


BLOCKS = {"drawing": Spec("mnist.drawing", "0.1.0", drawing)}
