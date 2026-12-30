"""The Block ``trades``: the newest trades of all coins."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..state import Market
from ..text import address, amount, milliseconds, ticker
from .follow import follow
from .links import coin_href


__all__ = ["SIDES", "TRADES", "column"]


#: How many are shown.
SHOWN = 30

#: The side of a trade as a badge.
SIDES = {"buy": {"label": "buy", "variant": "ok"}, "sell": {"label": "sell", "variant": "danger"}}


def column(key: str, label: str, width: int = 0, **more: object) -> dict:
    """A column of a table that keeps its order."""
    sized = {"width": width} if width else {}
    return {"key": key, "label": label, "sortable": False, **sized, **more}


COLUMNS = [
    column("age", "Age", 104, cell=ui.RelativeTimeRef.slot()),
    column("side", "Side", 84, cell=ui.BadgeRef.slot(size="sm")),
    column("coin", "Coin", 150, cell=ui.LinkRef.slot()),
    column("amount", "Amount, SOL", kind="number", align="end"),
    column("cap", "Market cap", 116, kind="number", align="end"),
    column("trader", "Trader", 116, hide_below=800),
]


class Trades(ui.Card):
    table = ui.DataTableRef.slot(
        columns=COLUMNS, row_key="number", density="compact", label="Trades"
    )


class View(nu.Shape):
    card = Trades.slot(title="Trades", subtitle="of all coins, newest first")


@nu.host
def Rows(trades: list[dict], page: str) -> list[dict]:  # noqa: N802
    return [
        {
            "number": str(trade["number"]),
            "age": milliseconds(trade["t"]),
            "side": SIDES[trade["side"]],
            "coin": {"href": coin_href(page, trade["mint"]), "label": ticker(trade)},
            "amount": amount(trade["amount"], 3),
            "cap": amount(trade["cap"]),
            "trader": address(trade["trader"]),
        }
        for trade in trades[:SHOWN]
    ]


def trades(sync: nu.StrArg, coin_page: nu.StrArg) -> nu.Nu:
    """The trades the sync with this id read last. ``coin_page`` is the id of the Page that shows a coin."""
    latest = state(Market, sync).latest
    read = Rows(latest.fallback([]), coin_page)
    return ui.boot(View.card) >> follow(latest.on_change(), read, View.card.table.set_rows)


TRADES = Spec("trades", "0.1.0", trades)
