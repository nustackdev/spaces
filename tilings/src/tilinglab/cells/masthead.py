"""The head of the home: what is on the bench, grown large."""

from ._kit import Stage, bench, frame, lab, link, nu, nuspace, of, shown, text, ui


class Line(ui.Row):
    said = ui.TextRef.slot(tone="secondary", size="lg")
    go = ui.ButtonRef.slot(label="Go on with it", icon="arrow-right")


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Tilings", size="display")
    stage = Stage.slot(min_height=340)
    line = Line.slot(justify="between", wrap=True)


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, steps = bench(workbench)
        said = lambda r: nu.Str("On the bench: ") + text(r, "name") + ", " + nu.str(of(r, "tiles")) + " tiles."
        paint = lambda r: shown(r, v.line.said, frame(v.stage, nu.Str(of(r, "html")), 340, "What is on the bench") >> v.line.said.set(said(r)))
        return nuspace.bracketed(v.init() >> v.line.go.set_href(link(workbench)) >> nu.Reconcile(
            nu.OnAny(d.text.on_change(), d.steps.on_change()), nu.let(lambda t, n: nu.let(paint, r=lab.hero(t, n)), t=now, n=steps)))

    return out
