"""The first page: what is on the bench, the way to the other pages, the latest experiments, open questions."""

from __future__ import annotations

import nu
import nustd.ui as ui

from tiling_lab import pictures
from tiling_lab.atlas import BY_KEY
from tiling_lab.bench import lay_new
from tiling_lab.evidence import weigh
from tiling_lab.families import grid_text, spectre_text
from tiling_lab.lang import parse
from tiling_lab.report import summary
from tiling_lab.state import Lab, page_url

from ._drawing import Stage, answer, block, follow, show_patch


__all__ = ["SPECS"]


# --- what is on the bench ---


class Line(ui.Row):
    said = ui.TextRef.slot(tone="secondary", size="lg")
    go = ui.ButtonRef.slot(label="Go on with it", icon="arrow-right")


class NowView(ui.Column):
    head = ui.HeadingRef.slot(label="Tilings", size="display")
    stage = Stage.slot(min_height=340)
    line = Line.slot(justify="between", wrap=True)


class Now(nu.Shape):
    view = NowView.slot(gap=4)


@answer
def _Now(text: str, steps: int) -> dict:
    shown = pictures.viewer(text, steps, intro=True, bare=True, zoom=1.0, aspect=2.8)
    note = f"On the bench: {parse(text).name}, {shown['tiles']:,} tiles."
    return {"html": shown["html"], "note": note}


def now(lab: Lab) -> nu.Nu:
    view, bench = Now.view, lab.bench

    def draw(said: nu.Ref) -> nu.Nu:
        return show_patch(view.stage, said["html"], 340, "What is on the bench")

    drawn = follow(_Now, bench.text, bench.steps, draw=draw, note=view.line.said)
    return ui.boot(view) >> view.line.go.set_href(page_url(lab, "workbench")) >> drawn


# --- the pages ---


