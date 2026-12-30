"""A dashboard from the ui kit: numbers with sparklines over a board of charts. One control redraws them.

Each part is reached from what it is in, and named with ``.to(Kind)`` where it is put:
``root["head"]``, ``board[0, 0]``, ``card.actions[0]``.
"""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec

from .observatory import NIGHTS, SITES, night_labels, night_series
from .site import links, site_recipes


__all__ = ["RECIPES", "SPECS"]


#: The label, the number, how it changed, and what its sparkline is drawn from.
STATS = (
    ("Hours observed", "312", "+8.4%", "up", (101, 10.0, 3.0)),
    ("Requests in queue", "47", "-6", "down", (202, 50.0, 8.0)),
    ("Clear sky", "68%", "+4 pts", "up", (303, 64.0, 9.0)),
    ("Frames captured", "18.2k", "+1.1k", "up", (404, 600.0, 120.0)),
)

#: The title, what it was taken with, when, and on which instrument.
FRAMES = (
    ("M51, the Whirlpool", "Kestrel 2, 24 x 120 s, L R G B", "4 min ago", "kestrel"),
    ("NGC 7000, North America", "Osprey, H alpha, 36 x 300 s", "38 min ago", "osprey"),
    ("HD 209458 transit", "Falcon, photometry, 412 frames", "2 h ago", "falcon"),
    ("Active region 3912", "Kite, H alpha, 90 s burst", "Yesterday", "kite"),
)

#: Hours that were asked for, and that are scheduled.
PROGRAMS = [
    ["Transients", 64, 52],
    ["Exoplanets", 88, 71],
    ["Variable stars", 42, 40],
    ["Deep sky", 120, 64],
    ["Solar", 18, 18],
    ["Outreach", 26, 12],
]

KINDS = {"Reflector": 1840, "Refractor": 620, "Spectrograph": 910, "Solar": 260}

#: How many nights the charts can show, by what the control says.
RANGES = {"7 nights": 7, "14 nights": 14, "30 nights": NIGHTS}


def _by_night(nights: int, values: list[float], least: float = 0.0) -> list[list]:
    """The last nights, each with its value."""
    rows = zip(night_labels(), values, strict=True)
    return [[night, max(least, value)] for night, value in rows][-nights:]


def _hours(nights: int) -> dict[str, list[list]]:
    return {
        site: _by_night(nights, night_series(11 * nr, 2.6, 1.4)) for nr, site in enumerate(SITES, 1)
    }


def _seeing(nights: int) -> dict[str, list[list]]:
    return {
        "Atacama": _by_night(nights, night_series(5, 0.75, 0.25, places=2), 0.45),
        "La Palma": _by_night(nights, night_series(9, 1.0, 0.3, places=2), 0.45),
    }


def _draw(to: dict[str, str]) -> nu.Nu:
    root = ui.ContainerRef("dashboard", props={"max_width": "dashboard", "gap": 6})
    title = ui.HeadingRef.slot(
        label="Tonight",
        level=1,
        size="2xl",
        eyebrow="Meridian network",
        subtitle="Saturday, October 25. Eleven of fourteen sites are open.",
    )
    head = root["head"].to(ui.RowRef.slot(align="end", gap=2, wrap=True, grow={"title": 1}))
    nights = head["nights"].to(ui.SegmentedControlRef.slot(options=list(RANGES), value="30 nights"))
    request = ui.ButtonRef.slot(label="Request time", icon="plus", href=to["catalog"])
    drawn = [
        root.init(),
        head["title"].to(title).init(),
        nights.init(),
        head["request"].to(request).init(),
    ]

    # The numbers, as many to a row as there is room for.
    stats = root["stats"].to(ui.GridRef.slot(max_columns=4, min_cell_width=160, gap=4))
    for nr, (label, value, delta, trend, series) in enumerate(STATS):
        card = stats[nr].to(ui.CardRef.slot(size="sm"))
        spark = card.media.to(ui.Sparkline.slot(area=True, height=36))
        stat = ui.StatRef.slot(label=label, value=value, delta=delta, trend=trend)
        drawn += [spark.set(night_series(*series, n=14)), card[0].to(stat).init()]

    # A tall chart beside two that are stacked, and two more below:
    #
    #   [ hours    ][ kinds  ]
    #   [ hours    ][ seeing ]
    #   [ programs ][ frames ]
    board = root["board"].to(
        ui.GridRef.slot(cols="2fr 1fr", gap=4, span={(0, 0): {"rows": 2}}, stack_below=800)
    )

    card = board[0, 0].to(ui.CardRef.slot(title="Observing hours", subtitle="Per night, by site"))
    hours = card[0].to(
        ui.AreaChart.slot(
            SITES,
            x_type="category",
            stack=True,
            smooth=True,
            height=440,
            legend=True,
            y_format="{value} h",
        )
    )

    card = board[0, 1].to(ui.CardRef.slot(title="Time by instrument", subtitle="Hours this month"))
    donut = ui.PieChart.slot(donut=True, total_label="hours", labels=False, legend=True, height=176)
    drawn.append(card[0].to(donut).set(KINDS))

    card = board[1, 1].to(
        ui.CardRef.slot(title="Median seeing", subtitle="Arcsec, lower is sharper")
    )
    seeing = card[0].to(
        ui.LineChart.slot(
            ("Atacama", "La Palma"), x_type="category", smooth=True, height=150, y_min=0.4
        )
    )

    card = board[2, 0].to(
        ui.CardRef.slot(title="Queue by program", subtitle="Requested against scheduled hours")
    )
    bars = ui.BarChart.slot(
        ("Requested", "Scheduled"), height=248, legend=True, value_format="{value} h"
    )
    drawn.append(card[0].to(bars).set(PROGRAMS))

    card = board[2, 1].to(ui.CardRef.slot(title="Recent frames"))
    every = ui.LinkRef.slot(
        label="All instruments", href=to["catalog"], variant="muted", arrow=True
    )
    drawn.append(card.actions[0].to(every).init())
    frames = card[0].to(ui.ColumnRef.slot(gap=1))
    for nr, (name, how, when, by) in enumerate(FRAMES):
        link = ui.PageLinkRef.slot(
            href=f"{to['instrument']}?instrument={by}",
            title=name,
            icon="image",
            description=how,
            meta=when,
        )
        drawn.append(frames[nr].to(link).init())

    def show(said: nu.Ref) -> nu.Nu:
        redrawn = {
            name: hours.set(_hours(count)) >> seeing.set(_seeing(count))
            for name, count in RANGES.items()
        }
        return nu.SwitchDo(said["value"], redrawn)

    first = hours.set(_hours(NIGHTS)) >> seeing.set(_seeing(NIGHTS))
    return nu.Sequential(*drawn, first, nu.ReactEvery(nights.on_change(), show))


def dashboard() -> nu.Nu:
    """The page."""
    return links(_draw)


SPECS = (Spec("dashboard", "0.1.0", dashboard),)

RECIPES = site_recipes(
    *SPECS,
    "Numbers and charts from the ui kit, over 7, 14 or 30 nights.",
    title="Dashboard",
    icon="lucide:gauge",
)
