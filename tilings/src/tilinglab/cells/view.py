"""The patch, grown from what is on the bench. Drag it, zoom it, ask a tile what it is."""

from ._kit import Stage, bench, frame, lab, nu, nuspace, of, shown, ui


class Foot(ui.Row):
    steps = ui.SliderRef.slot(min=1, max=14, step=1, label="Steps")
    tiles = ui.StatRef.slot(label="Tiles")


class View(ui.Column):
    stage = Stage.slot(min_height=470)
    foot = Foot.slot(gap=5, grow={"steps": 1})
    said = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, steps = bench(workbench)

        def paint(r):
            n = nu.Int(of(r, "tiles"))
            return shown(r, v.said, frame(v.stage, nu.Str(of(r, "html")), 470, "The patch") >> v.foot.tiles.set_value(nu.str(n)) >> v.said.set(nu.Str(of(r, "note"))))

        draw = nu.let(lambda t, n: nu.let(paint, r=lab.view(t, n, "")), t=now, n=steps)
        grow = nu.let(lambda n: d.steps.set(n), n=lab.upto(now, nu.int(v.foot.steps)))
        fit = nu.let(lambda n: nu.IfDo(n != steps, d.steps.set(n)), n=lab.upto(now, steps))
        return nuspace.bracketed(
            v.init()
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(d.text.on_change(), d.steps.on_change()), draw),
                nu.ReactLatest(v.foot.steps.on_change(), grow),
                nu.Reconcile(nu.OnAny(d.text.on_change(), d.steps.on_change()), v.foot.steps.set(steps)),
                nu.ReactLatest(d.text.on_change(), fit),
            )
        )

    return out
