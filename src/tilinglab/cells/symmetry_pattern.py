"""A wallpaper group at work: move the point and its tile follows, for every group."""

from ._kit import bench, lab, nu, nuspace, of, put, seen, shown, text, ui

GROUPS = list(lab.W.GROUPS)
FIRST = "p4g"


class Point(ui.Row):
    u = ui.SliderRef.slot(label="Point, across", min=0, max=1, step=0.01)
    v = ui.SliderRef.slot(label="Point, up", min=0, max=1, step=0.01)


class Lattice(ui.Row):
    stretch = ui.SliderRef.slot(label="Lattice, stretch", min=0.4, max=1.1, step=0.01)
    lean = ui.SliderRef.slot(label="Lattice, lean", min=45, max=90, step=1)


class Tools(ui.Row):
    show = ui.CheckboxGroupRef.slot(options=[{"value": "tiles", "label": "Tiles"}, {"value": "motif", "label": "Motif"}, {"value": "symmetry", "label": "Symmetry elements"}])
    take = ui.ButtonRef.slot(label="Take this tiling to the workbench", icon="arrow-right", variant="outline")


class View(ui.Column):
    head = ui.HeadingRef.slot(size="h2", eyebrow="Wallpaper groups")
    image = ui.ImageRef.slot(alt="The pattern", aspect="1.45", fit="cover")
    tools = Tools.slot(justify="between", wrap=True)
    point = Point.slot(gap=5)
    lattice = Lattice.slot(gap=5)
    said = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(symmetry="", workbench="", **_):
    def out():
        v = Page.view
        s = seen(symmetry)
        d, _t, _n = bench(workbench)
        now = dict(g=s.group.fallback(FIRST), u=s.u.fallback(0.21), w=s.v.fallback(0.13), a=s.stretch.fallback(0.62), b=s.lean.fallback(72.0))
        show, strokes = s.show.fallback("tiles motif symmetry"), nu.Object(s.strokes).fallback([])
        turned = nu.OnAny(*(r.on_change() for r in (s.group, s.u, s.v, s.stretch, s.lean, s.show, s.strokes)))

        def paint(r):
            free = nu.IfDo(of(r, "free"), v.lattice.display(), v.lattice.hide()) >> nu.IfDo(of(r, "leans"), v.lattice.lean.display(), v.lattice.lean.hide())
            return shown(r, v.said, v.image.set(text(r, "src")) >> v.head.set_label(now["g"]) >> v.head.set_subtitle(text(r, "note")) >> v.tools.take.set_disabled(nu.Bool(of(r, "ok")).not_()) >> free)

        draw = nu.let(lambda g, u, w, a, b, o, k: nu.let(paint, r=lab.pattern(g, u, w, a, b, o, k)), **now, o=show, k=strokes)
        drag = lambda ref, slot: nu.ReactLatest(ref.on_input(), lambda ev: nuspace.atomic(slot.set(nu.float(ev["value"]))))
        take = nu.let(lambda t: nu.IfDo(nu.Str(t) != "", put(d, t, 5) >> v.said.set("It is on the workbench now, as a periodic tiling you can edit.")), t=lab.voronoi(*now.values()))
        return nuspace.bracketed(
            v.init() >> v.tools.show.set(nu.Str(show).split(" "))
            >> v.point.u.set(now["u"]) >> v.point.v.set(now["w"]) >> v.lattice.stretch.set(now["a"]) >> v.lattice.lean.set(now["b"])
            >> nu.ParallelAsync(
                nu.Reconcile(turned, draw),
                drag(v.point.u, s.u), drag(v.point.v, s.v), drag(v.lattice.stretch, s.stretch), drag(v.lattice.lean, s.lean),
                nu.ReactEvery(v.tools.show.on_change(), nu.let(lambda k: nuspace.atomic(s.show.set(nu.Str(" ").join(k))), k=nu.List(v.tools.show))),
                nu.ReactEvery(v.tools.take.on_click(), take),
            )
        )

    return out
