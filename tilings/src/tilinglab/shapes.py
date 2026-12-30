"""What the space keeps. All of it sits on the workbench plane, so every plane can reach it by one id."""

from __future__ import annotations

import nu
import nuspace
from nustd import kv


class Experiment(nu.Shape):
    name = kv.StrRef.slot()
    text = kv.StrRef.slot()
    steps = kv.IntRef.slot()
    saved = kv.FloatRef.slot()
    facts = kv.StrRef.slot()  # json: what was measured when it was saved
    remark = kv.StrRef.slot()


class Question(nu.Shape):
    ask = kv.StrRef.slot()
    test = kv.StrRef.slot()  # over the facts of an experiment, may be empty
    settled = kv.BoolRef.slot()
    added = kv.FloatRef.slot()


class Desk(nu.Shape):
    """The workbench plane's state."""

    text = kv.StrRef.slot()  # the definition on the bench
    steps = kv.IntRef.slot()
    past = kv.PrimitiveListRef.slot()  # earlier texts, newest last
    tile = kv.StrRef.slot()  # whose rule is looked at
    piece = kv.IntRef.slot()
    experiments = kv.LogDictRef.slot(Experiment)
    questions = kv.LogDictRef.slot(Question)
    notes = kv.StrRef.slot()


class Seen(nu.Shape):
    """What an exploring plane shows, on that plane."""

    entry = kv.StrRef.slot()
    steps = kv.IntRef.slot()
    group = kv.StrRef.slot()
    u = kv.FloatRef.slot()
    v = kv.FloatRef.slot()
    stretch = kv.FloatRef.slot()
    lean = kv.FloatRef.slot()
    strokes = kv.PrimitiveListRef.slot()
    show = kv.StrRef.slot()
    ratio = kv.FloatRef.slot()
    wang = kv.StrRef.slot()
    order = kv.IntRef.slot()
    total = kv.FloatRef.slot()
    phason = kv.FloatRef.slot()
    left = kv.StrRef.slot()
    right = kv.StrRef.slot()


def desk(workbench: str):
    return nuspace.Cell.from_id(workbench).state(Desk)


def seen(plane: str):
    return nuspace.Cell.from_id(plane).state(Seen)
