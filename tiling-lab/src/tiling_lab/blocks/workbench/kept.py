"""What is kept of the work: the experiments, the open questions they speak to, and the notes."""

from __future__ import annotations

import nu
import nustd.ui as ui

from tiling_lab import pictures, report
from tiling_lab.bench import ask, lay_new
from tiling_lab.blocks._drawing import answer, block, follow
from tiling_lab.evidence import FACTS, weigh
from tiling_lab.state import Lab


__all__ = ["SPECS"]


# --- the experiments ---


class Foot(ui.Row):
    lay = ui.ButtonRef.slot(label="Lay on the bench", icon="arrow-up", size="sm", variant="outline")
    drop = ui.ButtonRef.slot(
        icon="trash-2", tooltip="Delete this experiment", size="sm", variant="ghost"
    )


class ExperimentCard(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.6", fit="cover")
    facts = ui.TextRef.slot(tone="secondary", size="sm")
    remark = ui.TextAreaRef.slot(placeholder="Add a remark", size="sm", rows=1, auto_resize=True)
    footer = Foot.slot(justify="between")


class ExperimentsView(ui.Column):
    head = ui.HeadingRef.slot(label="Experiments", level=3)
    cards = ui.Grid.slot(ExperimentCard, min_cell_width=220, max_columns=4, gap=4)
    table = ui.DataTableRef.slot(
        columns=[
            {"key": "name", "label": "Experiment", "min_width": 150},
            {"key": "inflation", "label": "Inflation", "kind": "number"},
            {"key": "root", "label": "Root of"},
            {"key": "pisot", "label": "Pisot"},
            {"key": "edge", "label": "Edge to edge"},
            {"key": "corners", "label": "Corners"},
            {"key": "pairs", "label": "Neighbour pairs"},
            {"key": "directions", "label": "Directions"},
            {"key": "rotation", "label": "Diffraction"},
        ],
        row_key="id",
        density="compact",
        label="Experiments side by side",
        clickable_rows=True,
    )
    note = ui.TextRef.slot(tone="muted", size="sm")


class Experiments(nu.Shape):
    view = ExperimentsView.slot(gap=4)


@answer
def _Card(text: str, steps: int, facts: dict) -> dict:
    return {"src": pictures.picture(text, steps, 1.6, 1.5), "facts": report.summary(facts)}


@answer
def _Table(experiments: dict) -> dict:
    if experiments:
        note = "↑ was still rising at the last step. Click a row to lay it on the bench."
    else:
        note = (
            "Nothing kept yet. Save what is on the bench and it appears here with its measurements."
        )
    return {"rows": report.side_by_side(experiments), "note": note}


def experiments(lab: Lab) -> nu.Nu:
    """Each with what was measured when it was kept. Lay one on the bench again to go on."""
    view, kept = Experiments.view, lab.experiments

    def lay(key: nu.StrArg) -> nu.Nu:
        return lay_new(lab, kept[key].text, kept[key].steps)

    def one(key: nu.Ref) -> nu.Nu:
        card, experiment = view.cards[key], kept[key]

        def draw(said: nu.Ref) -> nu.Nu:
            return card.media.set(said["src"]) >> card.facts.set(said["facts"])

        drawn = _Card(experiment.text, experiment.steps, experiment.facts)
        remark = nu.IfDo(experiment.exists(), card.remark.set(experiment.remark))
        return nu.TryCatch(
            card.init()
            >> card.set_title(experiment.name)
            >> nu.let(draw, said=drawn)
            >> nu.ParallelAsync(
                nu.Reconcile(experiment.remark.on_change(), remark),
                nu.ReactEvery(
                    card.remark.on_change(), lambda said: experiment.remark.set(said["value"])
                ),
                nu.ReactEvery(card.footer.lay.on_click(), lay(key)),
                nu.ReactEvery(card.footer.drop.on_click(), experiment.erase()),
            ),
            finally_=view.cards.remove(key),
        )

    def table(said: nu.Ref) -> nu.Nu:
        rows = nu.List(said["rows"])
        some = view.table.display() >> view.table.set_rows(rows)
        return nu.IfDo(rows.len() > 0, some, view.table.hide())

    keys = nu.list(kept.keys())
    # Placed first, as they are drawn side by side and come in any order.
    placed = nu.ForEachDo(keys, lambda key: view.cards.insert(key))
    return (
        ui.boot(view)
        >> placed
        >> nu.ParallelAsync(
            nu.ReconcileLatestEach(keys, kept.on_children_change(), one),
            follow(_Table, kept, draw=table, note=view.note),
            nu.ReactEvery(view.table.on_row_click(), lambda said: lay(said["key"])),
        )
    )


# --- the questions ---

HELP = """\
A test is written with the measured names, comparisons, `and`, `or`, `not`. With `if A then B`, only experiments \
where A holds count.

`if degree > 1 and not pisot then not finite`

| Name | Is |
| --- | --- |
""" + "\n".join(f"| `{name}` | {about} |" for name, about in FACTS.items())


class NewQuestion(ui.Form):
    ask = ui.InputRef.slot(placeholder="What do you want to know?", required=True)
    test = ui.InputRef.slot(
        placeholder="Test, if it can be measured: if pisot then finite", mono=True
    )
    add = ui.ButtonRef.slot(label="Add question", icon="plus", submit=True, variant="outline")


class Mark(ui.Row):
    pill = ui.StatusPillRef.slot()
    settled = ui.CheckboxRef.slot(label="Settled")
    drop = ui.ButtonRef.slot(
        icon="trash-2", tooltip="Delete this question", size="sm", variant="ghost"
    )


class QuestionCard(ui.Card):
    test = ui.InlineEditRef.slot(placeholder="No test. Click to add one.", size="sm")
    detail = ui.TextRef.slot(tone="secondary", size="sm")
    mark = Mark.slot(gap=3, wrap=True)


class Help(ui.Collapsible):
    text = ui.MarkdownRef.slot(value=HELP)


class QuestionsView(ui.Column):
    head = ui.HeadingRef.slot(label="Open questions", level=3)
    list = ui.Column.slot(QuestionCard, gap=3)
    form = NewQuestion.slot(clear_on_submit=True, gap=2)
    help = Help.slot(title="How to write a test")


class Questions(nu.Shape):
    view = QuestionsView.slot(gap=4)


_Weigh = nu.host(weigh, name="Weigh")


def questions(lab: Lab) -> nu.Nu:
    """One may have a test over what is measured. Every experiment then counts for or against it."""
    view, kept = Questions.view, lab.questions

    def one(key: nu.Ref) -> nu.Nu:
        card, question = view.list[key], kept[key]
        mark = card.mark

        def draw(now: nu.Ref, stands: nu.Ref) -> nu.Nu:
            detail = card.detail.display() >> card.detail.set(stands["detail"])
            return (
                card.set_title(now["ask"])
                >> card.test.set(now["test"])
                >> mark.settled.set(now["settled"])
                >> mark.pill.set(stands["label"], tone=stands["tone"])
                >> nu.IfDo(stands["detail"] == "", card.detail.hide(), detail)
            )

        stands = _Weigh(question.test, lab.experiments.extract())
        show = nu.IfDo(question.exists(), nu.let(draw, now=question.extract(), stands=stands))
        return nu.TryCatch(
            card.init()
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(question.on_change(), lab.experiments.on_change()), show),
                nu.ReactEvery(card.test.on_change(), lambda said: question.test.set(said["value"])),
                nu.ReactEvery(
                    mark.settled.on_change(), lambda said: question.settled.set(said["value"])
                ),
                nu.ReactEvery(mark.drop.on_click(), question.erase()),
            ),
            finally_=view.list.remove(key),
        )

    def add(said: nu.Ref) -> nu.Nu:
        return ask(lab, said["values"]["ask"], said["values"]["test"])

    keys = nu.list(kept.keys())
    placed = nu.ForEachDo(keys, lambda key: view.list.insert(key))
    return (
        ui.boot(view)
        >> placed
        >> nu.ParallelAsync(
            nu.ReconcileLatestEach(keys, kept.on_children_change(), one),
            nu.ReactEvery(view.form.on_submit(), add),
        )
    )


# --- the notes ---


class NotesView(ui.Column):
    head = ui.HeadingRef.slot(label="Notes", level=3)
    text = ui.MarkdownRef.slot(placeholder="Write here. It is kept as you type.")


class Notes(nu.Shape):
    view = NotesView.slot(gap=3)


def notes(lab: Lab) -> nu.Nu:
    text, kept = Notes.view.text, lab.notes
    # Open for typing only after the text, as what is typed before would be lost.
    show = text.set(kept) >> text.set_readonly(False)
    return ui.boot(Notes.view) >> nu.ParallelAsync(
        nu.ReactEvery(text.on_change(), lambda said: kept.set(said["value"])),
        nu.Reconcile(kept.on_change(), show),
    )


SPECS = (
    block("workbench.experiments", experiments),
    block("workbench.questions", questions),
    block("workbench.notes", notes),
)
