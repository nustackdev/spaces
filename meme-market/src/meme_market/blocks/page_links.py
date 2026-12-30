"""The Block ``page-links``: tiles that lead to other Pages."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec


__all__ = ["PAGE_LINKS"]


class View(nu.Shape):
    tiles = ui.Grid.slot(
        ui.PageLinkRef.slot(variant="tile"), max_columns=3, min_cell_width=200, gap=3
    )


def page_links(pages: nu.ListArg[dict[str, str]]) -> nu.Nu:
    """``pages`` are ``{id, title, icon, about}`` each."""

    def tile(page: nu.Ref) -> nu.Nu:
        href = nu.Str("/id/") + page["id"]
        return View.tiles[page["id"]].set(
            href, title=page["title"], icon=page["icon"], description=page["about"]
        )

    return ui.boot(View.tiles) >> nu.ForEachDo(pages, tile)


PAGE_LINKS = Spec("page-links", "0.1.0", page_links)
