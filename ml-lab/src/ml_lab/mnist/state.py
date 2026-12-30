"""What a run keeps, and how the programs around it find, start and stop it.

A run is a Page, and all about it is in the State of that Page. The Cell in it that trains
writes it, and every Block reads it there::

    mnist                   the Page of the model
    ├── new-run, compare-runs, read-digits
    └── run-1-adam-1e-3     a run: its Page, and what it keeps
        ├── summary, ...    Blocks
        └── train           the job

The metrics are kh57 series by step: a chart samples some hundred points of one, at the same
cost however long the run. The models are bytes. They go from the job to the store and from there
to a reader, never to a browser.
"""

from __future__ import annotations

import nu
import nustd.kv as kv
from nucell.cell import Cell, Cells
from nucell.run import Here, Runs
from nucell_std.state import state
from nucell_std.sys import ctl


__all__ = [
    "MNIST",
    "RUN",
    "Model",
    "Run",
    "beside",
    "mnist",
    "run_view",
    "runs",
    "sampled",
    "start",
    "stop",
]


#: In the class of the Page of the model, and of the Page of each run.
MNIST, RUN = "mnist", "mnist-run"


class Model(nu.Shape):
    """A model that a run keeps."""

    blob = kv.BytesRef.slot()
    #: The step it was taken at, and its test accuracy then, -1 for none yet.
    step = kv.IntRef.slot()
    acc = kv.FloatRef.slot()


class Run(nu.Shape):
    """What a run keeps."""

    #: What it was made with, by the names :class:`~.trainer.Trainer` takes.
    settings = kv.ObjectRef.slot()
    #: The learning rate now. The job reads it before each chunk of steps.
    lr = kv.FloatRef.slot()
    #: ``ready``, ``starting``, ``training``, ``stopping``, ``stopped`` or ``done``.
    status = kv.StrRef.slot()
    #: Somebody wants it to stop.
    stop = kv.BoolRef.slot()

    #: Device, parameters, and steps in an epoch.
    info = kv.ObjectRef.slot()
    step = kv.IntRef.slot()
    total = kv.IntRef.slot()
    #: When the last chunk ended, and the steps a second since.
    beat = kv.FloatRef.slot()
    speed = kv.FloatRef.slot()

    #: The metrics of the last chunk. The test accuracy: the last, the best, and of the whole test set at the end.
    now = kv.ObjectRef.slot()
    tested = kv.FloatRef.slot()
    best = kv.FloatRef.slot()
    final = kv.FloatRef.slot()

    #: By step.
    loss = kv.Kh57Ref.slot(float)
    acc = kv.Kh57Ref.slot(float)
    test_loss = kv.Kh57Ref.slot(float)
    test_acc = kv.Kh57Ref.slot(float)
    lrs = kv.Kh57Ref.slot(float)
    #: Weights and gradients by layer, binned.
    histograms = kv.Kh57Ref.slot(object)

    #: Some test digits, what the model reads in each, and the step it last did.
    digits = kv.ObjectRef.slot()
    answers = kv.ObjectRef.slot()
    looked = kv.IntRef.slot()

    #: ``latest``, all that it needs to go on from, and ``best``, the weights with the best score.
    models = kv.DictRef.slot(Model)


# --- finding them ---


def beside() -> Cell:
    """The Page that this Block or job is on."""
    return Cell.from_id(Here.cell).parent()


def mnist() -> Cell:
    """The Page of the model that this Block is in."""
    return Cell.from_id(Here.cell).ancestors().filter(lambda cell: cell.cls.contains(MNIST)).first()


def runs() -> Cells:
    """All runs of the model, oldest first."""
    return mnist().children().filter(lambda cell: cell.cls.contains(RUN))


def _job(run: Cell) -> Cell:
    return run.children().filter(lambda cell: cell.spec == "ml_lab.mnist.train").first()


# --- starting and stopping ---


def start(run: nu.StrArg) -> nu.Nu:
    """Have a run train: from the start, or on from where it was stopped."""
    kept = state(Run, run)
    # ``wake``, as the job may still be ending from the last stop.
    woken = ctl.wake(_job(Cell.from_id(run)))
    return kv.atomic(kept.stop.set(False) >> kept.status.set("starting") >> woken)


def stop(run: nu.StrArg) -> nu.Nu:
    """Have a run save itself and end, after the steps it is at."""
    kept = state(Run, run)
    return kv.atomic(kept.stop.set(True) >> kept.status.set("stopping"))


# --- reading ---


def _status(run: Cell) -> nu.Str:
    """What the run says it does, or ``waiting`` or ``down`` when its job doesn't."""
    said = state(Run, run).status.fallback("ready")
    at_rest = nu.List(["ready", "stopped", "done"]).contains(said)
    job = ctl.status(_job(run)).fallback("")
    return nu.Str(
        nu.If(at_rest, said, nu.Switch(job, {"running": said, "waiting": "waiting"}, "down"))
    )


def run_view(run: Cell) -> nu.Dict:
    """All that is said of a run in words and numbers, for :mod:`.shown`. Needs a bracket."""
    kept = state(Run, run)
    models = {
        name: nu.Dict.of(
            step=kept.models[name].step.fallback(-1), acc=kept.models[name].acc.fallback(-1.0)
        )
        for name in ("latest", "best")
    }
    return nu.Dict.of(
        id=run.id,
        name=run.name,
        status=_status(run),
        error=Runs.by_cell(_job(run)).last().error.fallback(""),
        settings=kept.settings,
        lr=kept.lr,
        info=kept.info.fallback({}),
        step=kept.step.fallback(0),
        total=kept.total.fallback(0),
        speed=kept.speed.fallback(0.0),
        now=kept.now.fallback({}),
        best=kept.best.fallback(-1.0),
        final=kept.final.fallback(-1.0),
        models=nu.Dict.of(**models),
    )


def sampled(series: kv.Kh57Ref, most: int) -> nu.Nu:
    """Up to ``most`` points of a series, ``[]`` before its first one. Needs a bracket."""
    return nu.If(series.exists(), series.sample(most), [])
