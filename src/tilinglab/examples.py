"""What a new bench starts with: a few experiments, questions and notes. Every number is computed when they are put there."""

from __future__ import annotations

import json
import time
import uuid

import nu
import nuspace

from . import atlas, measure
from .dissect import alike, dissections, edge_to_edge
from .lang import parse, with_name, with_rule
from .patch import grow
from .shapes import desk

NOTES = """\
These first experiments, questions and notes were put here when the space was built, to show how the parts connect. Every number in them was computed by the space. Delete what you do not want.

**Found while building**

- The 1, 2, √5 triangle inflated by √5 has exactly two dissections. One is the pinwheel, with 4 new directions at each step after the second. The other keeps to 4 directions for good. They differ in how two of the small triangles share a rectangle.
- The two Robinson triangles inflated by φ have 256 labelled sets of rules. 16 of them stay edge to edge for seven steps. They fall into 4 groups, with 7, 11, 15 and 15 kinds of corner. The 7 is Penrose's kites and darts.
- The factor (1+√13)/2 is not Pisot. As a plain product its neighbour pairs still close up, so local complexity is finite. Reverse one row of the rule and they had not closed by 2,000.

**To try**

- Lay the chair on the bench, pick a piece, and press *Turn in place*.
- Set the sphinx to `inflate 3` and look for every way to cut it. There are 4, the count in OEIS A279887.
"""

QUESTIONS = [
    ("Does an inflation that is not Pisot always spoil finite local complexity?", "if degree > 1 and not pisot then not finite"),
    ("Is local complexity finite whenever the inflation is Pisot?", "if pisot then finite"),
    ("Four tilings by Robinson triangles stay edge to edge. Which of them are locally equivalent?", ""),
    ("Pisot substitution conjecture: does an irreducible, unimodular Pisot rule always give pure point spectrum?", ""),
]


def experiments():
    d = parse(atlas.PINWHEEL)
    twin = max(dissections(d, "T").ways, key=lambda w: sum(k.flip for k in w))
    tri = parse("inflate phi\ntile A: 0, phi, phi*e(36)\ntile O: 0, phi, e(36)\n")
    text11 = ""
    for rules, _ in alike(tri, edge_to_edge(tri, 50).found):
        text = tri.text
        for t, kids in rules.items():
            text = with_rule(text, t, kids)
        if measure.stars(grow(parse(text), 7))["kinds"] == 11:
            text11 = with_name(text, "Robinson triangles, 11 corners")
    return [
        (atlas.PENROSE_KD, 7, "The reference: seven corners, tenfold."),
        (text11, 8, "Same tiles and factor as Penrose, other labels."),
        (atlas.PINWHEEL, 5, "Four new directions at each step after the second."),
        (with_name(with_rule(atlas.PINWHEEL, "T", twin), "Pinwheel's twin"), 5, "The only other dissection. It never turns."),
        (atlas.PLAIN, 4, "Not Pisot, and still it settles."),
        (atlas.SHEARED, 4, "One row reversed, and it does not."),
        (atlas.BEE, 13, "Not Pisot either."),
        (atlas.CHAIR, 5, ""),
    ]


def put(space: str, workbench: str) -> None:
    """Fill an empty bench. One that has experiments or questions is left as it is."""
    from .build import read, run

    d = desk(workbench)
    run(space, nuspace.atomic(d.experiments.init({}) >> d.questions.init({})))
    if read(space, d.experiments.len() + d.questions.len()):
        return
    now, new = time.time(), lambda: str(uuid.uuid4())
    writes = []
    for i, (text, steps, remark) in enumerate(experiments()):
        e = parse(text)
        facts = json.dumps(measure.facts(e, grow(e, steps)))
        writes.append(d.experiments[new()].set({"name": e.name, "text": text, "steps": steps, "saved": now + i, "facts": facts, "remark": remark}))
    for i, (ask, test) in enumerate(QUESTIONS):
        writes.append(d.questions[new()].set({"ask": ask, "test": test, "settled": False, "added": now + i}))
    writes += [d.notes.set(NOTES), d.text.set(atlas.PENROSE_KD), d.steps.set(7)]
    run(space, nuspace.atomic(nu.Sequential(*writes)))


def remeasure(space: str, workbench: str, say=print) -> None:
    """Measure every kept experiment again. Only the measurements change."""
    from .build import read, run

    d = desk(workbench)
    run(space, nuspace.atomic(d.experiments.init({})))
    for key, e in read(space, d.experiments.extract()).items():
        t = parse(e["text"])
        facts = json.dumps(measure.facts(t, grow(t, e["steps"])))
        run(space, nuspace.atomic(d.experiments[key].facts.set(facts)))
        say("measured", e["name"])
