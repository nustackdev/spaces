"""What the Blocks are written with: how one is made a Spec, asks the math something, and draws the answer."""

from __future__ import annotations

import asyncio
from functools import wraps
from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec

from tiling_lab.lang import Wrong
from tiling_lab.state import Lab, lab_of


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["Stage", "answer", "block", "dial", "follow", "show_patch"]


def block(name: str, program: Callable[[Lab], nu.Nu]) -> Spec:
    """The Spec of a Block that is drawn from what a lab keeps. Its one arg is the id of the lab.

    Each step of ``program`` is a commit of its own, unless it says ``kv.atomic``.
    """
    return Spec(name, "0.1.0", lambda lab: kv.atomic_steps(program(lab_of(lab))))


# --- asking and drawing ---


def answer(fn: Callable[..., dict]) -> Callable[..., nu.Nu]:
    """A function that computes, as a term. It runs on a thread, as it may take a while.

    What it returns has ``ok`` and ``note`` too, a text for the person. When it raises, ``ok`` is
    false and ``note`` says why, so what is wrong with a tiling shows where it would be drawn.
    """

    @wraps(fn)
    async def ask(*args: object) -> dict:
        try:
            return {"ok": True, "note": "", **await asyncio.to_thread(fn, *args)}
        except Wrong as error:
            return {"ok": False, "note": str(error)}
        except Exception as error:
            return {"ok": False, "note": f"{type(error).__name__}: {error}"}

    return nu.host(ask, name=fn.__name__.strip("_"))


def follow(
    ask: Callable[..., nu.Nu],
    *refs: kv.Ref,
    draw: Callable[[nu.Ref], nu.Nu],
    note: ui.TextRef,
    image: ui.ImageRef | None = None,
) -> nu.Nu:
    """Draw what ``ask`` answers to the values of ``refs``, now and each time one of them changes.

    ``ask`` is made with :func:`answer`. The note goes into ``note``, the rest to ``draw``. An
    ``image`` is taken off the screen while there is no answer to draw.
    """
    shown, hidden = (image.display(), image.hide()) if image is not None else (nu.Noop(), nu.Noop())

    def show(said: nu.Ref) -> nu.Nu:
        return note.set(said["note"]) >> nu.IfDo(said["ok"], draw(said) >> shown, hidden)

    def read(given: nu.Ref) -> nu.Nu:
        return nu.let(show, said=ask(*(given[i] for i in range(len(refs)))))

    changes = nu.OnAny(*(ref.on_change() for ref in refs))
    return nu.Reconcile(changes, nu.let(read, given=nu.List.of(*refs).extract()))


# --- parts ---


def dial(slider: ui.SliderRef, kept: kv.FloatRef) -> nu.Nu:
    """A slider over a number that is kept, followed while it is dragged."""

    def both_ways(here: nu.Ref) -> nu.Nu:
        def drag(said: nu.Ref) -> nu.Nu:
            return here.set(nu.float(said["value"])) >> kept.set(here)

        # Not what was dragged here, as the hand is ahead of it.
        show = nu.IfDo(kept != here, here.set(kept) >> slider.set(here))
        return nu.ParallelAsync(
            nu.ReactLatest(slider.on_input(), drag), nu.Reconcile(kept.on_change(), show)
        )

    return nu.let(both_ways, here=None)


class Stage(ui.Column):
    """Where a patch is shown to drag and zoom."""


def show_patch(stage: ui.ColumnRef, html: nu.StrArg, height: int, title: str) -> nu.Nu:
    """Put a document of :func:`.pictures.viewer` on the stage."""
    # The frame is made with its first document, as one that starts empty can lose the next.
    frame = ui.HtmlRef.slot(height=height, title=title, bordered=False)
    return stage["patch"].to(frame).set_html(html)
