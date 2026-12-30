"""What the Log Page is for, with a tile for each Page in it."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.spec import Spec
from nucell_std.state import state

from ..settings import Log


__all__ = ["INTRO"]


_TEXT = """\
### Logs and metrics, live

A nulog store, as it is written: every stream of log entries and every series of metrics in it. \
The store is only read, so it is safe to open one that another program is writing.
"""

#: The Pages, as :attr:`~..settings.Log.pages` names them, and what each is for.
_PAGES = {
    "messages": "One stream, from either end, filtered, live.",
    "metrics": "One series over a window, as a chart, live.",
    "config": "Which store this page reads, and how often.",
}


class Body(ui.Column):
    """What it draws."""

    text = ui.MarkdownRef.slot(value=_TEXT)
    pages = ui.GridRef.slot(max_columns=3, min_cell_width=220, gap=3)


class View(nu.Shape):
    """Its place on the Page."""

    body = Body.slot(gap=4)


_body = View.body


def intro(log: str) -> nu.Nu:
    """The text, and the tiles, which follow the names of their Pages."""
    pages = state(Log, log).pages

    def tile(at: int, name: str) -> nu.Nu:
        link = _body.pages[at].to(ui.PageLinkRef.slot(variant="tile", description=_PAGES[name]))
        page = Cell.from_id(kv.atomic(pages.get_item(name, "")))
        shown = link.set(
            href=nu.Str("/id/") + page.id,
            title=page.name,
            icon=page.attributes.get_item("icon", ""),
        )
        return nu.Reconcile(page.on_change(), shown)

    tiles = [tile(at, name) for at, name in enumerate(_PAGES)]
    return ui.boot(_body) >> nu.ParallelAsync(*tiles)


INTRO = Spec("intro", "0.1.0", intro)
