"""The mark: other grounds to pick from, and its SVG."""

from __future__ import annotations

import re
from urllib.parse import quote

import nu
import nustd.ui as ui
from design_studio.design import logo
from design_studio.edits import edit
from design_studio.studio import Studio, in_studio, live
from nucell.spec import Spec


__all__ = ["MARK_SOURCE", "MARK_VARIANTS"]


class Variant(ui.Column):
    """One ground, and the button that takes it."""

    face = ui.ImageRef.slot(
        alt="A variant of the mark", fit="contain", width=112, height=112, radius="lg"
    )
    use = ui.ButtonRef.slot(variant="secondary")


class Variants(ui.Column):
    """All of them."""

    about = ui.TextRef.slot(tone="muted")
    grid = ui.GridRef.slot(Variant, max_columns=len(logo.VARIANTS), min_cell_width=124, gap=3)


class View(nu.Shape):
    """What the Blocks of the mark draw, one of these each."""

    variants = Variants.slot(gap=3)
    source = ui.CodeRef.slot(language="xml", max_height=360, wrap=True)


@nu.host
def _Face(tokens: dict[str, str], name: str) -> str:  # noqa: N802
    svg = logo.asset({**tokens, **logo.variant(tokens, name)}, "square")
    return "data:image/svg+xml;charset=utf-8," + quote(svg)


@nu.host
def _Variant(tokens: dict[str, str], name: str) -> dict[str, str]:  # noqa: N802
    return logo.variant(tokens, name)


@nu.host
def _Source(tokens: dict[str, str]) -> str:  # noqa: N802
    """The SVG on lines of its own, with the long outline of the glyph cut short."""
    svg = re.sub(r'd="[^"]{200,}"', 'd="..."', logo.asset(tokens, "square"))
    return svg.replace("><", ">\n<")


def mark_variants() -> nu.Nu:
    """Grounds one step from the current one. Taking one gives the next."""
    shown = View.variants

    def one(studio: Studio, name: str) -> nu.Nu:
        at = shown.grid[name]
        taken = edit(studio, _Variant(studio.tokens, name), "You", f"A {name} ground for the mark")
        return at.use.set_label(f"Use {name}") >> nu.ParallelAsync(
            live(at.face.set_src, _Face(studio.tokens, name), studio.tokens),
            nu.ReactEvery(at.use.on_click(), lambda _: taken),
        )

    def program(studio: Studio) -> nu.Nu:
        about = shown.about.set(
            "Six grounds one step from the current one. Use one, and the next six start from there."
        )
        places = nu.Sequential(*(shown.grid[name].init() for name in logo.VARIANTS))
        all_ = nu.ParallelAsync(*(one(studio, name) for name in logo.VARIANTS))
        return ui.boot(shown) >> about >> places >> all_

    return in_studio(program)


def mark_source() -> nu.Nu:
    """The SVG of the square mark."""
    code = View.source
    return in_studio(
        lambda studio: ui.boot(code) >> live(code.set, _Source(studio.tokens), studio.tokens)
    )


MARK_VARIANTS = Spec("mark-variants", "0.1.0", mark_variants)
MARK_SOURCE = Spec("mark-source", "0.1.0", mark_source)
