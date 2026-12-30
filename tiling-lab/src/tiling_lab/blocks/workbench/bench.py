"""The tiling that is worked on: its name and where to start from, its text, the patch, and one rule."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui

from tiling_lab import edits, pictures, report
from tiling_lab.atlas import BY_KEY, ENTRIES
from tiling_lab.bench import keep, lay, lay_new, undo
from tiling_lab.blocks._drawing import Stage, answer, block, follow, show_patch
from tiling_lab.lang import with_name
from tiling_lab.state import Lab


__all__ = ["SPECS"]


_Check = nu.host(edits.check, name="Check")


# --- its name, and where to start from ---

_SQUARE = """\
name New tiling
inflate 2
tile A: (0,0), (1,0), (1,1), (0,1)
rule A:
  A at (0,0)
  A at (1,0)
  A at (0,1)
  A at (1,1)
"""

#: In place of a key of the atlas.
SQUARE = "square"


class NameLine(ui.Row):
    name = ui.InlineEditRef.slot(label="Name", placeholder="Name it")
    start = ui.SelectRef.slot(
        options=[
            *({"value": known.key, "label": known.name} for known in ENTRIES),
            {"value": SQUARE, "label": "A square, to start plain"},
        ],
        placeholder="Start from a known one",
        searchable=True,
    )
    undo = ui.ButtonRef.slot(label="Undo", icon="undo-2", variant="ghost")
    save = ui.ButtonRef.slot(label="Save experiment", icon="bookmark")


class HeadView(ui.Column):
    title = ui.HeadingRef.slot(
        label="Workbench",
        size="h2",
        subtitle="Write a tiling, grow it, measure it, change it. Every known one can be laid here and altered.",
    )
    line = NameLine.slot(gap=2, wrap=True, basis={"start": 230}, grow={"name": 1, "start": 0})
    note = ui.TextRef.slot(tone="muted")


class Head(nu.Shape):
    view = HeadView.slot(gap=3)


@nu.host
def _Start(key: str) -> dict:
    if key == SQUARE:
        return {"text": _SQUARE, "steps": 4}
    return {"text": BY_KEY[key].text, "steps": BY_KEY[key].depth}


_Renamed = nu.host(with_name, name="Renamed")


def head(lab: Lab) -> nu.Nu:
    view, bench = Head.view, lab.bench
    line, name = view.line, view.line.name

    def start(said: nu.Ref) -> nu.Nu:
        laid = nu.let(
            lambda known: lay_new(lab, known["text"], known["steps"]), known=_Start(said["value"])
        )
        return laid >> view.note.set("")

    def rename(said: nu.Ref) -> nu.Nu:
        return lay(lab, _Renamed(bench.text, said["value"]))

    def kept(text: nu.Ref, steps: nu.Ref) -> nu.Nu:
        return keep(lab, text, steps) >> view.note.set("Saved with its measurements.")

    saved = nu.TryCatch(
        nu.let(kept, text=bench.text, steps=bench.steps),
        catch=lambda error: view.note.set(nu.str(error)),
    )
    save = line.save.set_loading(True) >> saved >> line.save.set_loading(False)
    return ui.boot(view) >> nu.ParallelAsync(
        nu.Reconcile(bench.text.on_change(), name.set(nu.Dict(_Check(bench.text))["name"])),
        nu.Reconcile(
            bench.past.on_change(), line.undo.set_disabled(nu.List(bench.past).len() == 0)
        ),
        nu.ReactEvery(line.start.on_change(), start),
        nu.ReactEvery(line.undo.on_click(), undo(lab)),
        nu.ReactEvery(line.save.on_click(), save),
        nu.ReactEvery(name.on_change(), rename),
    )


# --- its text ---

HELP = """\
| Write | For |
| --- | --- |
| `inflate phi` | a substitution, scaled by the golden ratio |
| `tile A: 0, 1, e(36)` | a tile by its corners, `e(36)` the unit vector at 36° |
| `rule A:` then `B at (1, 0) turn 72 flip` | what the inflated A is cut into, one piece a line |
| `seam A: 2` | do not draw the second edge, so two halves look whole |
| `lattice (1,0) (0,1)` and `place:` | a periodic tiling instead |
| `grid 5` and `offsets ...` | the dual of a multigrid |
| `wang` and `tile 1: right top left bottom` | Wang tiles by their colours |
| `spectre` and `edges 1 sqrt(3)` | the spectre, its two edge lengths free |

Numbers may use `phi`, `pi`, `i`, `sqrt()` and `e()`. A piece is mirrored first, then turned, then moved.
"""


class Help(ui.Collapsible):
    text = ui.MarkdownRef.slot(value=HELP)


class TextView(ui.Column):
    code = ui.CodeRef.slot(
        readonly=False, language="python", min_height=360, max_height=520, line_numbers=True
    )
    state = ui.StatusPillRef.slot(tone="ok", label="Reads well")
    help = Help.slot(title="How to write one")


class Text(nu.Shape):
    view = TextView.slot(gap=2)


def text(lab: Lab) -> nu.Nu:
    """The text, to edit. What doesn't read stays here with its error, and the bench keeps the last that did."""
    view, kept = Text.view, lab.bench.text
    good = view.state.set("Reads well", tone="ok")

    def both_ways(here: nu.Ref) -> nu.Nu:
        def read(said: nu.Ref) -> nu.Nu:
            def judge(error: nu.Ref) -> nu.Nu:
                laid = good >> here.set(said["value"]) >> lay(lab, said["value"])
                return nu.IfDo(error == "", laid, view.state.set(error, tone="danger"))

            return nu.let(judge, error=nu.Dict(_Check(said["value"]))["error"])

        # Not what was typed here, as the hand may be ahead of it.
        show = nu.IfDo(kept != here, here.set(kept) >> view.code.set(here) >> good)
        return nu.ParallelAsync(
            nu.ReactEvery(view.code.on_change(), read), nu.Reconcile(kept.on_change(), show)
        )

    return ui.boot(view) >> nu.let(both_ways, here="")


