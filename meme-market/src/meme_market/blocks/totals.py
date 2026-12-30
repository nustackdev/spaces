"""The Block ``totals``: the market in eight numbers."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..state import Market
from ..text import amount, percent
from .follow import follow
from .tiles import Tile, set_tiles


__all__ = ["TOTALS"]


class View(nu.Shape):
    tiles = ui.Grid.slot(Tile.slot(size="sm"), max_columns=4, min_cell_width=130, gap=3)


@nu.host
def Totals(stats: dict) -> list[list]:  # noqa: N802
    """The tiles, from what the sync says of itself."""
    if not stats:
        return []
    total, rate = (
        stats["totals"],
        {"launches": 0, "trades": 0, "volume": 0, "blocks": 0} | stats["rates"],
    )
    buys, sells, lag = total["buys"], total["sells"], stats["lag"]
    share = buys / max(1, buys + sells)

    def up(what: str) -> str:
        return "up" if rate[what] else "flat"

    return [
        ["coins", "Coins", f"{stats['coins']:,}", "followed now", "flat"],
        [
            "launches",
            "Launches",
            f"{total['launches']:,}",
            f"{rate['launches']:.1f} a minute",
            up("launches"),
        ],
        [
            "trades",
            "Trades",
            f"{total['trades']:,}",
            f"{rate['trades']:.1f} a second",
            up("trades"),
        ],
        [
            "volume",
            "Volume, SOL",
            amount(total["volume"]),
            f"{amount(rate['volume'])} a minute",
            up("volume"),
        ],
        [
            "buys",
            "Buys",
            percent(share),
            f"{buys:,} buys, {sells:,} sells",
            "up" if share >= 0.5 else "down",
        ],
        [
            "graduations",
            "Graduations",
            f"{total['graduations']:,}",
            f"{total['migrations']:,} moved to the AMM",
            "flat",
        ],
        [
            "blocks",
            "Blocks read",
            f"{total['blocks']:,}",
            f"{rate['blocks']:.1f} a second",
            up("blocks"),
        ],
        ["lag", "Behind the tip", f"{lag:,}", "slots", "down" if lag > 20 else "flat"],
    ]


def totals(sync: nu.StrArg) -> nu.Nu:
    """The totals of the sync with this id."""
    stats = state(Market, sync).stats
    read = Totals(stats.fallback({}))
    return ui.boot(View.tiles) >> follow(
        stats.on_change(), read, lambda now: set_tiles(View.tiles, now)
    )


TOTALS = Spec("totals", "0.1.0", totals)
