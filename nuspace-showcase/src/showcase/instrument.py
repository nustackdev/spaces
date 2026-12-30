"""One thing and all about it, from the ui kit. Which one is in the address: ``?instrument=osprey``."""

from __future__ import annotations

from functools import partial

import nu
import nustd.ui as ui
from nucell.spec import Spec
from nuspace.page import on_params, params

from .observatory import INSTRUMENTS, instrument, night_labels, night_series, plan, sky
from .site import booked, links, site_recipes, toggle_booked


__all__ = ["RECIPES", "SPECS"]


#: The pill of an instrument, and of a row of its plan.
STATES = {
    "open": ("ok", "Open tonight"),
    "busy": ("warn", "Busy tonight"),
    "closed": ("neutral", "Down"),
}
TONES = {"Done": "ok", "Running": "info", "Queued": "neutral"}

COLUMNS = [
    {"key": "time", "label": "Time", "width": 80},
    {"key": "target", "label": "Target"},
    {"key": "program", "label": "Program", "hide_below": 640},
    {"key": "exposure", "label": "Exposure", "hide_below": 520},
    {"key": "status", "label": "Status", "cell": ui.StatusPillRef, "align": "end"},
]


def _draw(to: dict[str, str], id: str) -> nu.Nu:
    """The page of one instrument."""
    scope = instrument(id)
    root = ui.ContainerRef("instrument", props={"gap": 10})
    trail = ui.BreadcrumbRef.slot(
        items=[
            {"label": "Network", "href": to["dashboard"]},
            {"label": "Instruments", "href": to["catalog"]},
            {"label": scope["name"]},
        ]
    )
    drawn = [root.init(), root["trail"].to(trail).init()]

    # Its picture, beside what it is.
    hero = root["hero"].to(ui.GridRef.slot(cols=2, gap=10, align="center", stack_below=768))
    picture = ui.ImageRef.slot(
        src=sky(scope["seed"], scope["hue"], 960, 720),
        alt=f"The sky over {scope['site']} from {scope['name']}",
        fit="cover",
        aspect="4/3",
        radius="lg",
    )
    about = hero[0, 1].to(ui.ColumnRef.slot(gap=6))
    title = ui.HeadingRef.slot(
        label=scope["name"],
        level=1,
        size="3xl",
        eyebrow=f"{scope['kind']} at {scope['site']}",
        subtitle=scope["summary"],
    )
    tags = about["tags"].to(ui.RowRef.slot(gap=2, wrap=True))
    tone, label = STATES[scope["status"]]
    drawn += [
        hero[0, 0].to(picture).init(),
        about["title"].to(title).init(),
        tags["state"].to(ui.StatusPillRef.slot(tone=tone, label=label)).init(),
        tags["aperture"].to(ui.BadgeRef.slot(label=f"{scope['aperture']} aperture")).init(),
    ]
    facts = about["facts"].to(ui.GridRef.slot(max_columns=3, min_cell_width=120, gap=5))
    seeing = {"Median seeing": f"{scope['seeing']} arcsec", "In queue": str(scope["queue"])}
    for nr, (name, value) in enumerate({**scope["facts"], **seeing}.items()):
        fact = facts[nr].to(ui.ColumnRef.slot(gap=1))
        drawn += [
            fact[0].to(ui.TextRef.slot(value=name, size="xs", tone="muted")).init(),
            fact[1].to(ui.TextRef.slot(value=value, weight="semibold")).init(),
        ]
    closed = scope["status"] == "closed"
    actions = about["actions"].to(ui.RowRef.slot(gap=2))
    book = actions["book"].to(
        ui.ButtonRef.slot(label="Book time", icon="calendar", disabled=closed)
    )
    drawn.append(book.init())

    # Tonight. What is booked is its last row.
    section = root["plan"].to(
        ui.PageSectionRef.slot(
            title="Tonight's plan", description="From dusk to dawn, in the time of the site."
        )
    )
    table = section[0].to(
        ui.DataTableRef.slot(columns=COLUMNS, row_key="time", label="Tonight's plan")
    )
    drawn.append(table.init())
    rows = [
        {**row, "status": {"label": row["status"], "tone": TONES[row["status"]]}}
        for row in plan(scope)
    ]
    yours = {
        "time": "Next",
        "target": "Your request",
        "program": "Booked by you",
        "exposure": "To be planned",
        "status": {"label": "Queued", "tone": "neutral"},
    }

    # The sky lately, beside the last frames.
    lower = root["lower"].to(ui.GridRef.slot(cols=2, gap=8, stack_below=768))
    section = lower[0, 0].to(
        ui.PageSectionRef.slot(title="Seeing", description="Last 30 nights, arcsec")
    )
    chart = ui.LineChart.slot(x_type="category", area=True, smooth=True, height=300, y_min=0.4)
    nights = night_series(scope["seed"] - 2, scope["seeing"] + 0.05, 0.25, places=2)
    points = [
        [night, max(0.45, value)] for night, value in zip(night_labels(), nights, strict=True)
    ]
    drawn.append(section[0].to(chart).set(points))

    section = lower[0, 1].to(
        ui.PageSectionRef.slot(title="Recent frames", description="Raw, before calibration")
    )
    frames = section[0].to(ui.GridRef.slot(max_columns=2, min_cell_width=120, gap=3))
    for nr, hue in enumerate(("violet", "blue", "rose", "teal")):
        src = sky(scope["seed"] * 10 + nr, hue, 480, 300)
        frame = ui.ImageRef.slot(src=src, alt="", fit="cover", aspect="16/10", radius="md")
        drawn.append(frames[nr].to(frame).init())

    # The others.
    drawn.append(root["rule"].to(ui.SeparatorRef).init())
    more = root["more"].to(ui.PageSectionRef.slot(title="More on the network"))
    every = ui.LinkRef.slot(
        label="Every instrument", href=to["catalog"], variant="muted", arrow=True
    )
    drawn.append(more.actions[0].to(every).init())
    tiles = more[0].to(ui.GridRef.slot(max_columns=3, min_cell_width=220, gap=3))
    others = (one for one in INSTRUMENTS if one is not scope)
    for one in others:
        tile = ui.PageLinkRef.slot(
            href=f"{to['instrument']}?instrument={one['id']}",
            title=one["name"],
            icon="target",
            description=one["summary"],
            meta=f"{one['aperture']} {one['kind'].lower()}, {one['site']}",
            variant="tile",
        )
        drawn.append(tiles[one["id"]].to(tile).init())
    defaults = ui.PageLinkRef.slot(
        href=to["settings"],
        title="Observing defaults",
        icon="settings",
        description="What every new request on the network starts with.",
        variant="tile",
    )
    drawn.append(tiles["defaults"].to(defaults).init())

    ids, change = booked()

    def show(mine: nu.Ref) -> nu.Nu:
        look = book.set(
            nu.If(mine, "Cancel booking", "Book time"),
            variant=nu.If(mine, "secondary", "primary"),
            icon=nu.If(mine, "x", "calendar"),
        )
        return look >> table.set_rows(nu.If(mine, [*rows, yours], rows))

    return nu.Sequential(
        *drawn,
        nu.ParallelAsync(
            nu.ReactEvery(book.on_click(), toggle_booked(scope["id"])),
            nu.Reconcile(change, nu.let(show, mine=ids.contains(scope["id"]))),
        ),
    )


def page() -> nu.Nu:
    """The page of the instrument in the address, drawn anew when that is another one."""
    pages = {one["id"]: links(partial(_draw, id=one["id"])) for one in INSTRUMENTS}
    shown = nu.SwitchDo(
        params().get_item("instrument", ""), pages, links(partial(_draw, id="kestrel"))
    )
    return nu.ReactLatest(on_params(), ui.Clear() >> shown, initial=True)


SPECS = (Spec("instrument", "0.1.0", page),)

RECIPES = site_recipes(
    *SPECS,
    "One page from the ui kit for many things. The address says which one it is about.",
    title="Instrument",
    icon="lucide:star",
)
