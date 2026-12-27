"""One substitution of the atlas, large, with its steps in your hand."""

from ._kit import Stage, atlas, bench, frame, lab, link, nu, nuspace, of, put, seen, shown, ui

SHELF = atlas.shelf("substitution")


class Foot(ui.Row):
    steps = ui.SliderRef.slot(min=1, max=14, step=1, label="Steps")
    tiles = ui.StatRef.slot(label="Tiles")


class Take(ui.Row):
    take = ui.ButtonRef.slot(label="Take it to the workbench", icon="arrow-right")
    open = ui.LinkRef.slot(label="Open the workbench", variant="muted")


class View(ui.Column):
    head = ui.HeadingRef.slot(size="h2", eyebrow="Substitution tilings")
    stage = Stage.slot(min_height=480)
    foot = Foot.slot(gap=5, grow={"steps": 1})
    take = Take.slot(gap=4)
    said = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(substitution="", workbench="", **_):
    def out():
        v = Page.view
        s = seen(substitution)
        d, _t, _n = bench(workbench)
        key = s.entry.fallback(SHELF[0].key)
        body = nu.Switch(key, {e.key: nu.Literal(e.text) for e in SHELF}, default=nu.Literal(SHELF[0].text))
        steps = s.steps.fallback(SHELF[0].depth)
        said = nu.SwitchDo(key, {e.key: v.head.set_label(e.name) >> v.head.set_subtitle(f"{e.by}. {e.note}") for e in SHELF})
        paint = lambda r: shown(r, v.said, frame(v.stage, nu.Str(of(r, "html")), 480) >> v.foot.tiles.set_value(nu.str(of(r, "tiles"))) >> v.said.set(nu.Str(of(r, "note"))))
        return nuspace.bracketed(
            v.init() >> v.take.open.set_href(link(workbench))
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(s.entry.on_change(), s.steps.on_change()), said >> v.foot.steps.set(steps) >> nu.let(lambda t, n: nu.let(paint, r=lab.view(t, n, "")), t=body, n=steps)),
                nu.ReactLatest(v.foot.steps.on_change(), nu.let(lambda n: nuspace.atomic(s.steps.set(n)), n=lab.upto(body, nu.int(v.foot.steps)))),
                nu.ReactEvery(v.take.take.on_click(), nu.let(lambda t, n: put(d, t, n) >> v.said.set("It is on the workbench. Undo there brings back what was on it."), t=body, n=steps)),
            )
        )

    return out
