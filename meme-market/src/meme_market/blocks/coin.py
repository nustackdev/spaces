"""The Block ``coin``: all there is of one coin, the one in the address of its Page.

One Page shows any coin, as ``?mint=...`` says, so nothing is made when somebody opens one, and each
window can have another. Each part follows the entries of its coin alone, which is as quick with
thousands of coins as with one.
"""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import on_params, params

from ..avatar import picture_of
from ..market import QUOTES
from ..state import Market, Settings
from ..text import address, amount, clock, milliseconds, price, since_launch, ticker
from .follow import follow
from .tiles import Tile, set_tiles
from .trades import SIDES, column


__all__ = ["COIN"]


# --- what it draws ---


class Name(ui.Row):
    title = ui.HeadingRef.slot(level=2)
    ticker = ui.BadgeRef.slot(size="sm")
    stage = ui.StatusPillRef.slot()


class Facts(ui.Row):
    when = ui.TextRef.slot(tone="muted", size="sm")
    ago = ui.RelativeTimeRef.slot()
    pair = ui.TextRef.slot(tone="muted", size="sm")


class About(ui.Column):
    name = Name.slot(gap=2, align="center", wrap=True)
    facts = Facts.slot(gap=1, align="center", wrap=True)
    mint = ui.TextRef.slot(tone="muted", size="sm", lines=1)
    links = ui.Row.slot(ui.LinkRef.slot(target="_blank", external=True), gap=4, wrap=True)


class Head(ui.Row):
    picture = ui.ImageRef.slot(width=112, height=112, radius="lg", fit="cover")
    about = About.slot(gap=2)


class HeadCard(ui.Card):
    head = Head.slot(
        gap=5,
        grow={"about": 1},
        basis={"picture": 112},
        align_self={"picture": "start"},
        stack_below=420,
    )


class CurveCard(ui.Card):
    gauge = ui.GaugeChart.slot(name="to graduation", value_format="{value}%", height=200)


class Numbers(ui.Row):
    tiles = ui.Grid.slot(Tile.slot(size="sm"), max_columns=3, min_cell_width=130, gap=3)
    curve = CurveCard.slot(title="To graduation", size="sm")


class ChartCard(ui.Card):
    candles = ui.CandlestickChart.slot(height=300, option={"animation": False})
    volume = ui.BarChart.slot(height=140, option={"animation": False})


class TradesCard(ui.Card):
    table = ui.DataTableRef.slot(
        columns=[
            column("time", "Time", 104),
            column("side", "Side", 84, cell=ui.BadgeRef.slot(size="sm")),
            column("amount", "Amount", kind="number", align="end"),
            column("coins", "Coins", kind="number", align="end", hide_below=640),
            column("cap", "Market cap", kind="number", align="end"),
            column("trader", "Trader", 116, hide_below=560),
        ],
        row_key="key",
        density="compact",
        label="Trades",
    )


class SidesCard(ui.Card):
    pie = ui.PieChart.slot(
        donut=True, height=240, colors=["var(--status-ok)", "var(--status-danger)"]
    )


class Traded(ui.Row):
    trades = TradesCard.slot(title="Trades")
    sides = SidesCard.slot(title="Buys and sells", subtitle="by volume")


class Coin(ui.Column):
    head = HeadCard.slot()
    numbers = Numbers.slot(
        gap=3, grow={"tiles": 2, "curve": 1}, basis={"tiles": 0, "curve": 0}, stack_below=720
    )
    progress = ui.ProgressRef.slot()
    chart = ChartCard.slot(title="Market cap")
    traded = Traded.slot(
        gap=3,
        align="start",
        grow={"trades": 2, "sides": 1},
        basis={"trades": 0, "sides": 0},
        stack_below=800,
    )


class View(nu.Shape):
    coin = Coin.slot(gap=3)
    empty = ui.EmptyStateRef.slot(icon="coins")


# --- what goes into it ---


def _unit(coin: dict, quotes: dict) -> tuple[str, int]:
    """The symbol and the decimals of what a coin is paired with."""
    return tuple(
        QUOTES.get(coin["quote"]) or quotes.get(coin["quote"]) or (address(coin["quote"]), 6)
    )


