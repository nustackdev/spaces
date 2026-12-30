"""What is on every Page: its Blocks, and the Pages in it. Plain data, which the Recipes make into Cells."""

from __future__ import annotations

from dataclasses import dataclass

from nuspace.std.blocks.markdown import MARKDOWN

from .design.principles import PRINCIPLES
from .design.tokens import LEVERS


__all__ = ["RELEASE", "STUDIO", "VERSION", "Page"]


#: The version of the Specs here.
VERSION = "0.1.0"

INTRO = """\
The nustack design system, live. Every color, size, radius and duration is a token, and the mark is made of tokens too.
Every swatch, control, mock and check in this space is drawn from them, so change one anywhere and every page follows.
"""


@dataclass(frozen=True)
class Page:
    """A Page: how it looks in a list, its Blocks as :func:`_block` gives them, and the Pages in it."""

    name: str
    icon: str
    #: What it is for, in one line.
    about: str
    blocks: tuple[dict[str, str], ...]
    pages: tuple[Page, ...] = ()


def _block(name: str, spec: str = "", /, **args: object) -> dict[str, str]:
    """A Block with one of the Specs here, the one with its name if none is given."""
    return {
        "name": name,
        "spec": f"design_studio.{spec or name}",
        "version": VERSION,
        "args": f"args = {args!r}" if args else "",
        "text": "",
    }


def _drawing(name: str) -> dict[str, str]:
    return _block(name, "drawing", name=name)


def _controls(*tokens: str) -> dict[str, str]:
    return _block("controls", tokens=list(tokens))


def _text(name: str, markdown: str) -> dict[str, str]:
    """A text to read, and to edit in place."""
    return {
        "name": name,
        "spec": "nuspace.markdown",
        "version": MARKDOWN.version,
        "args": "",
        "text": markdown,
    }


TOKENS = Page(
    "tokens",
    "layers",
    "Every token to edit, sliders for the palette, and the history.",
    (
        _controls(*LEVERS),
        _block("undo"),
        _block("color-table"),
        _block("token-table"),
        _block("history"),
    ),
    (
        Page(
            "color",
            "sun",
            "Both themes, swatch by swatch, and how light and tinted each step is.",
            (_controls(*LEVERS), _drawing("palette"), _block("color-steps")),
        ),
        Page(
            "type",
            "type",
            "The scale from micro labels to the hero line, and the two typefaces.",
            (
                _controls("type.base", "type.display", "type.hero", "type.title-weight"),
                _drawing("type"),
            ),
        ),
        Page(
            "shape",
            "box",
            "The grid, the radii and the four levels of elevation.",
            (
                _controls("space.unit", "radius.sm", "radius.md", "radius.lg", "radius.xl"),
                _drawing("space"),
                _drawing("elevation"),
            ),
        ),
        Page(
            "motion",
            "activity",
            "Three durations and three easings, moving.",
            (
                _controls("motion.fast", "motion.base", "motion.slow"),
                _drawing("motion"),
                _block("easings"),
            ),
        ),
    ),
)

MARK = Page(
    "mark",
    "hexagon",
    "The Nu mark at every size, other grounds for it, and its SVG.",
    (
        _controls("mark.size", "mark.radius", "mark.shadow"),
        _drawing("mark"),
        _block("mark-variants"),
        _block("mark-source"),
    ),
)

COMPONENTS = Page(
    "components",
    "puzzle",
    "Buttons, inputs, tables and dialogs, in the tokens.",
    (
        _controls("palette.afterglow-hue", "radius.md", "space.control", "type.lg"),
        _block("theme"),
        _drawing("components"),
    ),
)

MOCKS = Page(
    "mocks",
    "image",
    "A site, an app, a social card and a README header.",
    (
        _block("theme"),
        _drawing("site"),
        _drawing("app"),
        _drawing("social-card"),
        _drawing("readme"),
    ),
)

CHECKS = Page(
    "checks",
    "shield",
    "Contrast for every pair of colors, and the rules.",
    (_block("check-summary"), _drawing("contrast"), _block("pairs"), _block("rules")),
)

PROPOSALS = Page(
    "proposals",
    "inbox",
    "What the team wants to change, with its checks.",
    (_block("inbox"), _block("open-proposal"), _block("decided")),
)

RELEASES = Page(
    "releases",
    "package",
    "Tokens, SVGs, PNGs and a favicon to download.",
    (_block("new-release"), _block("release-table")),
)

PRINCIPLES_PAGE = Page(
    "principles",
    "book-open",
    "What the system is for, in words.",
    tuple(_text(name, markdown) for name, markdown in PRINCIPLES.items()),
)

#: The whole space.
STUDIO = Page(
    "design-studio",
    "palette",
    "A design system, live.",
    (
        _text("intro", INTRO),
        _block("contents"),
        _block("numbers"),
        _drawing("overview"),
        _block("activity"),
        _block("theme"),
    ),
    (TOKENS, MARK, COMPONENTS, MOCKS, CHECKS, PROPOSALS, RELEASES, PRINCIPLES_PAGE),
)

#: One release.
RELEASE = Page(
    "release",
    "tag",
    "The files of a release.",
    (
        _block("build-progress"),
        _block("release-images"),
        _block("release-files"),
        _block("release-css"),
    ),
)
