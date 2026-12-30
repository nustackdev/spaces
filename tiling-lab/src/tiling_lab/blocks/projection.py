"""Order without a period: de Bruijn's multigrids, and the diffraction of two tilings side by side."""

from __future__ import annotations

import nu
import nustd.ui as ui

from tiling_lab import draw, pictures
from tiling_lab.atlas import BY_KEY, ENTRIES
from tiling_lab.bench import lay_new
from tiling_lab.families import grid_text
from tiling_lab.measure import stars
from tiling_lab.state import Lab

from ._drawing import answer, block, dial, follow


__all__ = ["SPECS"]


# --- a multigrid ---


class Both(ui.Row):
    image = ui.ImageRef.slot(alt="The rhomb tiling", aspect="1.25", fit="cover")
    spectrum = ui.ImageRef.slot(alt="Its diffraction", aspect="1", fit="cover", zoom=True)


class Offsets(ui.Row):
    total = ui.SliderRef.slot(min=0, max=1, step=0.01, label="Sum of the offsets")
    phason = ui.SliderRef.slot(
        min=-1, max=1, step=0.01, label="Phason: move the window, not the plane"
    )


class MultigridView(ui.Column):
    head = ui.HeadingRef.slot(
        label="Order without a period",
        size="h2",
        eyebrow="Projection and diffraction",
        subtitle="Draw n families of parallel lines and put a rhomb at each crossing. The same tilings come from "
        "cutting an n-dimensional lattice. Slide the phason and tiles flip in place, while the bright spots stay "
        "where they are.",
    )
    order = ui.SegmentedControlRef.slot(
        options=[{"value": str(n), "label": f"{n} lines"} for n in (4, 5, 6, 7, 8, 9, 11, 12)],
        label="Families",
    )
    both = Both.slot(gap=4, align="start", grow={"image": 5, "spectrum": 4}, stack_below=700)
    offsets = Offsets.slot(gap=5)
    note = ui.TextRef.slot(tone="secondary")
    take = ui.ButtonRef.slot(
        label="Take this tiling to the workbench", icon="arrow-right", variant="outline"
    )


class Multigrid(nu.Shape):
    view = MultigridView.slot(gap=4)


@answer
def _Multigrid(order: int, total: float, phason: float) -> dict:
    text = grid_text(order, total, phason)
    p = pictures.patch(text, *pictures.GRID)
    fold = pictures.diffraction(text, *pictures.GRID, 420)[1]
    note = (
        f"{len(p):,} rhombs of {len(p.kinds)} kinds, {stars(p)['kinds']} kinds of corner. "
        f"Diffraction {fold}-fold."
    )
    if order == 5 and total in (0, 1):
        note += " The sum is an integer: this is a Penrose rhomb tiling."
    elif order == 5:
        note += (
            " The sum is not an integer: same rhombs and same symmetry on average, but not Penrose."
        )
    centre, width = p.p.mean(), 19 if order < 8 else 17
    box = (centre.real - width / 2, centre.imag - width / 2.5, width, width / 1.25)
    return {
        "src": draw.uri(draw.svg(p, "kind", 720, 1.25, box=box)),
        "spectrum": pictures.grid_spectrum(text),
        "note": f"{note} {p.note}",
    }


_GridText = nu.host(grid_text, name="GridText")


def multigrid(lab: Lab) -> nu.Nu:
    """Families of parallel lines as rhombs, with the diffraction beside them."""
    view, now = Multigrid.view, lab.projection
    asked = (now.order, now.total, now.phason)

    def show(said: nu.Ref) -> nu.Nu:
        return view.both.image.set(said["src"]) >> view.both.spectrum.set(said["spectrum"])

    told = "It is on the workbench, its offsets in the text."
    take = lay_new(lab, _GridText(*asked), 6) >> view.note.set(told)
    return ui.boot(view) >> nu.ParallelAsync(
        follow(_Multigrid, *asked, draw=show, note=view.note),
        nu.Reconcile(now.order.on_change(), view.order.set(nu.str(now.order))),
        nu.ReactEvery(view.order.on_change(), lambda said: now.order.set(nu.int(said["value"]))),
        dial(view.offsets.total, now.total),
        dial(view.offsets.phason, now.phason),
        nu.ReactEvery(view.take.on_click(), take),
    )


# --- two side by side ---

#: In place of a key of the atlas, what is on the bench.
BENCH = "bench"


class Side(ui.Column):
    pick = ui.SelectRef.slot(
        options=[
            {"value": BENCH, "label": "What is on the workbench"},
            *({"value": known.key, "label": known.name} for known in ENTRIES),
        ],
        searchable=True,
    )
    spectrum = ui.ImageRef.slot(alt="Diffraction", aspect="1", fit="cover", zoom=True)
    tiling = ui.ImageRef.slot(alt="The tiling", aspect="2.6", fit="cover")
    note = ui.TextRef.slot(tone="secondary")


class Sides(ui.Row):
    left = Side.slot(gap=3)
    right = Side.slot(gap=3)


class CompareView(ui.Column):
    head = ui.HeadingRef.slot(
        label="Compare two",
        level=2,
        subtitle="Computed from the corners of a patch, on a log scale. The brightest spot is the middle.",
    )
    sides = Sides.slot(gap=6, align="start", stack_below=640)


class Compare(nu.Shape):
    view = CompareView.slot(gap=4)


@answer
def _Side(key: str, text: str, steps: int) -> dict:
    """``text`` and ``steps`` are those of the bench."""
    if key != BENCH:
        text, steps = BY_KEY[key].text, BY_KEY[key].depth
    spectrum = pictures.spectrum(text, steps)
    tiling = pictures.picture(text, steps, 2.6, 1.3)
    return {"tiling": tiling, "spectrum": spectrum["src"], "note": spectrum["note"]}


def compare(lab: Lab) -> nu.Nu:
    """Any two known tilings, or one and what is on the bench."""
    sides, bench = Compare.view.sides, lab.bench

    def side(name: str) -> nu.Nu:
        at, key = getattr(sides, name), getattr(lab.projection, name)

        def show(said: nu.Ref) -> nu.Nu:
            return at.tiling.set(said["tiling"]) >> at.spectrum.set(said["spectrum"])

        return nu.ParallelAsync(
            follow(_Side, key, bench.text, bench.steps, draw=show, note=at.note, image=at.spectrum),
            nu.Reconcile(key.on_change(), at.pick.set(key)),
            nu.ReactEvery(at.pick.on_change(), lambda said: key.set(said["value"])),
        )

    return ui.boot(Compare.view) >> nu.ParallelAsync(side("left"), side("right"))


SPECS = (block("projection.multigrid", multigrid), block("projection.compare", compare))
