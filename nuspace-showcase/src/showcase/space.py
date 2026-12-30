"""The whole space: a Page with every showcase right under it, and a line for each on what it shows."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell.run import Here
from nucell.spec import Spec
from nuspace.page import is_page, made
from nuspace.std.pages import DOC

from .recipe import page_recipe, put_new


if TYPE_CHECKING:
    from collections.abc import Sequence


__all__ = ["SPECS", "space_recipes"]


class View(nu.Shape):
    """What it draws."""

    pages = ui.ColumnRef.slot(gap=1)


def contents() -> nu.Nu:
    """The Pages under this Page as links, kept as they are renamed, added and removed."""
    page = Cell.from_id(Here.cell).parent()

    def show(id: nu.Ref) -> nu.Nu:
        one, link = Cell.from_id(id), View.pages[id].to(ui.PageLinkRef)
        about = one.attributes
        look = link.set(
            href=nu.Str("/id/") + one.id,
            title=one.name,
            icon=about.get_item("icon", ""),
            description=about.get_item("about", ""),
        )
        return nu.TryCatch(nu.Reconcile(one.on_change(), kv.atomic(look)), finally_=link.erase())

    ids = kv.atomic(page.children().filter(is_page).to_list())
    return ui.boot(View.pages) >> nu.ReconcileLatestEach(ids, page.on_children_change(), show)


CONTENTS = Spec("contents", "0.1.0", contents)


def new_contents() -> nu.Nu:
    """Make one."""
    return made("contents", cls=["block"], spec="showcase.contents", version=CONTENTS.version)


ABOUT = """\
# Showcase

Small showcases of what can be built on nuspace. Open one, read its module in the package, and copy \
what you need. Each is also in the `+` menu by itself."""


def space_recipes(showcases: Sequence[str]) -> tuple[Recipe, ...]:
    """The Recipe of the space, with these showcases by the id of their Recipe, and that of its contents."""

    def fill(page: nu.Ref) -> nu.Nu:
        first = put_new("showcase.text", page, text=ABOUT) >> put_new("showcase.contents", page)
        return first >> nu.ForEachDo(showcases, lambda one: put_new(one, page))

    space = page_recipe(
        "showcase",
        "All showcases, each a Page of its own under this one.",
        title="Showcase",
        icon="lucide:sparkles",
        kind=DOC,
        package="nuspace",
        fill=fill,
    )
    return space, Recipe("contents", "Links to the Pages under this Page.", new_contents)


SPECS = (CONTENTS,)
