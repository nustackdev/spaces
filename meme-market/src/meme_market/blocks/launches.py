"""The Block ``launches``: the newest coins, as cards that lead to their pages."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..avatar import picture_of
from ..state import Market, Settings
from ..text import address, milliseconds, ticker
from .follow import follow
from .links import coin_href


__all__ = ["LAUNCHES"]


#: How many are shown.
SHOWN = 12


class About(ui.Column):
    symbol = ui.TextRef.slot(weight="semibold", lines=1)
    name = ui.TextRef.slot(tone="muted", size="sm", lines=1)
    when = ui.RelativeTimeRef.slot()
    creator = ui.TextRef.slot(tone="muted", size="sm")


class Face(ui.Row):
    picture = ui.ImageRef.slot(width=56, height=56, radius="md", fit="cover")
    about = About.slot(gap=0)


class Launch(ui.Card):
    face = Face.slot(
        gap=3,
        align="start",
        grow={"about": 1},
        basis={"picture": 56},
        align_self={"picture": "start"},
        stack_below=0,
    )


class Launches(ui.Card):
    cards = ui.Grid.slot(Launch.slot(size="sm"), max_columns=4, min_cell_width=220, gap=3)


class View(nu.Shape):
    launches = Launches.slot(title="New launches", subtitle="newest first, a click opens the coin")


@nu.host
def Cards(launches: list[dict], page: str, own: bool) -> list[dict]:  # noqa: N802
    return [
        {
            "href": coin_href(page, coin["mint"]),
            "picture": picture_of(coin, own),
            "symbol": ticker(coin),
            "name": coin["name"] or "unnamed",
            "when": milliseconds(coin["t"]),
            "creator": f"by {address(coin['creator'])}",
        }
        for coin in launches[:SHOWN]
    ]


def launches(sync: nu.StrArg, coin_page: nu.StrArg) -> nu.Nu:
    """The coins the sync with this id saw launched last. ``coin_page`` is the id of the Page that shows one."""
    newest, own = state(Market, sync).launches, state(Settings, sync).pictures
    cards = View.launches.cards

    def draw(now: nu.Ref) -> nu.Nu:
        def one(at: nu.Ref) -> nu.Nu:
            coin, card = nu.Dict(nu.List(now)[at]), cards[at]
            about = card.face.about
            return (
                card.set_href(coin["href"])
                >> card.face.picture.set(coin["picture"], alt=coin["symbol"])
                >> about.symbol.set(coin["symbol"])
                >> about.name.set(coin["name"])
                >> about.when.set(coin["when"])
                >> about.creator.set(coin["creator"])
            )

        return nu.ForRangeDo(0, nu.List(now).len(), one)

    change = nu.OnAny(newest.on_change(), own.on_change())
    read = Cards(newest.fallback([]), coin_page, own.fallback(False))
    return ui.boot(View.launches) >> follow(change, read, draw)


LAUNCHES = Spec("launches", "0.1.0", launches)
