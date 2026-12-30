"""What the rule says exactly, and what the patch shows."""

from ._kit import bench, lab, nu, nuspace, of, shown, text, ui


class Two(ui.Row):
    matrix = ui.CodeRef.slot(show_copy=True)
    growth = ui.LineChart.slot(("kinds of corner", "directions"), height=190, symbols=True, x_label="step", option={"xAxis": {"minInterval": 1}})


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Measured", level=3)
    table = ui.DataTableRef.slot(columns=[{"key": "what", "label": "Measure", "width": 190}, {"key": "value", "label": "Value"}, {"key": "why", "label": "Meaning", "wrap": "wrap"}], variant="borderless", density="compact", label="Measurements")
    two = Two.slot(gap=4, align="start", grow={"matrix": 1, "growth": 2}, stack_below=520)
    said = ui.TextRef.slot(tone="secondary")
    note = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, steps = bench(workbench)

        def table(r):
            m = text(r, "matrix")
            return shown(r, v.note, v.table.set_rows(of(r, "rows")) >> nu.IfDo(m == "", v.two.matrix.hide(), v.two.matrix.display() >> v.two.matrix.set(m)))

        def curve(r):
            pts = nu.Dict.of(**{"kinds of corner": of(r, "stars"), "directions": of(r, "ways")})
            some = v.two.growth.display() >> v.two.growth.set(pts)
            return nu.IfDo(text(r, "error") == "", v.said.set(text(r, "said")) >> nu.IfDo(nu.List(of(r, "stars")).len() > 0, some, v.two.growth.hide()))

        return nuspace.bracketed(
            v.init()
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(d.text.on_change(), d.steps.on_change()), nu.let(lambda t, n: nu.let(table, r=lab.measures(t, n)), t=now, n=steps)),
                nu.Reconcile(d.text.on_change(), nu.let(lambda t: nu.let(curve, r=lab.growth(t, 0)), t=now)),
            )
        )

    return out
