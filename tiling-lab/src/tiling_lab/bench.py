"""What is done with a lab, from any page: lay a tiling on the bench, keep an experiment, ask a question."""

from __future__ import annotations

import asyncio

import nu
import nustd.kv as kv
import nustd.time
import nustd.uuid
from nu.lang import UNSET, Unset

from . import edits, report
from .lang import parse
from .state import Lab


__all__ = ["ask", "keep", "lay", "lay_new", "undo"]


#: How many texts Undo can go back.
PAST = 40

_Fitting = nu.host(edits.fitting, name="Fitting")


@nu.host
def _Longer(past: list[str], text: str) -> list[str]:
    return [*past, text][-PAST:]


def lay(lab: Lab, text: nu.StrArg, steps: nu.IntArg | Unset = UNSET) -> nu.Nu:
    """Put a changed text on the bench. The one that was there goes to the past.

    It is grown as far as before, or ``steps``, or as far as it can be drawn.
    """
    bench = lab.bench

    def write(text: nu.Ref, steps: nu.Ref) -> nu.Nu:
        moved = bench.past.set(_Longer(bench.past, bench.text)) >> bench.text.set(text)
        return kv.atomic(nu.IfDo(bench.text != text, moved) >> bench.steps.set(steps))

    def fit(text: nu.Ref) -> nu.Nu:
        wanted = kv.atomic(bench.steps) if steps is UNSET else steps
        return nu.let(write, text=text, steps=_Fitting(text, wanted))

    return nu.let(fit, text=text)


def lay_new(lab: Lab, text: nu.StrArg, steps: nu.IntArg) -> nu.Nu:
    """Put another tiling on the bench, with none of its pieces picked."""
    bench = lab.bench
    return lay(lab, text, steps) >> kv.atomic(bench.tile.set("") >> bench.piece.set(0))


def undo(lab: Lab) -> nu.Nu:
    """Put the text before on the bench again."""
    bench, past = lab.bench, nu.List(lab.bench.past)

    def back(text: nu.Ref) -> nu.Nu:
        fits = _Fitting(text, bench.steps)
        return bench.text.set(text) >> bench.steps.set(fits) >> bench.past.set(past[:-1])

    return kv.atomic(nu.IfDo(past.len() > 0, nu.let(back, text=past[-1])))


@nu.host
async def _Facts(text: str, steps: int) -> dict:
    return await asyncio.to_thread(report.facts, text, steps)


@nu.host
def _Name(text: str) -> str:
    return parse(text).name


def keep(lab: Lab, text: nu.StrArg, steps: nu.IntArg, remark: nu.StrArg = "") -> nu.Nu:
    """Measure a tiling, and keep it as an experiment."""

    def write(id: nu.Ref, at: nu.Ref, facts: nu.Ref) -> nu.Nu:
        row = nu.Dict.of(
            name=_Name(text), text=text, steps=steps, saved=at, facts=facts, remark=remark
        )
        return kv.atomic(lab.experiments[id].set(row))

    return nu.let(
        write, id=nu.str(nustd.uuid.uuid4()), at=nustd.time.time(), facts=_Facts(text, steps)
    )


def ask(lab: Lab, question: nu.StrArg, test: nu.StrArg = "") -> nu.Nu:
    """Keep a question, with a test if it can be measured."""
    row = nu.Dict.of(ask=question, test=test, settled=False)
    return nu.let(lambda id: kv.atomic(lab.questions[id].set(row)), id=nu.str(nustd.uuid.uuid4()))