class PageCard(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.5", fit="cover")
    note = ui.TextRef.slot(tone="muted", size="sm")


class PagesView(ui.Grid):
    symmetry = PageCard.slot(
        title="Symmetry groups",
        subtitle="The seventeen wallpaper groups. Move a point, draw a motif, read the orbifold.",
    )
    substitution = PageCard.slot(
        title="Substitution tilings", subtitle="Twelve known rules, grown and measured."
    )
    aperiodic = PageCard.slot(
        title="Aperiodic sets", subtitle="The spectre and its hats, Wang tiles, periods ruled out."
    )
    projection = PageCard.slot(
        title="Projection and diffraction",
        subtitle="Multigrids, phasons, and spectra side by side.",
    )
    workbench = PageCard.slot(
        title="Workbench", subtitle="Your own tiles and rules, and all that came of them."
    )


class Pages(nu.Shape):
    view = PagesView.slot(min_cell_width=165, max_columns=5, gap=4)


@answer
def _Symmetry(group: str, motif: list) -> dict:
    return {"src": pictures.swatch(group, motif)}


@answer
def _Substitution(key: str) -> dict:
    known = BY_KEY[key]
    return {"src": pictures.picture(known.text, known.depth, 1.5, 1.2)}


@answer
def _Aperiodic(angle: float) -> dict:
    return {"src": pictures.picture(spectre_text(angle), 3, 1.5, 1.2)}


@answer
def _Projection(order: int, total: float, phason: float) -> dict:
    return {"src": pictures.grid_spectrum(grid_text(order, total, phason))}


@answer
def _Workbench(text: str, steps: int) -> dict:
    return {"src": pictures.picture(text, steps, 1.5, 1.6)}


def pages(lab: Lab) -> nu.Nu:
    """A card for each page, with what it shows now."""
    view, bench = Pages.view, lab.bench
    symmetry, projection = lab.symmetry, lab.projection
    shown = {
        "symmetry": (_Symmetry, symmetry.group, symmetry.motif),
        "substitution": (_Substitution, lab.substitution.key),
        "aperiodic": (_Aperiodic, lab.aperiodic.angle),
        "projection": (_Projection, projection.order, projection.total, projection.phason),
        "workbench": (_Workbench, bench.text, bench.steps),
    }

    def card(name: str) -> nu.Nu:
        at = getattr(view, name)
        drawn = follow(
            *shown[name], draw=lambda said: at.media.set(said["src"]), note=at.note, image=at.media
        )
        return at.set_href(page_url(lab, name)) >> drawn

    return ui.boot(view) >> nu.ParallelAsync(*(card(name) for name in shown))


# --- the latest experiments ---

#: How many are shown.
LATEST = 4


class ExperimentRow(ui.Row):
    image = ui.ImageRef.slot(alt="", width=92, height=62, fit="cover", radius="md")
    said = ui.Column.slot(gap=0)
    lay = ui.ButtonRef.slot(icon="arrow-up", tooltip="Lay on the bench", variant="ghost", size="sm")


class LatestView(ui.Column):
    head = ui.HeadingRef.slot(label="Latest experiments", level=3)
    list = ui.Column.slot(
        ExperimentRow.slot(gap=3, stack_below=0, basis={"image": 92}, grow={"said": 1}), gap=3
    )
    foot = ui.LinkRef.slot(variant="muted", arrow=True)


class Latest(nu.Shape):
    view = LatestView.slot(gap=4)


@answer
def _Latest(experiments: dict) -> dict:
    last = list(experiments.items())[: -LATEST - 1 : -1]
    rows = [
        {
            "key": key,
            "name": one["name"],
            "facts": summary(one["facts"]),
            "src": pictures.picture(one["text"], one["steps"], 1.5, 1.5),
        }
        for key, one in last
    ]
    count = len(experiments)
    return {"rows": rows, "foot": f"{count} experiment{'s' * (count != 1)} on the workbench"}


def latest(lab: Lab) -> nu.Nu:
    view, kept = Latest.view, lab.experiments

    def draw(one: nu.Ref) -> nu.Nu:
        row = view.list[one["key"]]
        name = row.said["name"].to(ui.TextRef.slot(weight="medium"))
        facts = row.said["facts"].to(ui.TextRef.slot(tone="muted", size="sm"))
        shown = row.image.set(one["src"]) >> row.lay.init()
        return shown >> name.set(one["name"]) >> facts.set(one["facts"])

    def lay(one: nu.Ref) -> nu.Nu:
        experiment = kept[one["key"]]
        laid = lay_new(lab, experiment.text, experiment.steps)
        return nu.ReactEvery(view.list[one["key"]].lay.on_click(), laid)

    def show(said: nu.Ref) -> nu.Nu:
        rows = nu.List(said["rows"])
        keys = rows.iter().map(lambda one: one["key"]).to_list()
        listed = nu.ForEachDo(rows, draw) >> view.list.keep(keys) >> view.list.set_order(keys)
        return listed >> view.foot.set_label(said["foot"]) >> nu.ForEachParAsync(rows, lay)

    first = ui.boot(view) >> view.foot.set_href(page_url(lab, "workbench"))
    now = nu.let(show, said=_Latest(kept.extract()))
    return first >> nu.ReactLatest(kept.on_change(), now, initial=True)


# --- open questions ---


class QuestionLine(ui.Column):
    ask = ui.TextRef.slot()
    pill = ui.StatusPillRef.slot()


class QuestionsView(ui.Column):
    head = ui.HeadingRef.slot(label="Open questions", level=3)
    list = ui.Column.slot(QuestionLine.slot(gap=2), gap=4)
    note = ui.TextRef.slot(tone="muted")
    foot = ui.LinkRef.slot(variant="muted", arrow=True, label="Ask another on the workbench")


class Questions(nu.Shape):
    view = QuestionsView.slot(gap=4)


@answer
def _Questions(questions: dict, experiments: dict) -> dict:
    rows = [
        {"key": key, "ask": one["ask"], **weigh(one["test"], experiments)}
        for key, one in questions.items()
        if not one["settled"]
    ]
    return {"rows": rows, "note": "" if rows else "None open."}


def questions(lab: Lab) -> nu.Nu:
    view = Questions.view

    def line(one: nu.Ref) -> nu.Nu:
        at = view.list[one["key"]]
        return at.ask.set(one["ask"]) >> at.pill.set(one["label"], tone=one["tone"])

    def draw(said: nu.Ref) -> nu.Nu:
        rows = nu.List(said["rows"])
        keys = rows.iter().map(lambda one: one["key"]).to_list()
        return nu.ForEachDo(rows, line) >> view.list.keep(keys) >> view.list.set_order(keys)

    drawn = follow(_Questions, lab.questions, lab.experiments, draw=draw, note=view.note)
    return ui.boot(view) >> view.foot.set_href(page_url(lab, "workbench")) >> drawn


SPECS = (
    block("home.now", now),
    block("home.pages", pages),
    block("home.latest", latest),
    block("home.questions", questions),
)
