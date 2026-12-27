"""The open questions, with what the experiments say to each."""

from ._kit import bench, lab, link, nu, nuspace, text, ui


class One(ui.Column):
    ask = ui.TextRef.slot()
    pill = ui.StatusPillRef.slot()


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Open questions", level=3)
    list = ui.Column.slot(One.slot(gap=2), gap=4)
    foot = ui.LinkRef.slot(variant="muted", arrow=True, label="Ask another on the workbench")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, _t, _n = bench(workbench)

        def one(key):
            c, q = v.list[key], d.questions[key]
            open_ = c.display() >> c.ask.set(q.ask.fallback("")) >> nu.let(lambda r: c.pill.set(tone=text(r, "tone"), label=text(r, "label")), r=lab.weigh(q.test.fallback(""), d.experiments.extract()))
            draw = nu.IfDo(q.exists(), nu.IfDo(q.settled.fallback(False), c.hide(), open_))
            return nu.TryCatch(c.init() >> nu.Reconcile(nu.OnAny(q.on_change(), d.experiments.on_change()), draw), finally_=v.list.remove(key))

        return nuspace.bracketed(
            nuspace.atomic(d.questions.init({}) >> d.experiments.init({}))
            >> v.init() >> v.foot.set_href(link(workbench))
            >> nu.ReconcileLatestEach(nu.list(d.questions.keys()), d.questions.on_children_change(), one))

    return out