@nu.host
def Described(coin: dict, quotes: dict, own: bool) -> dict:  # noqa: N802
    """What coin it is, and where else to read of it."""
    title, symbol = coin["name"] or ticker(coin), ticker(coin)
    stage = (
        "moved to the AMM" if coin["pool"] else "graduated" if coin["complete"] else "on the curve"
    )
    links = {
        "coin": ("Solscan", "token", coin["mint"]),
        "creator": (f"creator {address(coin['creator'])}", "account", coin["creator"]),
        "pool": ("pool", "account", coin["pool"]),
        "launch": ("launch", "tx", coin["signature"]),
    }
    return {
        "picture": picture_of(coin, own),
        "title": title,
        # Only when it says more than the name does.
        "ticker": "" if symbol.lower() == title.lower() else f"${symbol.removeprefix('$')}",
        "stage": stage,
        "tone": "ok" if coin["complete"] else "info",
        "when": "launched" if coin["created"] else "first seen",
        "at": milliseconds(coin["created"] or coin["seen"]),
        "pair": f"·  paired with {_unit(coin, quotes)[0]}",
        "mint": coin["mint"],
        "links": [
            {"key": key, "label": label, "href": f"https://solscan.io/{kind}/{what}"}
            for key, (label, kind, what) in links.items()
            if what
        ],
    }


@nu.host
def Counted(coin: dict, quotes: dict) -> dict:  # noqa: N802
    """What it is worth, how it trades, and how far along its curve it is."""
    unit, decimals = _unit(coin, quotes)
    since = "launch" if coin["created"] else "first seen"
    move = f"{since_launch(coin['cap'], coin['first_cap'])} since {since}"
    in_curve = f"{amount(coin['real'][0] / 10**decimals)} {unit} in the curve"
    return {
        "tiles": [
            ["cap", "Market cap", f"{amount(coin['cap'])} {unit}", move, "flat"],
            ["price", "Price", f"{price(coin['price'])} {unit}", "", "flat"],
            ["volume", "Volume", f"{amount(coin['volume'])} {unit}", "", "flat"],
            ["trades", "Trades", f"{coin['buys'] + coin['sells']:,}", "", "flat"],
            ["sides", "Buys / sells", f"{coin['buys']:,} / {coin['sells']:,}", "", "flat"],
            ["traders", "Traders seen", f"{coin['traders']:,}", "", "flat"],
        ],
        "percent": round(100 * coin["progress"], 1),
        "progress": round(coin["progress"], 3),
        "caption": "graduated" if coin["complete"] else in_curve,
        "bought and sold": {"buys": round(coin["bought"], 4), "sells": round(coin["sold"], 4)},
    }


#: Seconds of a candle that a coin a few minutes old can have, so that its chart has more than one or two.
SHORT = (5, 10, 15, 30)


@nu.host
def Candles(trades: list[dict], candles: list[list]) -> dict:  # noqa: N802
    """The candles of a minute that are kept, or shorter ones from the trades while there are few."""
    size = 60
    if len(candles) < 12 and trades:
        span = trades[0]["t"] - trades[-1]["t"]
        size = next((size for size in SHORT if span <= 12 * size), 60)
    if size < 60:
        candles = []
        for trade in reversed(trades):
            at, cap = trade["t"] // size * size, trade["cap"]
            if not candles or candles[-1][0] != at:
                opened = candles[-1][2] if candles else cap
                candles.append([at, opened, opened, opened, opened, 0.0])
            last = candles[-1]
            last[2:] = [cap, min(last[3], cap), max(last[4], cap), last[5] + trade["amount"]]
    form = "%H:%M" if size == 60 else "%H:%M:%S"
    return {
        "about": f"a candle for each {'minute' if size == 60 else f'{size} seconds'}, the volume under it",
        "candles": [
            [clock(at, form), *(round(cap, 4) for cap in caps)] for at, *caps, _ in candles
        ],
        "volume": [[clock(at, form), round(volume, 4)] for at, *_, volume in candles],
    }


@nu.host
def TradeRows(trades: list[dict]) -> list[dict]:  # noqa: N802
    return [
        {
            "key": str(at),
            "time": clock(trade["t"]),
            "side": SIDES[trade["side"]],
            "amount": amount(trade["amount"], 4),
            "coins": amount(trade["coins"]),
            "cap": amount(trade["cap"]),
            "trader": address(trade["trader"]),
        }
        for at, trade in enumerate(trades)
    ]


