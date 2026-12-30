"""The Blocks of the Page ``monitor``: ``sync.health``, ``sync.charts`` and ``sync.errors``.

They show the sync at work, not the market.
"""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.time
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..state import Market
from ..text import milliseconds
from .follow import follow
from .tiles import Tile, set_tiles
from .trades import column


__all__ = ["SYNC_CHARTS", "SYNC_ERRORS", "SYNC_HEALTH"]


# --- health ---


class HealthView(nu.Shape):
    tiles = ui.Grid.slot(Tile.slot(size="sm"), max_columns=4, min_cell_width=130, gap=3)


@nu.host
def Health(stats: dict) -> list[list]:  # noqa: N802
    if not stats:
        return []
    total = stats["totals"]
    rate = dict.fromkeys(("blocks", "trades", "latency", "errors"), 0) | stats["rates"]
    tiles = {
        "blocks": ("Blocks a second", f"{rate['blocks']:.2f}", f"{total['blocks']:,} in all"),
        "trades": ("Trades a second", f"{rate['trades']:.1f}", f"{total['trades']:,} in all"),
        "transactions": (
            "Transactions read",
            f"{total['transactions']:,}",
            "every one, in every block",
        ),
        "lag": ("Behind the tip", f"{stats['lag']:,}", "slots"),
        "latency": ("RPC latency", f"{rate['latency']:,.0f} ms", "a call, on average"),
        "calls": ("RPC calls", f"{total['calls']:,}", stats["rpc"]),
        "errors": ("Errors", f"{total['errors']:,}", f"{rate['errors']:.0f} a minute now"),
        "coins": ("Coins", f"{stats['coins']:,}", "followed now"),
    }
    return [[key, *shown, "flat"] for key, shown in tiles.items()]


def health(sync: nu.StrArg) -> nu.Nu:
    """What the sync with this id does by the second, and did in all."""
    stats, tiles = state(Market, sync).stats, HealthView.tiles
    return ui.boot(tiles) >> follow(
        stats.on_change(), Health(stats.fallback({})), lambda now: set_tiles(tiles, now)
    )


# --- charts ---


#: What one can look at, in seconds. 0 is all there is.
WINDOWS = [
    {"value": "1800", "label": "Last 30 minutes"},
    {"value": "7200", "label": "Last 2 hours"},
    {"value": "0", "label": "Since the start"},
]

#: Points read, however long the window is, and points drawn. Each of those is a mean of its part of the window.
READ, DRAWN = 2000, 120

TIME = {"xAxis": {"type": "time"}, "animation": False}

#: Two lines whose values are far apart, so the second has an axis of its own.
TWO = TIME | {
    "yAxis": [
        {"type": "value", "scale": True},
        {"type": "value", "scale": True, "splitLine": {"show": False}},
    ],
    "series": [{}, {"yAxisIndex": 1}],
}


class Speed(ui.Card):
    chart = ui.LineChart.slot(
        ["blocks a second", "trades a second"], x_type="time", height=220, option=TWO
    )


class Flow(ui.Card):
    chart = ui.LineChart.slot(
        ["launches a minute", "SOL a minute"], x_type="time", height=220, option=TWO
    )


class Lag(ui.Card):
    chart = ui.AreaChart.slot(x_type="time", height=220, option=TIME)


class Line(ui.Card):
    chart = ui.LineChart.slot(x_type="time", height=220, option=TIME)


class Charts(ui.Grid):
    speed = Speed.slot(title="Blocks and trades", size="sm")
    flow = Flow.slot(title="Launches and volume", size="sm")
    lag = Lag.slot(title="Slots behind the tip", size="sm")
    latency = Line.slot(title="RPC latency, ms", size="sm")
    errors = Line.slot(title="Errors a minute", size="sm")


class Window(ui.Row):
    seconds = ui.SelectRef.slot(options=WINDOWS, value="1800")


class OverTime(ui.PageSection):
    actions = Window.slot()
    charts = Charts.slot(max_columns=3, min_cell_width=320, gap=4)


class ChartsView(nu.Shape):
    section = OverTime.slot(title="Over time")


@nu.host
def Series(points: list[tuple[int, dict]]) -> dict:  # noqa: N802
    """The data of each chart, from points in any order."""
    if not points:
        return {}
    times = [at for at, _ in points]
    # Parts of whole multiples of a length, so that a point that is drawn stays where it is.
    length = max(5, -(-(max(times) - min(times)) // DRAWN))
    parts: dict[int, list[dict]] = {}
    for at, rates in points:
        parts.setdefault(at // length * length, []).append(rates)

    def line(what: str) -> list[list]:
        return [
            [at * 1000, round(sum(rates[what] for rates in part) / len(part), 3)]
            for at, part in sorted(parts.items())
        ]

    return {
        "speed": {"blocks a second": line("blocks"), "trades a second": line("trades")},
        "flow": {"launches a minute": line("launches"), "SOL a minute": line("volume")},
        "lag": line("lag"),
        "latency": line("latency"),
        "errors": line("errors"),
    }


def charts(sync: nu.StrArg) -> nu.Nu:
    """The same over time. Each window picks how far back."""
    metrics, section = state(Market, sync).metrics, ChartsView.section
    select = section.actions.seconds

    def show(now: nu.Ref) -> nu.Nu:
        drawn = nu.Sequential(
            *(
                getattr(section.charts, name).chart.set(now[name])
                for name in ("speed", "flow", "lag", "latency", "errors")
            )
        )
        return nu.IfDo(nu.Dict(now).len() > 0, drawn)

    def over(seconds: nu.Ref) -> nu.Nu:
        begin = nu.If(seconds > 0, nu.int(nustd.time.time()) - seconds, 0)
        read = Series(nu.If(metrics.exists(), metrics.sample(READ, begin=begin), []))
        picked = seconds.set(nu.int(select)) >> nu.let(show, now=kv.atomic(read))
        return nu.ParallelAsync(
            follow(metrics.on_change(), read, show, rest=5.0),
            nu.ReactEvery(select.on_change(), picked),
        )

    return ui.boot(section) >> nu.let(over, seconds=1800)


# --- errors ---


class ErrorsCard(ui.Card):
    table = ui.DataTableRef.slot(
        columns=[
            column("when", "When", 120, cell=ui.RelativeTimeRef.slot()),
            column("call", "Call", 170),
            column("slot", "Slot", 130, kind="number", align="end", hide_below=640),
            column("message", "What happened", wrap="truncate"),
        ],
        row_key="key",
        density="compact",
        label="Errors",
    )


class ErrorsView(nu.Shape):
    card = ErrorsCard.slot(
        title="Errors",
        subtitle="newest first",
        caption="After an error the sync waits, a second at first and twice as long each time, up to 30, until a call goes well.",
    )


@nu.host
def ErrorRows(errors: list[dict]) -> list[dict]:  # noqa: N802
    return [
        {
            "key": str(at),
            "when": milliseconds(error["t"]),
            "call": error["call"],
            "slot": f"{error['slot']:,}" if error["slot"] else "",
            "message": error["message"],
        }
        for at, error in enumerate(errors)
    ]


def errors(sync: nu.StrArg) -> nu.Nu:
    """The last calls of the sync with this id that failed."""
    kept = state(Market, sync).errors
    return ui.boot(ErrorsView.card) >> follow(
        kept.on_change(), ErrorRows(kept.fallback([])), ErrorsView.card.table.set_rows
    )


SYNC_HEALTH = Spec("sync.health", "0.1.0", health)
SYNC_CHARTS = Spec("sync.charts", "0.1.0", charts)
SYNC_ERRORS = Spec("sync.errors", "0.1.0", errors)
