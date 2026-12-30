"""Two diffraction patterns side by side: any two known tilings, or one and what is on the bench."""

from ._kit import atlas, bench, lab, nu, nuspace, seen, shown, text, ui

OPTIONS = [{"value": "bench", "label": "What is on the workbench"}] + [{"value": e.key, "label": e.name} for e in atlas.ENTRIES]


class Side(ui.Column):
    pick = ui.SelectRef.slot(options=OPTIONS, searchable=True)
    spec = ui.ImageRef.slot(alt="Diffraction", aspect="1", fit="cover", zoom=True)
    tiling = ui.ImageRef.slot(alt="The tiling", aspect="2.6", fit="cover")
    said = ui.TextRef.slot(tone="secondary")


class Two(ui.Row):
    left = Side.slot(gap=3)
    right = Side.slot(gap=3)


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Compare two", level=2, subtitle="Computed from the corners of a patch, on a log scale. The brightest spot is the middle.")
    two = Two.slot(gap=6, align="start", stack_below=640)


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(projection="", workbench="", **_):
    def out():
        v = Page.view
        s = seen(projection)
        d, on, steps = bench(workbench)

        def side(w, slot, first):
            key = slot.fallback(first)
            body = nu.Switch(key, {"bench": on, **{e.key: nu.Literal(e.text) for e in atlas.ENTRIES}}, default=on)
            n = nu.Switch(key, {"bench": steps, **{e.key: nu.Literal(e.depth) for e in atlas.ENTRIES}}, default=steps)
            draw = nu.let(lambda t, k: (
                nu.let(lambda r: shown(r, w.said, w.tiling.set(text(r, "src"))), r=lab.thumb(t, k, 2.6, 1.3))
                >> nu.let(lambda r: shown(r, w.said, w.spec.set(text(r, "src")) >> w.said.set(text(r, "said") + " " + text(r, "from"))), r=lab.spectrum(t, k))
            ), t=body, k=n)
            return (
                nu.Reconcile(nu.OnAny(slot.on_change(), d.text.on_change(), d.steps.on_change()), w.pick.set(key) >> draw),
                nu.ReactEvery(w.pick.on_change(), nu.let(lambda k: nuspace.atomic(slot.set(k)), k=nu.Str(w.pick))),
            )

        return nuspace.bracketed(v.init() >> nu.ParallelAsync(*side(v.two.left, s.left, "ammann-beenker"), *side(v.two.right, s.right, "bench")))

    return out