# --- the parts, each as it follows its coin ---


def _head(sync: nu.StrArg, mint: nu.StrArg) -> nu.Nu:
    market, own = state(Market, sync), state(Settings, sync).pictures
    coin, quotes, view = market.coins[mint], market.quotes, View.coin.head.head
    name, facts, links = view.about.name, view.about.facts, view.about.links

    def link(one: nu.Ref) -> nu.Nu:
        return links[one["key"]].set(href=one["href"], label=one["label"])

    def draw(now: nu.Ref) -> nu.Nu:
        return (
            view.picture.set(now["picture"], alt=now["title"])
            >> name.title.set(now["title"])
            >> name.ticker.set(now["ticker"])
            >> nu.IfDo(now["ticker"] == "", name.ticker.hide(), name.ticker.display())
            >> name.stage.set(now["stage"], tone=now["tone"])
            >> facts.when.set(now["when"])
            >> facts.ago.set(now["at"])
            >> facts.pair.set(now["pair"])
            >> view.about.mint.set(now["mint"])
            >> nu.ForEachDo(now["links"], link)
        )

    change = nu.OnAny(coin.on_change(), quotes.on_change(), own.on_change())
    read = Described(coin, quotes.fallback({}), own.fallback(False))
    return follow(change, nu.If(coin.exists(), read, None), draw)


def _numbers(sync: nu.StrArg, mint: nu.StrArg) -> nu.Nu:
    market, view = state(Market, sync), View.coin
    coin, quotes = market.coins[mint], market.quotes

    def draw(now: nu.Ref) -> nu.Nu:
        return (
            set_tiles(view.numbers.tiles, now["tiles"])
            >> view.numbers.curve.gauge.set(now["percent"])
            >> view.progress.set(now["progress"], caption=now["caption"])
            >> view.traded.sides.pie.set(now["bought and sold"])
        )

    change = nu.OnAny(coin.on_change(), quotes.on_change())
    read = Counted(coin, quotes.fallback({}))
    return follow(change, nu.If(coin.exists(), read, None), draw)


def _chart(sync: nu.StrArg, mint: nu.StrArg) -> nu.Nu:
    market, card = state(Market, sync), View.coin.chart
    trades, candles = market.trades[mint], market.candles[mint]

    def draw(now: nu.Ref) -> nu.Nu:
        return (
            card.set_subtitle(now["about"])
            >> card.candles.set(now["candles"])
            >> card.volume.set(now["volume"])
        )

    return follow(candles.on_change(), Candles(trades.fallback([]), candles.fallback([])), draw)


def _trades(sync: nu.StrArg, mint: nu.StrArg) -> nu.Nu:
    trades = state(Market, sync).trades[mint]
    rows = View.coin.traded.trades.table.set_rows
    return follow(trades.on_change(), TradeRows(trades.fallback([])), rows)


def _nothing(label: str, why: str) -> nu.Nu:
    # The Page of a coin is inside the one that lists them.
    coins_page = nu.Str("/id/") + Cell.from_id(Here.cell).parent().parent().id
    said = View.empty.set(label, description=why)
    return ui.boot(View.empty) >> said >> View.empty.set_action("All coins", href=coins_page)


def coin(sync: nu.StrArg) -> nu.Nu:
    """The coin with the mint in the address, as the sync with this id knows it."""

    def shown(mint: nu.StrArg) -> nu.Nu:
        parts = nu.ParallelAsync(*(part(sync, mint) for part in (_head, _numbers, _chart, _trades)))
        gone = _nothing(
            "This coin is not followed",
            "Nobody traded it for some hours, so the sync let it go, or the sync never saw it.",
        )
        entry = state(Market, sync).coins[mint]
        return nu.ReconcileLatest(
            kv.atomic(entry.exists()),
            kv.atomic(entry.on_change()),
            lambda is_there: nu.IfDo(is_there, ui.boot(View.coin) >> parts, gone),
        )

    none = _nothing("No coin is picked", "Pick one in the list, and it shows here.")
    return nu.ReconcileLatest(
        params().get_item("mint", ""),
        on_params(),
        lambda mint: nu.IfDo(mint != "", shown(mint), none),
    )


COIN = Spec("coin", "0.1.0", coin)
