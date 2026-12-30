"""The Block ``trades-chart``: the last few hundred trades as dots, by their size."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..state import Market
from ..text import amount, ticker
from .follow import follow


__all__ = ["TRADES_CHART"]


#: One after another from left to right, and up by their size.
OPTION = {
    "xAxis": {
        "min": "dataMin",
        "max": "dataMax",
        "splitLine": {"show": False},
        "axisLabel": {"show": False},
    },
    "yAxis": {"type": "log", "min": 0.001, "axisLabel": {"formatter": "{value} SOL"}},
    "series": [
        {"itemStyle": {"color": "var(--status-ok)", "opacity": 0.7}},
        {"itemStyle": {"color": "var(--status-danger)", "opacity": 0.7}},
    ],
    "tooltip": {"formatter": "{b}"},
    "animation": False,
}


class Trades(ui.Card):
    chart = ui.ScatterChart.slot(
        ["buys", "sells"], symbol_size=7, height=260, legend=True, option=OPTION
    )


class View(nu.Shape):
    card = Trades.slot(title="The last few hundred trades", subtitle="in SOL, one after another")


@nu.host
def Dots(trades: list[dict]) -> dict[str, list]:  # noqa: N802
    def dots(side: str) -> list[dict]:
        return [
            {
                "value": [trade["number"], round(trade["amount"], 4)],
                "name": f"{ticker(trade)}  {amount(trade['amount'])} SOL",
            }
            for trade in reversed(trades)
            if trade["side"] == side and trade["amount"] > 0
        ]

    return {"buys": dots("buy"), "sells": dots("sell")}


def trades_chart(sync: nu.StrArg) -> nu.Nu:
    """The trades the sync with this id read last."""
    latest = state(Market, sync).latest
    return ui.boot(View.card) >> follow(
        latest.on_change(), Dots(latest.fallback([])), View.card.chart.set
    )


TRADES_CHART = Spec("trades-chart", "0.1.0", trades_chart)
