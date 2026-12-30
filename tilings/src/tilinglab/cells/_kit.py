"""What the cells share: reading an answer, putting a tiling on the bench, saying what went wrong."""

from __future__ import annotations

import nu
import nuspace
from nuspace.web.ops.urls import url
from nustd import ui

from .. import atlas, lab
from ..shapes import desk, seen

START = atlas.CHAIR
STEPS = 5


def of(answer, key):
    return nu.Dict(answer)[key]


def text(answer, key):
    return nu.Str(of(answer, key))


def bench(workbench):
    """(the bench's state, its text, its steps), with what an untouched bench shows."""
    d = desk(workbench)
    return d, d.text.fallback(START), d.steps.fallback(STEPS)


def put(d, new, steps=None):
    """Lay a definition on the bench. The one that was there goes to the past, where Undo finds it."""

    def write(new):
        old = d.text.fallback(START)
        keep = d.past.set(lab.pushed(nu.Object(d.past).fallback([]), old))
        body = nu.IfDo(nu.Str(new) != old, keep >> d.text.set(new))
        if steps is not None:
            body = body >> d.steps.set(steps) >> d.tile.set("") >> d.piece.set(0)
        return nuspace.atomic(body)

    return nu.let(write, new=new)


def shown(answer, note, good):
    """``good`` when the answer is one, else its error in ``note``."""
    said = text(answer, "error")
    return nu.IfDo(said == "", note.set("") >> good, note.set(said))


class Stage(ui.Column):
    """Where a canvas goes. Its frame is made with its document: a frame that starts empty can lose the next one."""


def frame(stage, html, height, title="A tiling"):
    return stage["canvas"].to(ui.HtmlRef.slot(height=height, title=title, bordered=False)).set_html(html)


def link(plane):
    return url(plane)


__all__ = ["START", "Stage", "frame", "STEPS", "atlas", "bench", "desk", "lab", "link", "nu", "nuspace", "of", "put", "seen", "shown", "text", "ui"]
