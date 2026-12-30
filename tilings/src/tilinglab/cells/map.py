"""The planes, each card showing what its plane shows now."""

from ._kit import atlas, bench, lab, link, nu, nuspace, seen, text, ui

ABOUT = {
    "symmetry": ("Symmetry groups", "The seventeen wallpaper groups. Move a point, draw a motif, read the orbifold."),
    "substitution": ("Substitution tilings", "Twelve known rules, grown and measured."),
    "aperiodic": ("Aperiodic sets", "The spectre and its hats, Wang tiles, periods ruled out."),
    "projection": ("Projection and diffraction", "Multigrids, phasons, and spectra side by side."),
    "workbench": ("Workbench", "Your own tiles and rules, and all that came of them."),
}


class One(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.5", fit="cover")


class View(ui.Grid):
    symmetry = One.slot(title=ABOUT["symmetry"][0], subtitle=ABOUT["symmetry"][1])
    substitution = One.slot(title=ABOUT["substitution"][0], subtitle=ABOUT["substitution"][1])
    aperiodic = One.slot(title=ABOUT["aperiodic"][0], subtitle=ABOUT["aperiodic"][1])
    projection = One.slot(title=ABOUT["projection"][0], subtitle=ABOUT["projection"][1])
    workbench = One.slot(title=ABOUT["workbench"][0], subtitle=ABOUT["workbench"][1])


class Page(nu.Shape):
    view = View.slot(min_cell_width=165, max_columns=5, gap=4)


def cell(**ids):
    def out():
        v = Page.view
        s = {k: seen(ids[k]) for k in ABOUT}
        d, now, steps = bench(ids["workbench"])
        put = lambda k: lambda r: getattr(v, k).media.set(text(r, "src"))
        shelf = atlas.shelf("substitution")
        key = s["substitution"].entry.fallback(shelf[0].key)
        body = nu.Switch(key, {e.key: nu.Literal(e.text) for e in shelf}, default=nu.Literal(shelf[0].text))
        depth = nu.Switch(key, {e.key: nu.Literal(e.depth) for e in shelf}, default=nu.Literal(5))
        y, p = s["symmetry"], s["projection"]
        return nuspace.bracketed(
            v.init() >> nu.Sequential(*(getattr(v, k).set_href(link(ids[k])) for k in ABOUT))
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(y.group.on_change(), y.strokes.on_change()), nu.let(put("symmetry"), r=lab.swatch(y.group.fallback("p4g"), nu.Object(y.strokes).fallback([])))),
                nu.Reconcile(s["substitution"].entry.on_change(), nu.let(put("substitution"), r=lab.thumb(body, depth, 1.5, 1.2))),
                nu.Reconcile(s["aperiodic"].ratio.on_change(), nu.let(put("aperiodic"), r=lab.thumb(lab.edges(s["aperiodic"].ratio.fallback(45.0)), 3, 1.5, 1.2))),
                nu.Reconcile(nu.OnAny(p.order.on_change(), p.total.on_change()), nu.let(lambda r: v.projection.media.set(text(r, "spec")), r=lab.multigrid(p.order.fallback(5), p.total.fallback(0.0), p.phason.fallback(0.0)))),
                nu.Reconcile(nu.OnAny(d.text.on_change(), d.steps.on_change()), nu.let(put("workbench"), r=lab.thumb(now, steps, 1.5, 1.6))),
            )
        )

    return out
