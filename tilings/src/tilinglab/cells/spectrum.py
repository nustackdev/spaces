"""The diffraction of the corners, computed from the patch on the bench."""

from ._kit import bench, lab, nu, nuspace, shown, text, ui


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Diffraction", level=3)
    image = ui.ImageRef.slot(alt="Diffraction pattern", aspect="1.25", fit="cover", zoom=True)
    said = ui.TextRef.slot(tone="secondary")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, steps = bench(workbench)
        paint = lambda r: shown(r, v.said, v.image.set(text(r, "src")) >> v.said.set(text(r, "said") + " " + text(r, "from")))
        return nuspace.bracketed(v.init() >> nu.Reconcile(
            nu.OnAny(d.text.on_change(), d.steps.on_change()), nu.let(lambda t, n: nu.let(paint, r=lab.spectrum(t, n)), t=now, n=steps)))

    return out
