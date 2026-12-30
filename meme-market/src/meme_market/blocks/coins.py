"""The Block ``coins``: every coin the sync follows, by the order one picks."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..state import Market
from ..text import amount, milliseconds, since_launch, ticker
from .follow import follow
from .links import coin_href


__all__ = ["COINS"]


#: The orders one can pick, as :data:`~meme_market.market.ORDERS` has them, and the column each goes by.
ORDERS = {
    "newest": ("Newest", "age"),
    "cap": ("Market cap", "cap"),
    "volume": ("Volume", "volume"),
    "progress": ("Nearest graduation", "curve"),
    "traded": ("Last trade", "last"),
}
BY_COLUMN = {column: order for order, (_, column) in ORDERS.items()}
COLUMN_OF = {order: column for column, order in BY_COLUMN.items()}


def _column(key: str, label: str, width: int, **more: object) -> dict:
    return {"key": key, "label": label, "width": width, "sortable": key in BY_COLUMN, **more}


NUMBER = {"kind": "number", "align": "end"}

COLUMNS = [
    _column("coin", "Coin", 130, cell=ui.LinkRef.slot()),
    {"key": "name", "label": "Name", "sortable": False, "wrap": "truncate", "hide_below": 900},
    _column("age", "Age", 104, cell=ui.RelativeTimeRef.slot()),
    _column("cap", "Market cap", 116, **NUMBER),
    _column("move", "Since launch", 116, **NUMBER),
    _column("curve", "Curve", 110, cell=ui.ProgressRef.slot()),
    _column("volume", "Volume", 104, **NUMBER),
    _column("trades", "Trades", 84, hide_below=1100, **NUMBER),
    _column("sides", "Buys / sells", 110, hide_below=1100, **NUMBER),
    _column("last", "Last trade", 112, cell=ui.RelativeTimeRef.slot()),
]


class Head(ui.Row):
    order = ui.SelectRef.slot(
        options=[{"value": order, "label": label} for order, (label, _) in ORDERS.items()],
        value="newest",
    )


class Coins(ui.Card):
    actions = Head.slot()
    table = ui.DataTableRef.slot(
        columns=COLUMNS,
        row_key="mint",
        density="compact",
        label="Coins",
        sort_column="age",
        sort_direction="desc",
    )


class View(nu.Shape):
    coins = Coins.slot(title="Coins", subtitle="the top of all the sync follows, in SOL")


@nu.host
def Rows(ranking: dict, order: str, page: str) -> list[dict]:  # noqa: N802
    return [
        {
            "mint": coin["mint"],
            "coin": {"href": coin_href(page, coin["mint"]), "label": ticker(coin)},
            "name": coin["name"],
            "age": milliseconds(coin["created"]),
            "cap": amount(coin["cap"]),
            "move": since_launch(coin["cap"], coin["first_cap"]),
            "curve": round(coin["progress"], 3),
            "volume": amount(coin["volume"]),
            "trades": coin["buys"] + coin["sells"],
            "sides": f"{coin['buys']}/{coin['sells']}",
            "last": milliseconds(coin["last"]),
        }
        for coin in ranking.get(order, [])
    ]


def coins(sync: nu.StrArg, coin_page: nu.StrArg) -> nu.Nu:
    """The table of the sync with this id. Each window has its order. ``coin_page`` is the id of the Page that shows one."""
    ranking, section = state(Market, sync).ranking, View.coins
    select, table = section.actions.order, section.table

    def ordered(order: nu.Ref) -> nu.Nu:
        rows = Rows(ranking.fallback({}), order, coin_page)

        def pick(picked: nu.StrArg) -> nu.Nu:
            sorted = table.set_sort(nu.Dict(COLUMN_OF)[order], "desc")
            return (
                order.set(picked) >> select.set(order) >> sorted >> table.set_rows(kv.atomic(rows))
            )

        by_column = nu.Dict(BY_COLUMN)
        return nu.ParallelAsync(
            follow(ranking.on_change(), rows, table.set_rows),
            nu.ReactEvery(select.on_change(), lambda said: pick(said["value"])),
            nu.ReactEvery(table.on_sort(), lambda said: pick(by_column[said["sort_column"]])),
        )

    return ui.boot(section) >> nu.let(ordered, order="newest")


COINS = Spec("coins", "0.1.0", coins)
