"""Tiles that never repeat: the spectre with its edges pulled apart, Wang tiles, and the sets by year."""

from __future__ import annotations

import nu
import numpy as np
import nustd.ui as ui
from nucell_std.state import state

from tiling_lab import atlas, pictures, search
from tiling_lab.bench import lay_new
from tiling_lab.families import spectre_text
from tiling_lab.state import Lab, page_url

from ._drawing import answer, block, dial, follow


__all__ = ["SPECS"]


# --- the spectre ---

#: The tilings on the way, by the angle.
STOPS = {
    0: ("Comets", "comets with a few chevrons"),
    30: ("Turtles", "turtles with a few hats"),
    45: ("Spectre", "the spectre"),
    60: ("Hats", "hats with a few turtles"),
    90: ("Chevrons", "chevrons with a few comets"),
}


class SpectreView(ui.Column):
    head = ui.HeadingRef.slot(
        label="One tiling, many tiles",
        size="h2",
        eyebrow="Aperiodic monotiles",
        subtitle="Every corner of the spectre tiling is a sum of unit steps in twelve directions. Stretch the "
        "six even directions by one length and the six odd ones by another, and the same tiling is made of "
        "hats and turtles. Drag to go through all of them.",
    )
    image = ui.ImageRef.slot(alt="The tiling at this ratio", aspect="1.7", fit="cover")
    angle = ui.SliderRef.slot(
        min=0, max=90, step=0.5, label="Balance of the two edge lengths, as an angle", value=45
    )
    stops = ui.Row.slot(
        ui.ButtonRef.slot(size="sm", variant="ghost"), justify="between", wrap=True, gap=1
    )
    note = ui.TextRef.slot(tone="secondary")
    take = ui.ButtonRef.slot(
        label="Take this one to the workbench", icon="arrow-right", variant="outline"
    )


class Spectre(nu.Shape):
    view = SpectreView.slot(gap=4)


@answer
def _Spectre(angle: float) -> dict:
    src, p = pictures.spectre(angle)
    ratio = f"1 : {np.tan(np.radians(angle)):.3f}" if angle < 90 else "0 : 1"
    stop = next((name for at, (_, name) in STOPS.items() if abs(at - angle) < 0.6), "")
    between = "Two tiles, Tile(a, b) and Tile(b, a), no longer congruent."
    odd = f"{100 * np.mean(p.t == 1):.1f}% of the {len(p)} tiles are turned by an odd multiple of 30°, in gold."
    note = f"Edges in the ratio {ratio}. {f'This is {stop}.' if stop else between} {odd}"
    return {"src": src, "note": note}


_SpectreText = nu.host(spectre_text, name="SpectreText")


def spectre(lab: Lab) -> nu.Nu:
    """One tiling, all its shapes, live."""
    view, angle = Spectre.view, lab.aperiodic.angle

    def show(said: nu.Ref) -> nu.Nu:
        return view.image.set(said["src"])

    def stop(at: int) -> nu.Nu:
        return nu.ReactEvery(view.stops[f"at-{at}"].on_click(), angle.set(float(at)))

    labels = (view.stops[f"at-{at}"].set_label(label) for at, (label, _) in STOPS.items())
    told = "It is on the workbench, with its edge lengths in the text."
    take = lay_new(lab, _SpectreText(angle), 3) >> view.note.set(told)
    return (
        ui.boot(view)
        >> nu.Sequential(*labels)
        >> nu.ParallelAsync(
            follow(_Spectre, angle, draw=show, note=view.note),
            dial(view.angle, angle),
            *map(stop, STOPS),
            nu.ReactEvery(view.take.on_click(), take),
        )
    )


# --- Wang tiles ---

_STRIPES = """\
name A periodic set
wang
tile 1: a c a b
tile 2: a b a c
tile 3: b b a c
tile 4: a c b b
"""

