"""What a design studio keeps, and how its Blocks and jobs find it.

All is in the State of one Cell, the Page with the class :data:`STUDIO`. Everything inside that
Page finds it with :func:`in_studio`, however deep it sits.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell.cell import Cell
from nucell.errors import Missing
from nucell.run import Here
from nucell_std.state import state


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["STUDIO", "Release", "Studio", "in_studio", "live", "studio_page"]


#: The class of the Page that keeps a :class:`Studio`.
STUDIO = "design-studio"


class Studio(nu.Shape):
    """What the Page of a studio keeps."""

    #: Every token by its key, see :mod:`.design.tokens`.
    tokens = kv.PrimitiveDictRef.slot()
    #: The edits, oldest first: ``{at, who, what, changes: {key: [old, new]}}``.
    history = kv.PrimitiveListRef.slot()
    #: The theme of the drawings: ``auto``, ``dusk`` or ``dawn``.
    theme = kv.StrRef.slot()
    #: The proposals that wait, oldest first: ``{id, who, role, title, why, changes, at}``.
    proposals = kv.PrimitiveListRef.slot()
    #: Those that are decided, oldest first, each with its ``verdict``.
    decided = kv.PrimitiveListRef.slot()
    #: The id of the proposal that is open, ``""`` for the oldest.
    picked = kv.StrRef.slot()
    #: How many proposals have come so far.
    arrived = kv.IntRef.slot()
    #: Seconds between two proposals.
    pace = kv.FloatRef.slot()
    #: Whether no new ones come.
    paused = kv.BoolRef.slot()
    #: The releases that are done, oldest first: ``{page, version, at, files, bytes, tokens}``.
    releases = kv.PrimitiveListRef.slot()


class Release(nu.Shape):
    """What the Page of a release keeps."""

    #: The id of the Page of its studio.
    studio = kv.StrRef.slot()
    version = kv.StrRef.slot()
    #: The tokens as they were when it was cut.
    tokens = kv.PrimitiveDictRef.slot()
    #: The files that are drawn, in order: ``{name, kind, blob, bytes, ms}``.
    files = kv.PrimitiveListRef.slot()
    #: What is being drawn, ``""`` for nothing.
    current = kv.StrRef.slot()
    #: When the job began and was done. Not there until it was.
    started = kv.FloatRef.slot()
    finished = kv.FloatRef.slot()


def studio_page() -> Cell:
    """The Page of the studio that this Cell is in. None when it is in no studio."""
    above = Cell.from_id(Here.cell).ancestors()
    return above.filter(lambda cell: cell.cls.fallback([]).contains(STUDIO)).first()


def in_studio(program: Callable[[Studio], nu.Nu]) -> nu.Nu:
    """The program of a Block or a job in a studio, given what that studio keeps.

    Each step of it is a commit of its own, unless it says ``kv.atomic``.

    Raises:
        Missing: The Cell is in no studio.
    """
    page, told = studio_page(), "this belongs on a Page of a Design studio"
    found = kv.atomic(nu.Require(page.exists(), page, told, exc_cls=Missing))
    return kv.atomic_steps(nu.let(lambda id: program(state(Studio, id)), id=found))


def live(draw: Callable[[nu.Ref], nu.Nu], read: nu.Nu, *watched: kv.Ref) -> nu.Nu:
    """``draw`` what ``read`` yields, now and each time one of ``watched`` changes. It never ends by itself."""
    changes = nu.OnAny(*(ref.on_change() for ref in watched))
    return nu.Reconcile(changes, nu.let(lambda seen: draw(seen), seen=read))
