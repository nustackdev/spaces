"""A catalog from the ui kit: cards to search, to open and to book, under tabs."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec

from .observatory import INSTRUMENTS, sky
from .site import booked, links, site_recipes, toggle_booked


__all__ = ["RECIPES", "SPECS"]


#: How each state reads.
STATES = {
    "open": {"tone": "ok", "label": "Open"},
    "busy": {"tone": "warn", "label": "Busy"},
    "closed": {"tone": "neutral", "label": "Down"},
}

OPEN = [one for one in INSTRUMENTS if one["status"] == "open"]


def _card(card: ui.Ref, one: dict, page: str) -> tuple[nu.Nu, nu.Nu]:
    """One instrument: what draws its card, and what goes on in it."""
    footer = card.footer.to(ui.RowRef.slot(gap=2, justify="between"))
    book = footer["book"].to(
        ui.ButtonRef.slot(
            label="Book", icon="calendar", size="sm", disabled=one["status"] == "closed"
        )
    )
    queue = card["queue"].to(ui.TextRef.slot(tone="muted", size="xs"))
    picture = ui.ImageRef.slot(
        src=sky(one["seed"], one["hue"], 640, 360), alt="", fit="cover", aspect="16/9"
    )
    details = ui.ButtonRef.slot(
        label="Details", variant="secondary", size="sm", href=f"{page}?instrument={one['id']}"
    )
    drawn = nu.Sequential(
        card.media.to(picture).init(),
        card.actions[0].to(ui.StatusPillRef.slot(**STATES[one["status"]])).init(),
        card["about"].to(ui.TextRef.slot(value=one["summary"], tone="secondary", size="sm")).init(),
        queue.init(),
        footer["details"].to(details).init(),
        book.init(),
    )

    ids, change = booked()

    def show(mine: nu.Ref) -> nu.Nu:
        waiting = nu.str(nu.If(mine, one["queue"] + 1, one["queue"])) + " in queue"
        said = nu.If(one["status"] == "closed", "Queue paused", waiting)
        look = book.set(
            nu.If(mine, "Booked", "Book"),
            variant=nu.If(mine, "secondary", "primary"),
            icon=nu.If(mine, "check", "calendar"),
        )
        return queue.set(nu.Str(said) + f", seeing {one['seeing']} arcsec") >> look

    live = nu.ParallelAsync(
        nu.ReactEvery(book.on_click(), toggle_booked(one["id"])),
        nu.Reconcile(change, nu.let(show, mine=ids.contains(one["id"]))),
    )
    return drawn, live


def _draw(to: dict[str, str]) -> nu.Nu:
    root = ui.ContainerRef("catalog", props={"gap": 10})
    title = ui.HeadingRef.slot(
        label="Instruments",
        level=1,
        size="3xl",
        eyebrow="Meridian network",
        subtitle="Every telescope on the network. Book one, or open it for tonight's plan.",
    )
    head = root["head"].to(
        ui.RowRef.slot(align="end", gap=2, wrap=True, grow={"title": 1}, basis={"search": 280})
    )
    search = head["search"].to(ui.InputRef.slot(type="search", placeholder="Name, kind or site"))
    drawn = [root.init(), head["title"].to(title).init(), search.init()]

    tabs = root["tabs"].to(
        ui.TabsRef.slot(
            tabs=[
                {"id": "all", "label": f"All {len(INSTRUMENTS)}"},
                {"id": "open", "label": f"Open tonight {len(OPEN)}"},
                {"id": "down", "label": "Down 1"},
            ],
            active="all",
            variant="line",
        )
    )

    # All of them, as cards that line up whatever each one says.
    everything = tabs["all"].to(ui.ColumnRef)
    grid = everything["grid"].to(ui.GridRef.slot(max_columns=3, min_cell_width=260, gap=5))
    none = everything["none"].to(
        ui.EmptyStateRef.slot(icon="search", label="No instrument fits that")
    )
    live, shown = [], []
    for one in INSTRUMENTS:
        what = f"{one['aperture']} {one['kind'].lower()}, {one['site']}"
        card = grid[one["id"]].to(ui.CardRef.slot(title=one["name"], subtitle=what))
        card_drawn, goes_on = _card(card, one, to["instrument"])
        drawn.append(card_drawn)
        live.append(goes_on)
        shown.append((f"{one['name']} {what}".lower(), card))
    drawn += [none.init(), none.hide()]

    # Those that are open, a line each.
    rows = tabs["open"].to(ui.ColumnRef.slot(gap=1))
    for one in OPEN:
        link = ui.PageLinkRef.slot(
            href=f"{to['instrument']}?instrument={one['id']}",
            title=one["name"],
            icon="target",
            description=one["summary"],
            meta=one["site"],
        )
        drawn.append(rows[one["id"]].to(link).init())

    down = ui.EmptyStateRef.slot(
        icon="wrench",
        label="Merlin is down for a mirror recoat",
        description="Back on Friday. Its queue is paused, not dropped.",
    )
    drawn.append(tabs["down"].to(down).init())

    def find(said: nu.Ref) -> nu.Nu:
        typed = nu.Str(said["value"]).strip().lower()
        fits = [
            nu.IfDo(nu.Str(text).contains(typed), card.display(), card.hide())
            for text, card in shown
        ]
        any_fits = (
            nu.List([text for text, _ in shown])
            .iter()
            .map(lambda text: nu.Str(text).contains(typed))
            .any()
        )
        return (
            tabs.set_active("all")
            >> nu.Sequential(*fits)
            >> nu.IfDo(any_fits, none.hide(), none.display())
        )

    return nu.Sequential(*drawn, nu.ParallelAsync(nu.ReactEvery(search.on_input(), find), *live))


def catalog() -> nu.Nu:
    """The page."""
    return links(_draw)


SPECS = (Spec("catalog", "0.1.0", catalog),)

RECIPES = site_recipes(
    *SPECS,
    "Cards from the ui kit to search, open and book.",
    title="Catalog",
    icon="lucide:layers",
)
