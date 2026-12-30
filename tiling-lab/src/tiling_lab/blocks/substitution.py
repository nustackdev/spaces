"""The known substitutions: one of them large, its rule and its measures, and the whole atlas."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui

from tiling_lab import pictures, report
from tiling_lab.atlas import BY_KEY, Entry, shelf
from tiling_lab.bench import lay_new
from tiling_lab.edits import fitting
from tiling_lab.lang import parse
from tiling_lab.state import Lab, page_url

from ._drawing import Stage, answer, block, follow, show_patch


__all__ = ["SPECS"]


KNOWN = shelf("substitution")


# --- one of them ---


class Growth(ui.Row):
    steps = ui.SliderRef.slot(min=1, max=14, step=1, label="Steps")
    tiles = ui.StatRef.slot(label="Tiles")


class Take(ui.Row):
    take = ui.ButtonRef.slot(label="Take it to the workbench", icon="arrow-right")
    open = ui.LinkRef.slot(label="Open the workbench", variant="muted")


class TilingView(ui.Column):
    head = ui.HeadingRef.slot(size="h2", eyebrow="Substitution tilings")
    stage = Stage.slot(min_height=480)
    growth = Growth.slot(gap=5, grow={"steps": 1})
    take = Take.slot(gap=4)
    note = ui.TextRef.slot(tone="muted")


class Tiling(nu.Shape):
    view = TilingView.slot(gap=4)


@answer
def _Tiling(key: str, steps: int) -> dict:
    known = BY_KEY[key]
    shown = pictures.viewer(known.text, steps)
    return {**shown, "name": known.name, "about": f"{known.by}. {known.note}"}


@nu.host
def _Text(key: str) -> str:
    return BY_KEY[key].text


@nu.host
def _Fitting(key: str, steps: int) -> int:
    return fitting(BY_KEY[key].text, steps)


def tiling(lab: Lab) -> nu.Nu:
    """The one that is picked, with its steps in your hand."""
    view, now = Tiling.view, lab.substitution
    steps = view.growth.steps

    def show(said: nu.Ref) -> nu.Nu:
        return (
            view.head.set_label(said["name"])
            >> view.head.set_subtitle(said["about"])
            >> show_patch(view.stage, said["html"], 480, "The patch")
            >> view.growth.tiles.set_value(nu.format(said["tiles"], ","))
        )

    def grow(said: nu.Ref) -> nu.Nu:
        fits = _Fitting(now.key, nu.int(said["value"]))
        return nu.let(lambda fits: now.steps.set(fits) >> steps.set(fits), fits=fits)

    told = "It is on the workbench. Undo there brings back what was on it."
    take = lay_new(lab, _Text(now.key), now.steps) >> view.note.set(told)
    first = ui.boot(view) >> view.take.open.set_href(page_url(lab, "workbench"))
    return first >> nu.ParallelAsync(
        follow(_Tiling, now.key, now.steps, draw=show, note=view.note),
        nu.Reconcile(now.steps.on_change(), steps.set(now.steps)),
        nu.ReactEvery(steps.on_change(), grow),
        nu.ReactEvery(view.take.take.on_click(), take),
    )


# --- its rule and its measures ---


class RuleView(ui.Column):
    head = ui.HeadingRef.slot(label="The rule", level=3)
    rules = ui.Grid.slot(
        ui.ImageRef.slot(alt="A rule", aspect="1.35"), min_cell_width=130, max_columns=2, gap=2
    )
    table = ui.DataTableRef.slot(
        columns=[
            {"key": "what", "label": "Measured", "wrap": "wrap"},
            {"key": "value", "label": "Value", "wrap": "wrap"},
        ],
        variant="borderless",
        density="compact",
        label="Measurements",
    )
    note = ui.TextRef.slot(tone="muted")


class Rule(nu.Shape):
    view = RuleView.slot(gap=3)


@answer
def _Rule(key: str) -> dict:
    known = BY_KEY[key]
    pictured = [report.rule_picture(known.text, tile) for tile in parse(known.text).tiles]
    measured = report.measures(known.text, known.depth)["rows"]
    return {"rules": pictured, "rows": [[what, value] for what, value, _ in measured]}


def rule(lab: Lab) -> nu.Nu:
    view = Rule.view

    def show(said: nu.Ref) -> nu.Nu:
        rules = nu.List(said["rules"])
        pictured = nu.ForRangeDo(0, rules.len(), lambda i: view.rules[i].set(rules[i]))
        return pictured >> view.rules.truncate(rules.len()) >> view.table.set_rows(said["rows"])

    return ui.boot(view) >> follow(_Rule, lab.substitution.key, draw=show, note=view.note)


# --- the atlas ---


class KnownCard(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.5", fit="cover")
    by = ui.TextRef.slot(tone="muted", size="sm")
    footer = ui.ButtonRef.slot(label="Show", size="sm", variant="outline")


class AtlasView(ui.Column):
    head = ui.HeadingRef.slot(label="Atlas", level=3)
    grid = ui.Grid.slot(KnownCard, min_cell_width=190, max_columns=4, gap=4)


class Atlas(nu.Shape):
    view = AtlasView.slot(gap=4)


@answer
def _Picture(key: str) -> dict:
    known = BY_KEY[key]
    return {"src": pictures.picture(known.text, known.depth, 1.5, 1.5)}


def atlas(lab: Lab) -> nu.Nu:
    """All of them, each drawn from its rule when the page opens."""
    now = lab.substitution
    cards = {known.key: Atlas.view.grid[known.key] for known in KNOWN}

    def titled(one: Entry) -> nu.Nu:
        return cards[one.key].set_title(one.name) >> cards[one.key].by.set(one.by)

    def pictured(one: Entry) -> nu.Nu:
        def show(said: nu.Ref) -> nu.Nu:
            return cards[one.key].media.set(said["src"])

        return nu.let(show, said=_Picture(one.key))

    def mark(one: Entry) -> nu.Nu:
        return cards[one.key].footer.set_disabled(now.key == one.key)

    def pick(one: Entry) -> nu.Nu:
        picked = kv.atomic(now.key.set(one.key) >> now.steps.set(one.depth))
        return nu.ReactEvery(cards[one.key].footer.on_click(), picked)

    return (
        ui.boot(Atlas.view)
        >> nu.Sequential(*map(titled, KNOWN))
        >> nu.ParallelAsync(
            nu.Sequential(*map(pictured, KNOWN)),
            nu.Reconcile(now.key.on_change(), nu.Sequential(*map(mark, KNOWN))),
            *map(pick, KNOWN),
        )
    )


SPECS = (
    block("substitution.tiling", tiling),
    block("substitution.rule", rule),
    block("substitution.atlas", atlas),
)
