"""Slides: a Block each, about as tall as the window. Its buttons turn the deck in every window."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import Page, arrangement, logged, made, spec_args

from .recipe import page_recipe, put_new


__all__ = ["RECIPES", "SPECS"]


class Deck(nu.Shape):
    """What the Page keeps."""

    #: The slide that somebody turned to last.
    slide = kv.StrRef.slot()


class Slides(Page, arrangement.List):
    """One slide below the other. It scrolls to the one that is asked for."""

    width = "full"
    frame = "bare"
    gutter = False
    arrangement_enabled = False

    @classmethod
    def reactions(cls, ref: nu.Ref) -> list[nu.Nu]:
        """Goes to a slide as one of the buttons says which."""
        slide = state(Deck).slide
        turn = nu.let(lambda to: ref.viewport.to_block(to, smooth=True), to=kv.atomic(slide))
        return [nu.ReactEvery(kv.atomic(slide.on_change()), lambda _: logged(turn, ref))]


SLIDES = Slides.spec("slides", "0.1.0")


# --- a slide ---


class Buttons(ui.Row):
    """To the slides around it."""

    back = ui.ButtonRef.slot(label="Back", icon="arrow-left", variant="secondary")
    next = ui.ButtonRef.slot(label="Next", icon="arrow-right")


class Sheet(ui.Column):
    """All that is on a slide."""

    text = ui.MarkdownRef.slot()
    buttons = Buttons.slot(gap=2)


class View(nu.Shape):
    """Its place on the Page."""

    sheet = Sheet.slot(min_height="80vh", justify="center", gap=6, padding=8)


def slide(text: str) -> nu.Nu:
    """One slide. The first has no way back, and the last no next one."""
    me, buttons = Cell.from_id(Here.cell), View.sheet.buttons
    ways = ((buttons.back, me.previous()), (buttons.next, me.next()))

    def turn(to: Cell) -> nu.Nu:
        slide = state(Deck, me.parent()).slide
        return nu.let(lambda to: kv.atomic(slide.set(to)), to=to.id)

    shown = [button.set_disabled(to.exists().not_()) for button, to in ways]
    heard = [nu.ReactEvery(button.on_click(), turn(to)) for button, to in ways]
    drawn = ui.boot(View.sheet) >> View.sheet.text.set(text)
    return nu.Sequential(drawn, *shown, nu.ParallelAsync(*heard))


SLIDE = Spec("slide", "0.1.0", slide)


def new_slide(text: nu.StrArg) -> nu.Nu:
    """Make one."""
    return made(
        "slide",
        cls=["block"],
        spec="showcase.slide",
        version=SLIDE.version,
        args=spec_args(text=text),
    )


# --- the first deck ---

DECK = (
    "# Pages\n\nOne model, many surfaces. A Page is Blocks, and a program that arranges them.",
    "## Arrangement\n\nA **List** in the order of the space, or a **Layout** of rows that the Page keeps.",
    "## Membership\n\n**Add** and **Remove** say whether a person can change which Blocks there are.",
    "## Viewport\n\n**Scroll**, **Screen**, **Virtualize**, **Follow**: what the program hears of the screen, and what it drives.",
    "## Settings\n\nWhat a kind of Page can do is in its class line. The rest are settings: `lazy`, `window`, `width`, `frame`, `gutter`.",
    "## This deck\n\nA List. A button writes to State which slide is next, and the Page scrolls there, in every window that shows it.",
)


def fill(page: nu.Ref) -> nu.Nu:
    """The slides."""
    return nu.ForEachDo(DECK, lambda text: put_new("showcase.slide", page, text=text))


SPECS = (SLIDES, SLIDE)

RECIPES = (
    page_recipe(
        "slides",
        "A deck. Its buttons turn it, in all windows at once.",
        title="Slides",
        icon="lucide:presentation",
        kind=SLIDES,
        fill=fill,
    ),
    Recipe("slide", "One slide of a deck.", new_slide),
)
