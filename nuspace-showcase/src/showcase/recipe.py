"""The Recipe of a showcase: a Page with an icon, a line on what it shows, and its first Blocks."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell.cell import Cell
from nucell.recipe import Recipe, use
from nuspace.page import made, put


if TYPE_CHECKING:
    from collections.abc import Callable

    from nucell.spec import Spec


__all__ = ["page_recipe", "put_many", "put_new"]


def put_new(recipe: nu.StrArg, page: nu.StrArg, *, before: nu.StrArg = "", **args: object) -> nu.Nu:
    """Put what a Recipe makes on a Page, last or right before a Block. As ``nuspace.add``, for a ``>>`` chain."""
    return nu.let(lambda ids: put(ids, page, before=before), ids=use(recipe, **args))


def put_many(page: nu.StrArg, items: nu.ListArg[object], new: Callable[[nu.Ref], nu.Nu]) -> nu.Nu:
    """Put a Block for each item on a new Page, in one commit. For hundreds of them.

    They are numbered, as looking for a free name takes longer with each one.

    Args:
        page: A Page with no Blocks yet.
        items: What they are about.
        new: From an item to what makes its Block, the body of a Recipe.
    """

    def one(item: nu.Ref) -> nu.Nu:
        def place(ids: nu.Ref) -> nu.Nu:
            block = Cell.from_id(nu.List(ids).first_elem())
            named = block.set_name(block.name + "-" + nu.str(item[0]))
            return named >> Cell.from_id(page).append(ids)

        return nu.let(place, ids=new(item[1]))

    return kv.atomic(nu.ForEachDo(nu.Enumerate(items, 1), one))


def page_recipe(
    name: str,
    about: str,
    *,
    title: str,
    icon: str,
    kind: Spec,
    package: str = "showcase",
    args: str = "",
    fill: Callable[[nu.Ref], nu.Nu],
) -> Recipe:
    """A Recipe that makes one Page and what is on it.

    Args:
        name: Its own in this package.
        about: What the Page shows, in one line. The Page keeps it as an attribute.
        title: What the Page is called: letters, digits and dashes.
        icon: Its icon in the sidebar.
        kind: The Spec of the kind of Page.
        package: The package that has the kind.
        args: The args of the kind, as source.
        fill: From the id of the new Page to what puts its first Blocks on it.
    """

    def new() -> nu.Nu:
        def ready(page: nu.Ref) -> nu.Nu:
            return Cell.from_id(page).set_attributes({"icon": icon, "about": about}) >> fill(page)

        return made(
            title,
            cls=["page", "mp-proc"],
            spec=f"{package}.{kind.name}",
            version=kind.version,
            args=args,
            keep=ready,
        )

    shown = {"title": title.replace("-", " "), "icon": icon, "menu": "page"}
    return Recipe(name, about, new, shown)
