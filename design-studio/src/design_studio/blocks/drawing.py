"""One of the drawings, drawn again whenever a token moves, and the theme they are all drawn in."""

from __future__ import annotations

import nu
import nustd.ui as ui
from design_studio.drawings import DRAWINGS
from design_studio.studio import Studio, in_studio, live
from nucell.spec import Spec


__all__ = ["DRAWING", "THEME"]


@nu.host
def _Drawn(name: str, tokens: dict[str, str], theme: str) -> str:  # noqa: N802
    return DRAWINGS[name](tokens, theme)


def drawing(name: str) -> nu.Nu:
    """The drawing with this ``name``, one of :data:`~design_studio.drawings.DRAWINGS`."""
    frame = ui.HtmlRef("frame").to(ui.HtmlRef.slot(title=name, bordered=False))

    def program(studio: Studio) -> nu.Nu:
        drawn = _Drawn(name, studio.tokens, studio.theme)
        # It comes with its first document. A frame that was put up empty may stay so.
        return live(frame.set_html, drawn, studio.tokens, studio.theme)

    return in_studio(program)


THEMES = (
    {"value": "auto", "label": "Follow the system theme"},
    {"value": "dusk", "label": "Draw all in Dusk, dark"},
    {"value": "dawn", "label": "Draw all in Dawn, light"},
)


class ThemeBar(ui.Row):
    """The theme, and what it is for."""

    theme = ui.SelectRef.slot(options=list(THEMES))
    note = ui.TextRef.slot(tone="muted")


class View(nu.Shape):
    """What the choice of a theme draws."""

    bar = ThemeBar.slot(gap=4, align="center", wrap=True)


def theme() -> nu.Nu:
    """The theme of the drawings, the same for all Pages."""
    bar = View.bar
    return in_studio(
        lambda studio: (
            ui.boot(bar)
            >> bar.note.set("The theme of the drawings, on every page of the studio.")
            >> nu.ParallelAsync(
                live(bar.theme.set, studio.theme, studio.theme),
                nu.ReactEvery(bar.theme.on_change(), lambda said: studio.theme.set(said["value"])),
            )
        )
    )


DRAWING = Spec("drawing", "0.1.0", drawing)
THEME = Spec("theme", "0.1.0", theme)
