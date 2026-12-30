"""The front of the studio: its Pages, the numbers, and what goes on."""

from __future__ import annotations

import nu
import nustd.ui as ui
from design_studio.design import checks
from design_studio.design.tokens import COLORS, SCALARS, changed
from design_studio.edits import describe
from design_studio.studio import Studio, in_studio, live
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nuspace.page import is_page


__all__ = ["ACTIVITY", "CONTENTS", "NUMBERS"]


# --- the Pages ---


def contents() -> nu.Nu:
    """A tile for each Page in this one, with its attribute ``about``."""
    grid = ui.GridRef("pages").to(ui.GridRef.slot(max_columns=4, min_cell_width=180, gap=3))
    page = Cell.from_id(Here.cell).parent()

    def tile(id: nu.Ref) -> nu.Nu:
        cell = Cell.from_id(id)
        return (
            grid[id]
            .to(ui.PageLinkRef.slot(variant="tile"))
            .set(
                href=nu.Str("/c") + cell.path(),
                title=cell.name.replace("-", " ").capitalize(),
                icon=cell.attributes.get_item("icon", ""),
                description=cell.attributes.get_item("about", ""),
            )
        )

    tiles = ui.boot(grid) >> page.children().filter(is_page).each(tile)
    return nu.Reconcile(page.on_children_change(), tiles)


# --- the numbers ---


LABELS = {
    "tokens": "Tokens",
    "changed": "Changed",
    "checks": "Checks passing",
    "failing": "Failing",
    "proposals": "Proposals",
    "release": "Last release",
}


class NumberCard(ui.Card):
    """One of them."""

    stat = ui.StatRef.slot()


@nu.host
def _Numbers(tokens: dict[str, str], proposals: list, releases: list) -> dict[str, str]:  # noqa: N802
    said = checks.summary(tokens)
    return {
        "tokens": str(len(COLORS) * 2 + len(SCALARS)),
        "changed": str(len(changed(tokens))),
        "checks": f"{said['total'] - said['fail']} of {said['total']}",
        "failing": str(said["fail"]),
        "proposals": str(len(proposals)),
        "release": releases[-1]["version"] if releases else "none yet",
    }


def numbers() -> nu.Nu:
    """How the system stands."""
    grid = ui.GridRef("numbers").to(
        ui.GridRef.slot(NumberCard.slot(size="sm"), max_columns=6, min_cell_width=120, gap=3)
    )

    def draw(seen: nu.Ref) -> nu.Nu:
        shown = (grid[key].stat.set(seen[key], label=label) for key, label in LABELS.items())
        return nu.Sequential(*shown)

    def program(studio: Studio) -> nu.Nu:
        kept = (studio.tokens, studio.proposals, studio.releases)
        places = nu.Sequential(*(grid[key].init() for key in LABELS))
        return ui.boot(grid) >> places >> live(draw, _Numbers(*kept), *kept)

    return in_studio(program)


# --- what goes on ---


class ActivityCard(ui.Card):
    """A line for each thing that happened."""

    lines = ui.ColumnRef.slot(ui.LineRef, gap=0, max_height=320, scroll="y")


class View(nu.Shape):
    """What the activity draws."""

    card = ActivityCard.slot(
        title="Activity", subtitle="Edits, proposals, decisions and releases, newest first"
    )


@nu.host
def _Happened(history: list, proposals: list, decided: list, releases: list) -> list[dict]:  # noqa: N802
    lines = [(e["at"], e["who"], f"{e['what']}: {describe(e['changes'])}") for e in history]
    lines += [(p["at"], p["who"], f"proposed {p['title']}") for p in proposals]
    lines += [(p["at"], p["who"], f"{p['title']}, {p['verdict']}") for p in decided]
    lines += [(r["at"], "Releases", f"cut {r['version']}, {r['files']} files") for r in releases]
    lines.sort(key=lambda line: -line[0])
    return [{"at": at * 1000, "who": who, "what": what} for at, who, what in lines[:30]]


def activity() -> nu.Nu:
    """The last things that happened in the studio."""
    card = View.card

    def line(numbered: nu.Ref) -> nu.Nu:
        at, said = card.lines[nu.Int(numbered[0])], numbered[1]
        return (
            at[0].to(ui.TextRef.slot(weight="medium")).set(said["who"])
            >> at[1].to(ui.TextRef).set(said["what"])
            >> at[2].to(ui.RelativeTimeRef).set(said["at"])
        )

    def draw(seen: nu.Ref) -> nu.Nu:
        lines = nu.List(seen)
        return nu.ForEachDo(nu.Enumerate(lines), line) >> card.lines.truncate(lines.len())

    def program(studio: Studio) -> nu.Nu:
        kept = (studio.history, studio.proposals, studio.decided, studio.releases)
        return ui.boot(card) >> live(draw, _Happened(*kept), *kept)

    return in_studio(program)


CONTENTS = Spec("contents", "0.1.0", contents)
NUMBERS = Spec("numbers", "0.1.0", numbers)
ACTIVITY = Spec("activity", "0.1.0", activity)
