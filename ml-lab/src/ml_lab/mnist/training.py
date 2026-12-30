"""``train``: the job of one run. It trains the model, and writes how it goes into the State of the run.

The loop is here in nu, and a step of it is torch, in :class:`~.trainer.Trainer`. Before each chunk
of steps it reads the learning rate and whether to stop, so a run is steered by writing its State.

It saves a checkpoint now and then. When it is cut off, by a crash or as the space is closed, it is
run again and goes on from there.
"""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.time
from nucell.spec import Spec
from nucell_std.state import state

from .held import Ask, Do
from .state import Run, beside
from .trainer import Trainer


__all__ = ["TRAIN", "train"]


#: Steps in a chunk. What is done less often is a multiple of it.
CHUNK = 25
LOOK_EVERY, SCORE_EVERY, SAVE_EVERY = 50, 200, 200

#: A run saves after each chunk until here, so one can see it go from guessing to reading.
EARLY = 100

#: How many test images are scored on the way, and at the end.
SOME, ALL = 2000, 10_000


_run = state(Run, beside())
_latest, _best = _run.models["latest"], _run.models["best"]
_trainer = nu.FabricRef(Trainer)


def _larger(a: nu.FloatArg, b: nu.FloatArg) -> nu.Float:
    return nu.Float(nu.List.of(a, b).iter().max())


def _keep(model: nu.Ref, blob: nu.Nu, step: nu.IntArg, acc: nu.FloatArg) -> nu.Nu:
    """Write a model. ``blob`` is made before the store is locked."""
    return nu.let(
        lambda blob: kv.atomic(model.blob.set(blob) >> model.acc.set(acc) >> model.step.set(step)),
        blob=blob,
    )


def _save(step: nu.IntArg) -> nu.Nu:
    tested = kv.atomic(_run.tested.fallback(-1.0))
    return _keep(_latest, Do(_trainer, "checkpoint", step), step, tested)


def _look(step: nu.IntArg) -> nu.Nu:
    """The weights and gradients, and what it reads in the test digits."""

    def write(histograms: nu.Ref, answers: nu.Ref) -> nu.Nu:
        return kv.atomic(
            _run.histograms.set_item(step, histograms)
            >> _run.answers.set(answers)
            >> _run.looked.set(step)
        )

    return nu.let(write, histograms=Do(_trainer, "histograms"), answers=Do(_trainer, "answers"))


def _score(step: nu.IntArg, images: int) -> nu.Nu:
    """Its loss and accuracy on that many test images, and its weights when it was never better."""

    def write(score: nu.Ref) -> nu.Nu:
        loss, acc = nu.Float(score["loss"]), nu.Float(score["acc"])
        scored = kv.atomic(
            _run.test_loss.set_item(step, loss)
            >> _run.test_acc.set_item(step, acc)
            >> _run.tested.set(acc)
            >> _run.best.set(_larger(_run.best.fallback(0.0), acc))
        )
        is_better = kv.atomic(acc > _best.acc.fallback(-1.0))
        return scored >> nu.IfDo(is_better, _keep(_best, Ask(_trainer, "weights"), step, acc))

    return nu.let(write, score=Do(_trainer, "evaluate", images))


def _chunk() -> nu.Nu:
    """Some steps at the learning rate of now, and what is due after them."""
    left = _run.total - _run.step
    steps = kv.atomic(nu.If(left < CHUNK, left, CHUNK))

    def write(now: nu.Ref, time: nu.Ref) -> nu.Nu:
        speed = nu.Int(now["steps"]) / _larger(nu.Float(time) - _run.beat, 1e-3)
        smooth = nu.If(_run.speed.exists(), _run.speed * 0.7 + speed * 0.3, speed)
        step = _run.step
        return kv.atomic(
            step.set(step + nu.Int(now["steps"]))
            >> _run.loss.set_item(step, now["loss"])
            >> _run.acc.set_item(step, now["acc"])
            >> _run.lrs.set_item(step, now["lr"])
            >> _run.now.set(now)
            >> _run.speed.set(smooth)
            >> _run.beat.set(time)
        )

    def after(step: nu.Ref) -> nu.Nu:
        step = nu.Int(step)
        return (
            nu.IfDo(step % LOOK_EVERY == 0, _look(step))
            >> nu.IfDo(step % SCORE_EVERY == 0, _score(step, SOME))
            >> nu.IfDo(nu.Or(step % SAVE_EVERY == 0, step <= EARLY), _save(step))
        )

    taken = nu.let(
        lambda now: nu.let(lambda time: write(now, time), time=nustd.time.time()),
        now=Do(_trainer, "train", steps, kv.atomic(_run.lr)),
    )
    return taken >> nu.let(after, step=kv.atomic(_run.step))


def _begin() -> nu.Nu:
    """Go on from the last checkpoint, or take a first look at a model that knows nothing yet."""

    def write(info: nu.Ref, step: nu.Ref, digits: nu.Ref) -> nu.Nu:
        ready = kv.atomic(
            _run.info.set(info)
            >> _run.total.set(info["total"])
            >> _run.step.set(step)
            >> _run.digits.set(digits)
            >> _run.beat.set(nustd.time.time())
            >> nu.IfDo(_run.stop.fallback(False).not_(), _run.status.set("training"))
        )
        return ready >> nu.IfDo(nu.Int(step) == 0, _look(0) >> _save(0))

    return nu.let(
        write,
        info=Ask(_trainer, "info"),
        step=Do(_trainer, "restore", kv.atomic(_latest.blob.fallback(b""))),
        digits=Ask(_trainer, "digits"),
    )


def _end() -> nu.Nu:
    """Save it. With all steps taken, score it on the whole test set."""
    step = kv.atomic(_run.step)
    final = _score(step, ALL) >> kv.atomic(
        _run.final.set(_run.tested) >> _latest.acc.set(_run.tested) >> _run.status.set("done")
    )
    is_over = kv.atomic(_run.step >= _run.total)
    return _save(step) >> nu.IfDo(is_over, final, kv.atomic(_run.status.set("stopped")))


def train() -> nu.Nu:
    """Train until all steps are taken, somebody stops it, or its Page is taken out of the space."""
    at_rest = kv.atomic(nu.List(["stopped", "done"]).contains(_run.status))
    goes_on = kv.atomic(
        nu.And(
            _run.step < _run.total,
            _run.stop.fallback(False).not_(),
            beside().path().is_null().not_(),
        )
    )
    training = nu.Bind(
        Trainer,
        kwargs=kv.atomic(_run.settings),
        body=_begin() >> nu.WhileDo(goes_on, _chunk()) >> _end(),
    )
    return nu.IfDo(nu.Not(at_rest), training)


TRAIN = Spec("mnist.train", "0.1.0", train)
