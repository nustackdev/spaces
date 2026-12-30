"""Lay the tilings planes out in a space: ``tilings-space PATH``.

Makes PATH a space when it is not one yet, then adds the six planes and their cells. On a space that has
them it adds what is missing and brings the programs up to date. It works on a space that is running or not.

What it leaves alone: the space's Home, every plane that is not one of these, and what the cells keep
(experiments, questions, notes, what is on the bench). It knows its own planes by the cells on them, so
renaming or moving one is fine, and a plane of yours that happens to be called ``workbench`` is never touched.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import nu
import nuspace
from nuspace.errors import Missing
from nuspace.ops.node import free_name
from nuspace.shapes import ROOT, Space
from nuspace.space import local
from nuverse.plane import BoardPlane
from nuverse.plane.arrangement.layout import LayoutState

from .plan import PLANES, Plan

OURS = re.compile(r"^from tilinglab\.cells import (\w+)", re.M)


class Out(nu.Shape):
    v = nu.ObjectRef.slot()
    ids = nu.DictRef.slot(str)


def run(space: str, term):
    """Run ``term`` with the stores of ``space`` open. What it set Out.v to, or None."""
    got: dict = {}
    nu.run_in_loop(local.open(space, body=term), nu.Context().bind(dict, got, Out))
    return got.get("v")


def read(space: str, query):
    return run(space, Out.v.set(nuspace.atomic(query)))


def ready(space: str) -> bool:
    """Make ``space`` a space if it is not one. True when it was made now."""
    try:
        read(space, nu.Literal(1))
        return False
    except Missing:
        nu.run_in_loop(local.init(space))
        return True


@dataclass
class Found:
    """A plane of ours in the space: its id, and the cell for each module on it."""

    id: str
    cells: dict[str, tuple[str, str]] = field(default_factory=dict)  # module -> (id, program)


def find(space: str) -> dict[str, Found]:
    """The planes of ours that are there, by their key in the plan."""

    def row(i):
        node = Space.nodes[nu.Str(i)]
        return nu.Dict.of(id=i, kind=node.kind, prog=nu.str(node.prog), system=node.system.fallback(False))

    marks = {p.mark: key for key, p in PLANES.items()}
    out: dict[str, Found] = {}
    level = [ROOT]
    while level:
        ask = nu.List.of(*(nuspace.plane.children(i).iter().map(row).to_list() for i in level))
        below = []
        for plane, kids in zip(level, read(space, ask)):
            cells = {}
            for k in kids:
                if k["system"]:
                    continue
                if k["kind"] == "plane":
                    below.append(k["id"])
                elif m := OURS.search(k["prog"]):
                    cells.setdefault(m[1], (k["id"], k["prog"]))
            for module in cells:
                if module in marks:
                    out.setdefault(marks[module], Found(plane, cells))
        level = below
    return out


def program(module: str, ids: dict[str, str]) -> str:
    said = ", ".join(f"{k}={v!r}" for k, v in ids.items())
    return f"# The program is in the installed package tilinglab: tilinglab/cells/{module}.py\nfrom tilinglab.cells import {module}\n\nout = {module}.cell({said})\n"


def checked(source: str) -> str:
    """The source, built and validated here: the store would take a broken one without a word."""
    built = nu.MSource(source).construct(scope={"plane": "p", "cell": "c"})
    nu.validate(nu.compile(nu.run(built)[0]))
    return source


def rows_of(plan: Plan, ids: dict[str, str]) -> list[dict]:
    """The plan's rows as the plane keeps its layout."""
    out = []
    for row in plan.rows:
        if isinstance(row, str):
            out.append({"kind": "cell", "cell": ids[row]})
        else:
            out.append({"kind": "strip", "columns": [{"cells": [ids[c] for c in cells], "share": share} for cells, share in row]})
    return out


def build(path: str | Path, *, arrange: bool = False, examples: bool = True, say=print) -> dict[str, str]:
    """Build the planes at ``path``. Gives back the id of each, by its key in the plan."""
    root = Path(path).expanduser().resolve()
    if root.exists() and not root.is_dir():
        raise SystemExit(f"{root} is a file, a space is a directory")
    space = str(root)
    if ready(space):
        say(f"Made a space at {root}")
    have = find(space)
    fresh = [key for key in PLANES if key not in have]
    if fresh:
        add = lambda key: nuspace.plane.add(
            ROOT, BoardPlane.SOURCE, name=free_name(ROOT, PLANES[key].name), icon=PLANES[key].icon, classes=["web"], id_into=Out.ids[key])
        made = run(space, Out.ids.set({}) >> nu.Sequential(*(nuspace.atomic(add(key)) for key in fresh)) >> Out.v.set(Out.ids.extract()))
        have |= {key: Found(made[key]) for key in fresh}
    # Cells name the planes by id, so they survive renames and moves.
    ids = {key: have[key].id for key in PLANES}
    source = {module: checked(program(module, ids)) for plan in PLANES.values() for module in plan.cells()}
    added = changed = 0
    steps = []
    for key, plan in PLANES.items():
        at = have[key]
        new = [m for m in plan.cells() if m not in at.cells]
        old = [m for m in plan.cells() if m in at.cells and at.cells[m][1] != source[m]]
        added, changed = added + len(new), changed + len(old)
        writes = [nuspace.cell.add(at.id, source[m], name=free_name(at.id, m), classes=["web"], fabrics=["ui"], skip_validation=True) for m in new]
        writes += [nuspace.cell.set_prog(at.cells[m][0], source[m], fabrics=["ui"], skip_validation=True) for m in old]
        if writes:
            steps.append(nuspace.atomic(nu.Sequential(*writes)))  # one commit a plane: all of it or none
    if steps:
        run(space, nu.Sequential(*steps))
    if fresh or arrange:
        have = find(space)
        lay = lambda key: nuspace.Cell.from_id(ids[key]).state(LayoutState).layout.set(rows_of(PLANES[key], {m: c for m, (c, _) in have[key].cells.items()}))
        run(space, nu.Sequential(*(nuspace.atomic(lay(key)) for key in PLANES if key in fresh or arrange)))
    say(f"{len(fresh)} planes and {added} cells added, {changed} programs brought up to date")
    if examples and "workbench" in fresh:
        from .examples import put

        say("Measuring the first experiments, about ten seconds")
        put(space, ids["workbench"])
    return ids


def main(argv: list[str] | None = None) -> int:
    ask = argparse.ArgumentParser(prog="tilings-space", description="Build the tilings planes in a nuspace. Safe to run again.")
    ask.add_argument("path", help="the space's directory; made when it is not there")
    ask.add_argument("--empty", action="store_true", help="leave out the first experiments, questions and notes")
    ask.add_argument("--arrange", action="store_true", help="put the cells back in their first order")
    ask.add_argument("--remeasure", action="store_true", help="measure every kept experiment again, after an update")
    got = ask.parse_args(argv)
    ids = build(got.path, arrange=got.arrange, examples=not got.empty)
    if got.remeasure:
        from .examples import remeasure

        remeasure(str(Path(got.path).expanduser().resolve()), ids["workbench"])
    print(f"\nDone. If the space is not running, start it from this environment:\n\n    nuspace run {got.path}\n\nand open {PLANES['home'].name} in the sidebar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