#: By key: what it is called, what is said of it, and its text.
SETS = {
    "jeandel-rao": (
        "Jeandel-Rao, 11",
        "Eleven tiles in four colours. Jeandel and Rao showed by computer that ten are never enough, so this is "
        "as small as an aperiodic set can be.",
        atlas.JEANDEL_RAO,
    ),
    "kari-culik": (
        "Kari-Culik, 13",
        "Read a row as a real number, by the average of its colours. Going up divides by 3 or doubles. Since no "
        "product of 2s and 1/3s is 1, no column repeats.",
        atlas.KARI_CULIK,
    ),
    "periodic": (
        "A periodic one, 4",
        "Made up here to have something that fails the test: its colours b and c take turns.",
        _STRIPES,
    ),
}


class WangButtons(ui.Row):
    ask = ui.ButtonRef.slot(label="Look for a period", icon="search")
    take = ui.ButtonRef.slot(
        label="Take the set to the workbench", icon="arrow-right", variant="outline"
    )


class WangSide(ui.Column):
    about = ui.TextRef.slot(tone="secondary")
    tiles = ui.ImageRef.slot(alt="The tiles", aspect="2")
    buttons = WangButtons.slot(gap=2, wrap=True)
    note = ui.TextRef.slot()
    table = ui.DataTableRef.slot(
        columns=[
            {"key": "period", "label": "Vertical period"},
            {"key": "answer", "label": "Is there a tiling with it?"},
        ],
        density="compact",
        label="Periods",
    )


class WangBoth(ui.Row):
    image = ui.ImageRef.slot(alt="A filled square", aspect="1")
    side = WangSide.slot(gap=3)


class WangView(ui.Column):
    head = ui.HeadingRef.slot(
        label="Wang tiles",
        level=2,
        subtitle="Squares that may not be turned. Sides that touch must have the same colour.",
    )
    pick = ui.SegmentedControlRef.slot(
        options=[{"value": key, "label": label} for key, (label, *_) in SETS.items()]
    )
    both = WangBoth.slot(gap=6, align="start", grow={"image": 1, "side": 1}, stack_below=700)
    note = ui.TextRef.slot(tone="muted")


class Wang(nu.Shape):
    view = WangView.slot(gap=4)


@answer
def _Wang(key: str) -> dict:
    _, about, text = SETS[key]
    square = pictures.picture(text, 5, 1, 1.3)
    return {"about": about, "square": square, "tiles": pictures.tile_set(text)}


@nu.host
def _WangText(key: str) -> str:
    return SETS[key][2]


def wang(lab: Lab) -> nu.Nu:
    """A square filled by a solver, and small periods ruled out exactly."""
    view, key = Wang.view, lab.aperiodic.wang
    side = view.both.side
    text = _WangText(key)

    def show(said: nu.Ref) -> nu.Nu:
        drawn = side.about.set(said["about"]) >> side.tiles.set(said["tiles"])
        return drawn >> view.both.image.set(said["square"])

    def periods(cell: nu.Ref) -> nu.Nu:
        kept = state(search.Search, cell)

        def found(now: nu.Ref) -> nu.Nu:
            # Only what was found for the set that shows.
            of_this = now["text"] == now["shown"]
            answered = side.table.display() >> side.table.set_rows(now["rows"])
            told = side.note.set(nu.If(of_this, now["note"], ""))
            return told >> nu.IfDo(of_this, answered, side.table.hide())

        now = nu.Dict(kept.found).merge(nu.Dict.of(shown=text))
        changes = nu.OnAny(kept.found.on_change(), key.on_change())
        ask = side.buttons.ask
        return nu.ParallelAsync(
            nu.Reconcile(changes, nu.let(found, now=now)),
            nu.Reconcile(kept.searching.on_change(), ask.set_loading(kept.searching)),
            nu.ReactEvery(ask.on_click(), search.begin(cell, search.PERIOD, text)),
        )

    told = "The set is on the workbench. Take a tile out and see whether it still fills a square."
    take = lay_new(lab, text, 5) >> side.note.set(told)
    return ui.boot(view) >> nu.ParallelAsync(
        follow(_Wang, key, draw=show, note=view.note),
        nu.Reconcile(key.on_change(), view.pick.set(key)),
        nu.ReactEvery(view.pick.on_change(), lambda said: key.set(said["value"])),
        nu.let(periods, cell=search.beside()),
        nu.ReactEvery(side.buttons.take.on_click(), take),
    )


