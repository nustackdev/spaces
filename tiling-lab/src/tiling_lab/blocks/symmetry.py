"""The seventeen wallpaper groups: one at work, what its generators say, a motif to draw, and all of them."""

from __future__ import annotations

from collections import Counter

import nu
import nustd.kv as kv
import nustd.ui as ui

from tiling_lab import draw, pictures, wallpaper
from tiling_lab.bench import lay_new
from tiling_lab.state import Lab

from ._drawing import answer, block, dial, follow


__all__ = ["SPECS"]


GROUPS = tuple(wallpaper.GROUPS)


# --- one group at work ---


class Tools(ui.Row):
    show = ui.CheckboxGroupRef.slot(
        options=[
            {"value": "tiles", "label": "Tiles"},
            {"value": "motif", "label": "Motif"},
            {"value": "symmetry", "label": "Symmetry elements"},
        ]
    )
    take = ui.ButtonRef.slot(
        label="Take this tiling to the workbench", icon="arrow-right", variant="outline"
    )


class Point(ui.Row):
    u = ui.SliderRef.slot(label="Point, across", min=0, max=1, step=0.01)
    v = ui.SliderRef.slot(label="Point, up", min=0, max=1, step=0.01)


class Lattice(ui.Row):
    stretch = ui.SliderRef.slot(label="Lattice, stretch", min=0.4, max=1.1, step=0.01)
    lean = ui.SliderRef.slot(label="Lattice, lean", min=45, max=90, step=1)


class PatternView(ui.Column):
    head = ui.HeadingRef.slot(size="h2", eyebrow="Wallpaper groups")
    image = ui.ImageRef.slot(alt="The pattern", aspect="1.45", fit="cover")
    tools = Tools.slot(justify="between", wrap=True)
    point = Point.slot(gap=5)
    lattice = Lattice.slot(gap=5)
    note = ui.TextRef.slot(tone="muted")


class Pattern(nu.Shape):
    view = PatternView.slot(gap=4)


def _tiling(group: str, u: float, v: float, stretch: float, lean: float) -> str:
    """The tiling as text, ``""`` when the point is on a symmetry and there is none."""
    try:
        return wallpaper.as_text(group, (u, v), stretch, lean)
    except ValueError:
        return ""


@answer
def _Pattern(
    group: str, u: float, v: float, stretch: float, lean: float, show: list, motif: list
) -> dict:
    drawn = draw.wallpaper(
        group,
        (u, v),
        stretch,
        lean,
        pictures.motif(motif),
        760,
        1.45,
        2.9,
        show="symmetry" in show,
        tiles="tiles" in show,
        motif="motif" in show,
    )
    lattice = wallpaper.GROUPS[group][0]
    return {
        "src": draw.uri(drawn),
        "group": group,
        "about": wallpaper.NOTES[group],
        "stretches": lattice in ("oblique", "rectangular", "rhombic"),
        "leans": lattice == "oblique",
        "text": _tiling(group, u, v, stretch, lean),
    }


def _place(lab: Lab) -> tuple[kv.Ref, ...]:
    """The group, the point and the lattice."""
    now = lab.symmetry
    return now.group, now.u, now.v, now.stretch, now.lean


def pattern(lab: Lab) -> nu.Nu:
    """Move the point and its tile follows, for every group."""
    view, now = Pattern.view, lab.symmetry
    tools, point, lattice = view.tools, view.point, view.lattice
    asked = (*_place(lab), now.show, now.motif)

    def show(said: nu.Ref) -> nu.Nu:
        return (
            view.image.set(said["src"])
            >> view.head.set_label(said["group"])
            >> view.head.set_subtitle(said["about"])
            >> tools.take.set_disabled(said["text"] == "")
            >> nu.IfDo(said["stretches"], lattice.display(), lattice.hide())
            >> nu.IfDo(said["leans"], lattice.lean.display(), lattice.lean.hide())
        )

    def take(said: nu.Ref) -> nu.Nu:
        told = "It is on the workbench now, as a periodic tiling you can edit."
        return lay_new(lab, said["text"], 5) >> view.note.set(told)

    return ui.boot(view) >> nu.ParallelAsync(
        follow(_Pattern, *asked, draw=show, note=view.note),
        nu.Reconcile(now.show.on_change(), tools.show.set(now.show)),
        nu.ReactEvery(tools.show.on_change(), lambda said: now.show.set(said["value"])),
        dial(point.u, now.u),
        dial(point.v, now.v),
        dial(lattice.stretch, now.stretch),
        dial(lattice.lean, now.lean),
        nu.ReactEvery(tools.take.on_click(), nu.let(take, said=_Pattern(*asked))),
    )


# --- what the generators say ---


class FactsView(ui.Column):
    head = ui.HeadingRef.slot(label="From the generators", level=3)
    table = ui.DataTableRef.slot(
        columns=[
            {"key": "what", "label": "Counted", "wrap": "wrap"},
            {"key": "value", "label": "Value", "wrap": "wrap"},
        ],
        variant="borderless",
        density="compact",
        label="The group",
    )
    note = ui.TextRef.slot(tone="muted")


