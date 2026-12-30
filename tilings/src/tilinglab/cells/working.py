"""What was worked on last: the newest experiments, each one click from the bench."""

from ._kit import atlas, bench, lab, link, nu, nuspace, put, text, ui

SHOW = 4


class One(ui.Row):
    image = ui.ImageRef.slot(alt="", width=92, height=62, fit="cover", radius="md")
    said = ui.Column.slot(gap=0)
    lay = ui.ButtonRef.slot(icon="arrow-up", tooltip="Lay on the bench", variant="ghost", size="sm")


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Latest experiments", level=3)
    list = ui.Column.slot(One.slot(gap=3, stack_below=0, basis={"image": 92}, grow={"said": 1}), gap=3)
    foot = ui.LinkRef.slot(variant="muted", arrow=True)


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, _t, _n = bench(workbench)
        keys = nu.list(d.experiments.reversed_keys(limit=SHOW))

        def fill(i, key):
            c, e = v.list[f"e{i}"], d.experiments[nu.Str(key)]
            return (
                c.said["name"].to(ui.TextRef.slot(weight="medium")).set(e.name.fallback("")) >> c.said["facts"].to(ui.TextRef.slot(tone="muted", size="sm")).set(lab.summary(e.facts.fallback("{}")))
                >> c.display() >> nu.let(lambda t, n: nu.let(lambda r: c.image.set(text(r, "src")), r=lab.thumb(t, n, 1.5, 1.5)), t=e.text.fallback(atlas.CHAIR), n=e.steps.fallback(4))
            )

        def draw(ks):
            n = nu.List(ks).len()
            return nu.Sequential(*(nu.IfDo(n > i, fill_at(ks, i), v.list[f"e{i}"].hide()) for i in range(SHOW)))

        def fill_at(ks, i):
            return nu.let(lambda k: fill(i, k), k=nu.List(ks)[i])

        def lay(i):
            go = lambda k: nu.let(lambda t, n: put(d, t, n), t=d.experiments[nu.Str(k)].text.fallback(atlas.CHAIR), n=d.experiments[nu.Str(k)].steps.fallback(4))
            return nu.ReactEvery(v.list[f"e{i}"].lay.on_click(), nu.let(lambda ks: nu.IfDo(nu.List(ks).len() > i, nu.let(go, k=nu.List(ks)[i])), ks=keys))

        return nuspace.bracketed(
            nuspace.atomic(d.experiments.init({}))
            >> v.init() >> nu.Sequential(*(v.list[f"e{i}"].init() for i in range(SHOW)))
            >> nu.ParallelAsync(
                nu.Reconcile(d.experiments.on_change(), nu.let(draw, ks=keys) >> v.foot.set_href(link(workbench)) >> v.foot.set_label(nu.str(d.experiments.len()) + " experiments on the workbench")),
                *(lay(i) for i in range(SHOW)),
            )
        )

    return out
