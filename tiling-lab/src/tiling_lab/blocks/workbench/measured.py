"""What is computed from the tiling on the bench: its measures, its corners and its diffraction."""

from __future__ import annotations

import nu
import nustd.ui as ui

from tiling_lab import pictures, report
from tiling_lab.blocks._drawing import answer, block, follow
from tiling_lab.state import Lab


__all__ = ["SPECS"]


# --- the measures ---


class Below(ui.Row):
    matrix = ui.CodeRef.slot(show_copy=True)
    growth = ui.LineChart.slot(
        ("kinds of corner", "directions"),
        height=190,
        symbols=True,
        x_label="step",
        option={"xAxis": {"minInterval": 1}},
    )


class MeasuresView(ui.Column):
    head = ui.HeadingRef.slot(label="Measured", level=3)
    table = ui.DataTableRef.slot(
        columns=[
            {"key": "what", "label": "Measure", "width": 190},
            {"key": "value", "label": "Value"},
            {"key": "why", "label": "Meaning", "wrap": "wrap"},
        ],
        variant="borderless",
        density="compact",
        label="Measurements",
    )
    note = ui.TextRef.slot(tone="muted")
    below = Below.slot(gap=4, align="start", grow={"matrix": 1, "growth": 2}, stack_below=520)
    growth_note = ui.TextRef.slot(tone="secondary")


class Measures(nu.Shape):
    view = MeasuresView.slot(gap=3)


_Measures = answer(report.measures)
_Growth = answer(report.growth)


def measures(lab: Lab) -> nu.Nu:
    """What the rule says exactly, and what the patch shows."""
    view, bench = Measures.view, lab.bench
    matrix, growth = view.below.matrix, view.below.growth

    def show(said: nu.Ref) -> nu.Nu:
        shown = matrix.display() >> matrix.set(said["matrix"])
        return view.table.set_rows(said["rows"]) >> nu.IfDo(
            said["matrix"] == "", matrix.hide(), shown
        )

    def curves(said: nu.Ref) -> nu.Nu:
        points = {"kinds of corner": said["corners"], "directions": said["directions"]}
        shown = growth.display() >> growth.set(nu.Dict.of(**points))
        return nu.IfDo(nu.List(said["corners"]).len() > 0, shown, growth.hide())

    return ui.boot(view) >> nu.ParallelAsync(
        follow(_Measures, bench.text, bench.steps, draw=show, note=view.note),
        follow(_Growth, bench.text, draw=curves, note=view.growth_note),
    )


# --- its corners ---


class CornersView(ui.Column):
    head = ui.HeadingRef.slot(label="Corners", level=3)
    image = ui.ImageRef.slot(alt="Vertex stars")
    note = ui.TextRef.slot(tone="secondary")


class Corners(nu.Shape):
    view = CornersView.slot(gap=3)


_Corners = answer(report.corners)


def corners(lab: Lab) -> nu.Nu:
    """Every way the tiles meet around a corner, and how often."""
    view, bench = Corners.view, lab.bench

    def show(said: nu.Ref) -> nu.Nu:
        return view.image.set(said["src"])

    return ui.boot(view) >> follow(
        _Corners, bench.text, bench.steps, draw=show, note=view.note, image=view.image
    )


# --- its diffraction ---


class DiffractionView(ui.Column):
    head = ui.HeadingRef.slot(label="Diffraction", level=3)
    image = ui.ImageRef.slot(alt="Diffraction pattern", aspect="1.25", fit="cover", zoom=True)
    note = ui.TextRef.slot(tone="secondary")


class Diffraction(nu.Shape):
    view = DiffractionView.slot(gap=3)


_Diffraction = answer(pictures.spectrum)


def diffraction(lab: Lab) -> nu.Nu:
    """The diffraction of its corners."""
    view, bench = Diffraction.view, lab.bench

    def show(said: nu.Ref) -> nu.Nu:
        return view.image.set(said["src"])

    return ui.boot(view) >> follow(
        _Diffraction, bench.text, bench.steps, draw=show, note=view.note, image=view.image
    )


SPECS = (
    block("workbench.measures", measures),
    block("workbench.corners", corners),
    block("workbench.diffraction", diffraction),
)
