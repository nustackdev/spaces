"""What makes the Pages of a log: one Recipe, from the path of its store."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell_std.state import state
from nuspace.page import made, put, spec_args
from nuspace.std.pages import BOARD

from .blocks import ABOUT, CONFIG, INTRO, MESSAGES, METRICS, OVERVIEW, STATUS
from .settings import Log


if TYPE_CHECKING:
    from collections.abc import Callable

    from nucell.spec import Spec


__all__ = ["RECIPES"]


def _block(spec: Spec, **args: nu.StrArg) -> nu.List[str]:
    """One Block, a top."""
    return made(
        spec.name,
        cls=["block"],
        spec=f"nulog.{spec.name}",
        version=spec.version,
        args=spec_args(**args),
    )


def _page(name: str, icon: str, fill: Callable[[nu.Ref], nu.Nu]) -> nu.List[str]:
    """One wide Page, a top, with what ``fill`` puts in it, from its id."""
    return made(
        name,
        cls=["page", "mp-proc"],
        spec=f"nuspace.{BOARD.name}",
        version=BOARD.version,
        keep=lambda id: Cell.from_id(id).set_attribute("icon", f"lucide:{icon}") >> fill(id),
    )


def _add(new: nu.List[str], parent: nu.StrArg) -> nu.Nu:
    return nu.let(lambda ids: put(ids, parent), ids=new)


def new_log(path: nu.StrArg = "") -> nu.List[str]:
    """A Log Page for the store at ``path``, with the Pages in it. Without a path it is set on Config."""

    def fill(log: nu.Ref) -> nu.Nu:
        kept = state(Log, log)

        def add_page(name: str, icon: str, *blocks: nu.List[str]) -> nu.Nu:
            def placed(ids: nu.Ref) -> nu.Nu:
                known = kv.atomic(kept.pages.set_item(name, nu.List(ids)[0]))
                return put(ids, log) >> known

            page = _page(
                name.capitalize(),
                icon,
                lambda id: nu.Sequential(*(_add(one, id) for one in blocks)),
            )
            return nu.let(placed, ids=page)

        def block(spec: Spec) -> nu.List[str]:
            return _block(spec, log=log)

        return nu.Sequential(
            kv.atomic(kept.path.set(path) >> kept.pages.set({})),
            *(_add(block(one), log) for one in (INTRO, STATUS, OVERVIEW)),
            add_page("messages", "list", block(STATUS), block(MESSAGES)),
            add_page("metrics", "chart-line", block(STATUS), block(METRICS)),
            add_page("config", "settings", block(STATUS), block(CONFIG), _block(ABOUT)),
        )

    # The id under a name of its own: the ``id`` of a Page made inside another is that of the inner one.
    return _page("Log", "database", lambda id: nu.let(fill, log=id))


LOG = Recipe(
    "log",
    "The streams and metrics of a nulog store, live.",
    new_log,
    {"title": "Log", "icon": "lucide:database", "menu": "page"},
)

RECIPES = (LOG,)
