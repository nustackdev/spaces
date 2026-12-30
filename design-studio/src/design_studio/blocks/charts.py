"""Charts of the tokens: the colors from ground to ink, and the easings."""

from __future__ import annotations

import nu
import nustd.ui as ui
from design_studio.design import color
from design_studio.design.tokens import THEMES, theme
from design_studio.studio import Studio, in_studio, live
from nucell.spec import Spec


__all__ = ["COLOR_STEPS", "EASINGS"]


#: From the darkest ground of Dusk to its brightest ink.
STEPS = (
    *("ground-deep", "ground", "ground-raised", "ground-card", "ground-overlay", "ground-hover"),
    *("line-subtle", "line", "line-strong", "ink-4", "ink-3", "ink-2", "ink-1"),
)

#: What each easing is for.
USES = {"ease-out": "enter", "ease-in": "leave", "ease-in-out": "move"}


class StepBar(ui.Row):
    """Two charts, side by side when there is room."""

    lightness = ui.LineChart.slot(
        THEMES,
        title="Lightness, step by step (OKLCH)",
        x_type="category",
        symbols=True,
        y_min=0,
        y_max=100,
        height=280,
    )
    chroma = ui.LineChart.slot(
        THEMES,
        title="Chroma, the tint of each step",
        x_type="category",
        symbols=True,
        height=280,
    )


class View(nu.Shape):
    """What the charts draw, one of these each."""

    steps = StepBar.slot(
        gap=6,
        align="start",
        wrap=True,
        grow={"lightness": 1, "chroma": 1},
        basis={"lightness": 320, "chroma": 320},
    )
    easings = ui.LineChart.slot(
        tuple(f"{name}, {use}" for name, use in USES.items()),
        title="The three easings: progress over time",
        y_min=0,
        y_max=1,
        height=300,
        x_format="{value}%",
    )


@nu.host
def _Steps(tokens: dict[str, str], part: int, scale: float) -> dict[str, list]:  # noqa: N802
    """Each step of both themes: its lightness for ``part`` 0, its chroma for 1."""
    colors = {name: theme(tokens, name) for name in THEMES}
    return {
        name: [[step, round(color.oklch(of[step])[part] * scale, 1)] for step in STEPS]
        for name, of in colors.items()
    }


@nu.host
def _Curves(tokens: dict[str, str]) -> dict[str, list]:  # noqa: N802
    """Points on the cubic bezier of each easing."""

    def curve(easing: str) -> list[list[float]]:
        x1, y1, x2, y2 = (float(one) for one in easing.split(","))

        def at(t: float, one: float, two: float) -> float:
            return 3 * (1 - t) ** 2 * t * one + 3 * (1 - t) * t**2 * two + t**3

        return [
            [round(at(i / 40, x1, x2) * 100, 1), round(at(i / 40, y1, y2), 3)] for i in range(41)
        ]

    return {f"{name}, {use}": curve(tokens[f"motion.{name}"]) for name, use in USES.items()}


def color_steps() -> nu.Nu:
    """How light and how tinted each step is, in both themes."""
    bar = View.steps

    def program(studio: Studio) -> nu.Nu:
        tokens = studio.tokens
        return ui.boot(bar) >> nu.ParallelAsync(
            live(bar.lightness.set, _Steps(tokens, 0, 100), tokens),
            live(bar.chroma.set, _Steps(tokens, 1, 1000), tokens),
        )

    return in_studio(program)


def easings() -> nu.Nu:
    """How each easing goes."""
    chart = View.easings
    return in_studio(
        lambda studio: ui.boot(chart) >> live(chart.set, _Curves(studio.tokens), studio.tokens)
    )


COLOR_STEPS = Spec("color-steps", "0.1.0", color_steps)
EASINGS = Spec("easings", "0.1.0", easings)