# --- the sets by year ---


def _link(label: str, href: str) -> dict[str, str]:
    return {"label": label, "href": href}


_HAT = "Smith, Myers, Kaplan, Goodman-Strauss"
_DISCRETE = "https://doi.org/10.1016"

#: Year, who, how many tiles, what it is, and where to read it.
BY_YEAR = [
    [1966, "Berger", "20,426 Wang tiles", "The first. It proves the domino problem undecidable.", _link("Memoirs AMS 66", "https://doi.org/10.1090/memo/0066")],
    [1971, "Robinson", "6, with turns and mirrors", "Squares with notched sides. A hierarchy of ever larger squares forces the rest.", _link("Inventiones 12", "https://doi.org/10.1007/BF01418780")],
    [1974, "Penrose", "2", "Kites and darts, or two rhombs, with matching rules.", _link("In the atlas here", "")],
    [1996, "Kari", "14 Wang tiles", "By arithmetic, with no hierarchy at all.", _link("Discrete Math. 160", f"{_DISCRETE}/0012-365X(95)00120-L")],
    [1996, "Culik", "13 Wang tiles", "Kari's idea with 2 and 1/3.", _link("Discrete Math. 160", f"{_DISCRETE}/S0012-365X(96)00118-5")],
    [2011, "Socolar, Taylor", "1, in pieces", "A single hexagonal tile, with rules that reach past its neighbours, or a tile that is not connected.", _link("arXiv 1003.4279", "https://arxiv.org/abs/1003.4279")],
    [2015, "Jeandel, Rao", "11 Wang tiles", "And a proof by computer that ten do not suffice.", _link("arXiv 1506.06492", "https://arxiv.org/abs/1506.06492")],
    [2023, _HAT, "1, with its mirror image", "The hat, and a continuum of tiles around it.", _link("arXiv 2303.10798", "https://arxiv.org/abs/2303.10798")],
    [2023, _HAT, "1", "The spectre. One tile, one hand, no period.", _link("arXiv 2305.17743", "https://arxiv.org/abs/2305.17743")],
]  # fmt: skip


@nu.host
def _Sets(atlas_url: str) -> list[list]:
    """:data:`BY_YEAR`, with the link to the atlas of this lab where there is no other."""
    here = {"href": atlas_url, "target": "_self"}
    return [[*row, link if link["href"] else link | here] for *row, link in BY_YEAR]


class SetsView(ui.Column):
    head = ui.HeadingRef.slot(label="How few tiles does it take?", level=2)
    table = ui.DataTableRef.slot(
        columns=[
            {"key": "year", "label": "Year", "width": 70},
            {"key": "who", "label": "Who", "wrap": "wrap", "width": 200},
            {"key": "size", "label": "Tiles", "wrap": "wrap", "width": 170},
            {"key": "how", "label": "", "wrap": "wrap"},
            {
                "key": "source",
                "label": "Source",
                "cell": ui.LinkRef.slot(target="_blank"),
                "sortable": False,
            },
        ],
        label="Aperiodic sets by year",
    )


class Sets(nu.Shape):
    view = SetsView.slot(gap=4)


def sets(lab: Lab) -> nu.Nu:
    """How few tiles it takes."""
    return ui.boot(Sets.view) >> Sets.view.table.set_rows(_Sets(page_url(lab, "substitution")))


SPECS = (
    block("aperiodic.spectre", spectre),
    block("aperiodic.wang", wang),
    block("aperiodic.sets", sets),
)
