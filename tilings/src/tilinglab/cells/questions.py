"""Open questions. A question may carry a test over the measurements; every experiment then counts for or against it."""

from nustd import time, uuid

from ..lab import FIELDS
from ._kit import bench, lab, nu, nuspace, text, ui

HELP = (
    "A test is written with the measured names, comparisons, `and`, `or`, `not`. "
    "With `if A then B`, only experiments where A holds count.\n\n"
    "`if degree > 1 and not pisot then not finite`\n\n| Name | Is |\n| --- | --- |\n"
    + "\n".join(f"| `{k}` | {v or 'yes or no' if k not in ('prototiles',) else 'how many'} |" for k, v in FIELDS.items())
)


class Add(ui.Form):
    ask = ui.InputRef.slot(placeholder="What do you want to know?", required=True)
    test = ui.InputRef.slot(placeholder="Test, if it can be measured: if pisot then finite", mono=True)
    add = ui.ButtonRef.slot(label="Add question", icon="plus", submit=True, variant="outline")


class Mark(ui.Row):
    pill = ui.StatusPillRef.slot()
    settled = ui.CheckboxRef.slot(label="Settled")
    drop = ui.ButtonRef.slot(icon="trash-2", tooltip="Delete this question", size="sm", variant="ghost")


class One(ui.Card):
    test = ui.InlineEditRef.slot(placeholder="No test. Click to add one.", size="sm")
    detail = ui.TextRef.slot(tone="secondary", size="sm")
    mark = Mark.slot(gap=3)


class Help(ui.Collapsible):
    text = ui.MarkdownRef.slot(value=HELP)


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Open questions", level=3)
    list = ui.Column.slot(One, gap=3)
    form = Add.slot(clear_on_submit=True, gap=2)
    help = Help.slot(title="How to write a test")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, _now, _steps = bench(workbench)

        def add(ev):
            row = lambda at: nu.Dict.of(ask=ev["values"]["ask"], test=nu.Str(ev["values"]["test"]), settled=False, added=at)
            return nu.let(lambda id, at: nuspace.atomic(d.questions[nu.Str(id)].set(row(at))), id=nu.str(uuid.uuid4()), at=time.time())

        def one(key):
            c, q = v.list[key], d.questions[key]
            weigh = lambda r: (
                c.mark.pill.set(tone=text(r, "tone"), label=text(r, "label")) >> nu.let(lambda s: nu.IfDo(s == "", c.detail.hide(), c.detail.display() >> c.detail.set(s)), s=text(r, "detail") + text(r, "said"))
            )
            draw = nu.IfDo(q.exists(), c.set_title(q.ask.fallback("")) >> c.test.set(q.test.fallback("")) >> c.mark.settled.set(q.settled.fallback(False)))
            check = nu.IfDo(q.exists(), nu.let(weigh, r=lab.weigh(q.test.fallback(""), d.experiments.extract())))
            return nu.TryCatch(
                c.init() >> nu.ParallelAsync(
                    nu.Reconcile(q.on_change(), draw),
                    nu.Reconcile(nu.OnAny(q.on_change(), d.experiments.on_change()), check),
                    nu.ReactEvery(c.test.on_change(), nu.let(lambda s: nuspace.atomic(q.test.set(s)), s=nu.Str(c.test))),
                    nu.ReactEvery(c.mark.settled.on_change(), nu.let(lambda b: nuspace.atomic(q.settled.set(b)), b=nu.bool(c.mark.settled))),
                    nu.ReactEvery(c.mark.drop.on_click(), nuspace.atomic(q.erase())),
                ),
                finally_=v.list.remove(key),
            )

        return nuspace.bracketed(
            nuspace.atomic(d.questions.init({}) >> d.experiments.init({}))
            >> v.init()
            >> nu.ParallelAsync(
                nu.ReconcileLatestEach(nu.list(d.questions.keys()), d.questions.on_children_change(), one),
                nu.ReactEvery(v.form.on_submit(), add),
            )
        )

    return out
