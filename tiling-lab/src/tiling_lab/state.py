"""What a lab keeps, and how its Blocks find it.

All of it is in the State of one Cell, the page of the lab. Its Blocks have the id of that Cell in
their args, so they find the same bench and the same experiments wherever their page is moved.
"""

from __future__ import annotations

import nu
import nustd.kv as kv
from nucell_std.state import state


__all__ = ["Bench", "Experiment", "Lab", "Question", "lab_of", "page_url"]


class Bench(nu.Shape):
    """The tiling that is worked on."""

    #: Its text, always one that reads.
    text = kv.StrRef.slot()
    #: How far it is grown.
    steps = kv.IntRef.slot()
    #: The texts before, newest last.
    past = kv.PrimitiveListRef.slot()
    #: The tile whose rule is looked at, ``""`` for the first, and the piece of it, 0 for none.
    tile = kv.StrRef.slot()
    piece = kv.IntRef.slot()


class Experiment(nu.Shape):
    """A tiling, with what was measured when it was kept."""

    name = kv.StrRef.slot()
    text = kv.StrRef.slot()
    steps = kv.IntRef.slot()
    saved = kv.FloatRef.slot()
    #: By the names of :data:`.evidence.FACTS`.
    facts = kv.ObjectRef.slot()
    remark = kv.StrRef.slot()


class Question(nu.Shape):
    """An open question."""

    ask = kv.StrRef.slot()
    #: Over the facts of an experiment, see :mod:`.evidence`. ``""`` for none.
    test = kv.StrRef.slot()
    settled = kv.BoolRef.slot()


class Symmetry(nu.Shape):
    """What the page of the wallpaper groups shows."""

    group = kv.StrRef.slot()
    #: The point, as a part of the lattice cell.
    u = kv.FloatRef.slot()
    v = kv.FloatRef.slot()
    #: The lattice, where the group leaves it free.
    stretch = kv.FloatRef.slot()
    lean = kv.FloatRef.slot()
    #: Which of ``tiles``, ``motif`` and ``symmetry`` are drawn.
    show = kv.PrimitiveListRef.slot()
    #: The motif, as the board gives it. Nothing for a leaf.
    motif = kv.PrimitiveListRef.slot()


class Substitution(nu.Shape):
    """What the page of the known substitutions shows."""

    #: A key of the atlas.
    key = kv.StrRef.slot()
    steps = kv.IntRef.slot()


class Aperiodic(nu.Shape):
    """What the page of the aperiodic sets shows."""

    #: The balance of the two edges of the spectre, from 0 to 90.
    angle = kv.FloatRef.slot()
    #: The set of Wang tiles, by its key.
    wang = kv.StrRef.slot()


class Projection(nu.Shape):
    """What the page of the multigrids shows."""

    #: Families of lines, the sum of their offsets, and the phason.
    order = kv.IntRef.slot()
    total = kv.FloatRef.slot()
    phason = kv.FloatRef.slot()
    #: What is compared: keys of the atlas, or ``bench``.
    left = kv.StrRef.slot()
    right = kv.StrRef.slot()


class Lab(nu.Shape):
    """All that a lab keeps."""

    bench = kv.ShapeRef.slot(Bench)
    #: By an id, oldest first.
    experiments = kv.LogDictRef.slot(Experiment)
    questions = kv.LogDictRef.slot(Question)
    #: Markdown.
    notes = kv.StrRef.slot()

    symmetry = kv.ShapeRef.slot(Symmetry)
    substitution = kv.ShapeRef.slot(Substitution)
    aperiodic = kv.ShapeRef.slot(Aperiodic)
    projection = kv.ShapeRef.slot(Projection)

    #: The ids of its pages, by name.
    pages = kv.DictRef.slot(str)


def lab_of(page: nu.StrArg) -> Lab:
    """What the lab with this page keeps."""
    return state(Lab, page)


def page_url(lab: Lab, name: str) -> nu.Str:
    """Where a page of the lab opens."""
    return nu.Str("/id/") + lab.pages[name]