class Facts(nu.Shape):
    view = FactsView.slot(gap=3)


@answer
def _Facts(group: str, u: float, v: float, stretch: float, lean: float) -> dict:
    lattice, copies, _ = wallpaper.GROUPS[group]
    elements = wallpaper.elements(group)
    centres = Counter(one.order for one in elements if one.order)
    # Lines that differ by a lattice step count once.
    lines = {
        (one.kind, one.along, (one.along[0] * one.at[1] - one.along[1] * one.at[0]) % 1)
        for one in elements
        if one.along
    }
    kinds = Counter(kind for kind, *_ in lines)
    turned = ", ".join(
        f"{count} of order {order}" for order, count in sorted(centres.items())[::-1]
    )
    rows = [
        ["Orbifold", wallpaper.signature(group)],
        ["Lattice", lattice],
        ["Copies in a cell", str(len(copies))],
        ["Rotation centres in a cell", turned or "none"],
        ["Mirrors and glides", f"{kinds['mirror']} and {kinds['glide']}" if lines else "none"],
    ]
    tile = wallpaper.dirichlet(group, (u, v), stretch, lean)
    if tile is not None:
        rows.append(["Tile", f"{len(tile[0])} sides"])
    return {"rows": rows}


def facts(lab: Lab) -> nu.Nu:
    view = Facts.view

    def show(said: nu.Ref) -> nu.Nu:
        return view.table.set_rows(said["rows"])

    return ui.boot(view) >> follow(_Facts, *_place(lab), draw=show, note=view.note)


# --- the motif ---


class MotifView(ui.Column):
    head = ui.HeadingRef.slot(
        label="Draw the motif", level=3, subtitle="Every copy in every pattern follows."
    )
    board = ui.SketchBoardRef.slot(
        width=300,
        height=220,
        tools=["pen", "line", "rect", "ellipse"],
        controls=["tools", "undo", "clear"],
        defaults={"size": 0.03},
        label="Motif",
    )
    key = ui.TextRef.slot(
        tone="muted",
        size="sm",
        value="Lens, triangle, square, hexagon: centres of order 2, 3, 4, 6. Solid lines are mirrors, "
        "dashed ones glides. Dotted gold is a lattice cell.",
    )


class Motif(nu.Shape):
    view = MotifView.slot(gap=3)


def motif(lab: Lab) -> nu.Nu:
    board, kept = Motif.view.board, lab.symmetry.motif
    # Not what was drawn here: setting it would forget what the board can undo.
    show = nu.IfDo(nu.Object(board) != kept.extract(), board.set(kept.extract()))
    return ui.boot(Motif.view) >> nu.ParallelAsync(
        nu.Reconcile(kept.on_change(), show),
        nu.ReactEvery(board.on_change(), lambda said: kept.set(said["value"])),
    )


# --- all seventeen ---


class Foot(ui.Row):
    orbifold = ui.TextRef.slot(tone="muted", mono=True, size="sm")
    pick = ui.ButtonRef.slot(label="Show", size="sm", variant="outline")


class GroupCard(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.3", fit="cover")
    footer = Foot.slot(justify="between")


class GroupsView(ui.Column):
    head = ui.HeadingRef.slot(
        label="The seventeen", level=3, subtitle="There are no others: Fedorov 1891, Pólya 1924."
    )
    grid = ui.Grid.slot(GroupCard, min_cell_width=140, max_columns=6, gap=3)
    note = ui.TextRef.slot(tone="muted")


class Groups(nu.Shape):
    view = GroupsView.slot(gap=4)


@answer
def _Groups(motif: list) -> dict:
    return {"src": {group: pictures.swatch(group, motif) for group in GROUPS}}


def groups(lab: Lab) -> nu.Nu:
    """All with the same motif. Pick one to work with."""
    view, now = Groups.view, lab.symmetry

    def titled(group: str) -> nu.Nu:
        card, orbifold = view.grid[group], wallpaper.GROUPS[group][2]
        return card.set_title(group) >> card.footer.orbifold.set(orbifold)

    def show(said: nu.Ref) -> nu.Nu:
        return nu.Sequential(*(view.grid[one].media.set(said["src"][one]) for one in GROUPS))

    def pick(group: str) -> nu.Nu:
        return nu.ReactEvery(view.grid[group].footer.pick.on_click(), now.group.set(group))

    picks = {group: view.grid[group].footer.pick for group in GROUPS}
    mark = nu.Sequential(*(picks[one].set_disabled(now.group == one) for one in GROUPS))
    return (
        ui.boot(view)
        >> nu.Sequential(*map(titled, GROUPS))
        >> nu.ParallelAsync(
            follow(_Groups, now.motif, draw=show, note=view.note),
            nu.Reconcile(now.group.on_change(), mark),
            *map(pick, GROUPS),
        )
    )


SPECS = (
    block("symmetry.pattern", pattern),
    block("symmetry.facts", facts),
    block("symmetry.motif", motif),
    block("symmetry.groups", groups),
)