# --- the patch ---


class Growth(ui.Row):
    steps = ui.SliderRef.slot(min=1, max=14, step=1, label="Steps")
    tiles = ui.StatRef.slot(label="Tiles")


class PatchView(ui.Column):
    stage = Stage.slot(min_height=470)
    growth = Growth.slot(gap=5, grow={"steps": 1})
    note = ui.TextRef.slot(tone="muted")


class Patch(nu.Shape):
    view = PatchView.slot(gap=3)


_Patch = answer(pictures.viewer)
_Fitting = nu.host(edits.fitting, name="Fitting")


def patch(lab: Lab) -> nu.Nu:
    """Drag it, zoom it, ask a tile what it is."""
    view, bench = Patch.view, lab.bench
    steps = view.growth.steps

    def show(said: nu.Ref) -> nu.Nu:
        shown = show_patch(view.stage, said["html"], 470, "The patch")
        return shown >> view.growth.tiles.set_value(nu.format(said["tiles"], ","))

    def grow(said: nu.Ref) -> nu.Nu:
        fits = _Fitting(bench.text, nu.int(said["value"]))
        return nu.let(lambda fits: bench.steps.set(fits) >> steps.set(fits), fits=fits)

    return ui.boot(view) >> nu.ParallelAsync(
        follow(_Patch, bench.text, bench.steps, draw=show, note=view.note),
        nu.Reconcile(bench.steps.on_change(), steps.set(bench.steps)),
        nu.ReactEvery(steps.on_change(), grow),
    )


# --- one rule ---


class Pick(ui.Row):
    tile = ui.SelectRef.slot(label="Rule for")
    piece = ui.NumberInputRef.slot(label="Piece", min=0, step=1)


class Moves(ui.Row):
    seat = ui.ButtonRef.slot(
        label="Turn in place",
        icon="rotate-cw",
        variant="outline",
        tooltip="Next way this piece fits the same spot",
    )
    drop = ui.ButtonRef.slot(label="Take out", icon="trash-2", variant="ghost")


class Picked(ui.Column):
    pick = Pick.slot(gap=3)
    image = ui.ImageRef.slot(alt="The rule", aspect="1.3")
    where = ui.TextRef.slot(mono=True, size="sm")
    moves = Moves.slot(gap=2, wrap=True)


class RuleView(ui.Column):
    picked = Picked.slot(gap=3)
    state = ui.StatusPillRef.slot()
    note = ui.TextRef.slot(tone="muted")


class Rule(nu.Shape):
    view = RuleView.slot(gap=3)


_Rule = answer(report.rule)
_Reseated = nu.host(edits.reseated, name="Reseated")
_Dropped = nu.host(edits.dropped, name="Dropped")


def rule(lab: Lab) -> nu.Nu:
    """One rule, its pieces numbered, and the small moves that change it."""
    view, bench = Rule.view, lab.bench
    picked = view.picked
    tile, piece, moves = picked.pick.tile, picked.pick.piece, picked.moves
    asked = (bench.text, bench.tile, bench.piece)

    def show(said: nu.Ref) -> nu.Nu:
        drawn = (
            picked.display()
            >> tile.set_options(said["tiles"])
            >> tile.set(said["tile"])
            >> piece.set(said["piece"])
            >> picked.image.set(said["src"])
            >> picked.where.set(said["where"])
            >> moves.seat.set_disabled(said["seats"] < 2)
            >> moves.drop.set_disabled(said["piece"] == 0)
        )
        has_rules = nu.List(said["tiles"]).len() > 0
        return view.state.set(said["said"], tone=said["tone"]) >> nu.IfDo(
            has_rules, drawn, picked.hide()
        )

    def change(change: nu.Nu) -> nu.Nu:
        def one(said: nu.Ref) -> nu.Nu:
            return nu.IfDo(
                said["piece"] > 0, lay(lab, change(bench.text, said["tile"], said["piece"]))
            )

        return nu.let(one, said=_Rule(*asked))

    def pick_tile(said: nu.Ref) -> nu.Nu:
        return kv.atomic(bench.tile.set(said["value"]) >> bench.piece.set(0))

    def pick_piece(said: nu.Ref) -> nu.Nu:
        return bench.piece.set(nu.int(nu.If(nu.Is(said["value"], None), 0, said["value"])))

    return ui.boot(view) >> nu.ParallelAsync(
        follow(_Rule, *asked, draw=show, note=view.note),
        nu.ReactEvery(tile.on_change(), pick_tile),
        nu.ReactEvery(piece.on_change(), pick_piece),
        nu.ReactEvery(moves.seat.on_click(), change(_Reseated)),
        nu.ReactEvery(moves.drop.on_click(), change(_Dropped) >> bench.piece.set(0)),
    )


SPECS = (
    block("workbench.head", head),
    block("workbench.text", text),
    block("workbench.patch", patch),
    block("workbench.rule", rule),
)
