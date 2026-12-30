"""The vertex stars: every way the tiles meet around a corner, and how often."""

from ._kit import bench, lab, nu, nuspace, shown, text, ui


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Corners", level=3)
    image = ui.ImageRef.slot(alt="Vertex stars")
    said = ui.TextRef.slot(tone="secondary")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, steps = bench(workbench)
        paint = lambda r: shown(r, v.said, v.image.set(text(r, "src")) >> v.said.set(text(r, "said")))
        return nuspace.bracketed(v.init() >> nu.Reconcile(
            nu.OnAny(d.text.on_change(), d.steps.on_change()), nu.let(lambda t, n: nu.let(paint, r=lab.star_view(t, n)), t=now, n=steps)))

    return out
