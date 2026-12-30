"""What a Page of the lab is made with, and ``links``, a Block that shows the Pages in it."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell, add
from nucell.recipe import use
from nucell.run import Here
from nucell.spec import Spec
from nuspace.page import made, put
from nuspace.std.pages import BOARD


if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence


__all__ = ["LINKS", "board", "page_url", "place"]


def page_url(id: nu.StrArg) -> nu.Str:
    """Where the Page ``id`` opens."""
    return nu.Str("/id/") + nu.Str(id)


def place(ids: nu.ListArg[str], parent: nu.StrArg) -> nu.Nu:
    """Put what a Recipe made into ``parent``, last."""
    return nu.let(lambda ids: put(ids, parent), ids=ids)


def board(
    name: nu.StrArg,
    blocks: Mapping[str, Spec],
    *,
    icon: str,
    about: str = "",
    text: str = "",
    cls: Sequence[str] = (),
    fill: Callable[[nu.Ref], nu.Nu] = lambda _: nu.Noop(),
) -> nu.List[str]:
    """Make a wide Page, ready to use, and yield its id in a list.

    Args:
        name: What it is called.
        blocks: The Specs of its Blocks by their names, from top to bottom.
        icon: A lucide name.
        about: One line on what it is for. With one, ``links`` shows it.
        text: Prose above the Blocks.
        cls: What else goes in its class.
        fill: From its id to what sets up the rest: its State, and what is in it.
    """

    def keep(id: nu.Ref) -> nu.Nu:
        page = Cell.from_id(id)
        looks = page.set_attribute("icon", f"lucide:{icon}")
        if about:
            looks = looks >> page.set_attribute("about", about)
        prose = place(use("nuspace.markdown", text=text), id) if text else nu.Noop()
        drawn = (
            add(id, key, cls=["block"], spec=f"ml_lab.{spec.name}", version=spec.version)
            for key, spec in blocks.items()
        )
        return nu.Sequential(looks, prose, *drawn, fill(id))

    return made(
        name,
        cls=["page", "mp-proc", *cls],
        spec=f"nuspace.{BOARD.name}",
        version=BOARD.version,
        keep=keep,
    )


class View(nu.Shape):
    """What ``links`` draws."""

    tiles = ui.GridRef.slot(max_columns=3, min_cell_width=200, gap=3)


def links() -> nu.Nu:
    """A tile for each Page beside this Block that says what it is for."""
    page = Cell.from_id(Here.cell).parent()
    pages = page.children().filter(lambda cell: cell.attributes.contains("about"))

    def said(cell: Cell) -> nu.Nu:
        attributes = cell.attributes
        return nu.Dict.of(
            href=page_url(cell.id),
            title=cell.name,
            icon=attributes["icon"],
            description=attributes["about"],
        )

    def draw(held: nu.Ref) -> nu.Nu:
        held = nu.List(held)

        def tile(i: nu.Ref) -> nu.Nu:
            one = nu.Dict(held[i])
            link = View.tiles[i].to(ui.PageLinkRef.slot(variant="tile"))
            return link.set(**{k: one[k] for k in ("href", "title", "icon", "description")})

        return nu.ForRangeDo(0, held.len(), tile) >> View.tiles.truncate(held.len())

    read = kv.atomic(pages.map(said).to_list())
    return ui.boot(View.tiles) >> nu.Reconcile(page.on_children_change(), nu.let(draw, held=read))


LINKS = Spec("links", "0.1.0", links)
