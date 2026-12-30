"""What the pages of Meridian share: their kind, the links from one to another, and what is booked.

Each is one Block that draws a whole page with the ui kit: :mod:`.dashboard`, :mod:`.catalog`,
:mod:`.instrument`, :mod:`.settings` and :mod:`.landing`. They find each other in the Page they are in.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell.run import Here
from nucell_std.state import state
from nuspace.page import Page, arrangement, made

from .recipe import page_recipe, put_new


if TYPE_CHECKING:
    from collections.abc import Callable

    from nucell.spec import Spec


__all__ = ["SPECS", "booked", "links", "site_recipes", "toggle_booked"]


class Whole(Page, arrangement.List):
    """One Block, which has the whole Page to itself."""

    width = "full"
    frame = "bare"
    gutter = False
    arrangement_enabled = False


WHOLE = Whole.spec("whole", "0.1.0")

SPECS = (WHOLE,)


def site_recipes(spec: Spec, about: str, *, title: str, icon: str) -> tuple[Recipe, Recipe]:
    """The Recipe of a page, and that of the Block that draws it."""

    def new() -> nu.Nu:
        name = f"showcase.{spec.name}"
        return made(title.lower(), cls=["block"], spec=name, version=spec.version)

    def fill(page: nu.Ref) -> nu.Nu:
        return put_new(f"showcase.{spec.name}-block", page)

    page = page_recipe(spec.name, about, title=title, icon=icon, kind=WHOLE, fill=fill)
    return page, Recipe(f"{spec.name}-block", "What draws it, one Block.", new)


# --- from one to another ---

PAGES = ("dashboard", "catalog", "instrument", "settings", "landing")


def _around() -> Cell:
    """The Cell that has the pages in it."""
    return Cell.from_id(Here.cell).parent().parent()


def links(draw: Callable[[dict[str, str]], nu.Nu]) -> nu.Nu:
    """The program that ``draw`` makes from the address of each page, by its name.

    A page is known by the Spec of its Block, so it may be renamed. One that isn't there leads to what
    is around them all.
    """

    def address(name: str) -> nu.Str:
        def draws_it(page: Cell) -> nu.Bool:
            return page.first_child().spec.fallback("") == f"showcase.{name}"

        page = _around().children().filter(draws_it).first()
        return nu.Str("/id/") + nu.Str(nu.If(page.exists(), page, _around()))

    addresses = kv.atomic(nu.Dict.of(**{name: address(name) for name in PAGES}))
    return nu.mrun(nu.host(draw, name="Drawn")(addresses))


# --- what is booked ---


class Bookings(nu.Shape):
    """What the Cell around the pages keeps."""

    #: The instruments that somebody booked, by id.
    booked = kv.PrimitiveListRef.slot()


def booked() -> tuple[nu.List, nu.Nu]:
    """The ids of what is booked, and what tells that they are others."""
    ids = state(Bookings, _around()).booked
    return nu.List(kv.atomic(ids.fallback([]))), kv.atomic(ids.on_change())


def toggle_booked(id: str) -> nu.Nu:
    """Book this one, or no longer."""
    ids = state(Bookings, _around()).booked

    def turn(now: nu.Ref) -> nu.Nu:
        others = nu.List(now).iter().filter(lambda one: one != id).to_list()
        return ids.set(nu.If(nu.List(now).contains(id), others, nu.List(now) + nu.List.of(id)))

    return kv.atomic(nu.let(turn, now=ids.fallback([])))
