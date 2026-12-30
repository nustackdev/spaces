"""de Bruijn's multigrid: families of parallel lines, dualised to rhombs, with the diffraction beside it."""

from ._kit import bench, lab, nu, nuspace, put, seen, shown, text, ui


class Controls(ui.Row):
    total = ui.SliderRef.slot(min=0, max=1, step=0.01, label="Sum of the offsets")
    phason = ui.SliderRef.slot(min=-1, max=1, step=0.01, label="Phason: move the window, not the plane")


class Two(ui.Row):
    image = ui.ImageRef.slot(alt="The rhomb tiling", aspect="1.25", fit="cover")
    spec = ui.ImageRef.slot(alt="Its diffraction", aspect="1", fit="cover", zoom=True)


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Order without a period", size="h2", eyebrow="Projection and diffraction", subtitle=(
        "Draw n families of parallel lines and put a rhomb at each crossing. The same tilings come from cutting an n-dimensional lattice. "
        "Slide the phason and tiles flip in place, while the bright spots stay where they are."))
    order = ui.SegmentedControlRef.slot(options=[{"value": str(n), "label": f"{n} lines"} for n in (4, 5, 6, 7, 8, 9, 11, 12)], label="Families")
    two = Two.slot(gap=4, align="start", grow={"image": 5, "spec": 4}, stack_below=700)
    controls = Controls.slot(gap=5)
    said = ui.TextRef.slot(tone="secondary")
    note = ui.TextRef.slot(tone="muted")
    take = ui.ButtonRef.slot(label="Take this tiling to the workbench", icon="arrow-right", variant="outline")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(projection="", workbench="", **_):
    def out():
        v = Page.view
        s = seen(projection)
        d, _t, _n = bench(workbench)
        order, total, phason = s.order.fallback(5), s.total.fallback(0.0), s.phason.fallback(0.0)
        ask = lab.multigrid(order, total, phason)
        paint = lambda r: shown(r, v.note, v.two.image.set(text(r, "src")) >> v.two.spec.set(text(r, "spec")) >> v.said.set(text(r, "said")) >> v.note.set(text(r, "note")))
        drag = lambda ref, slot: nu.ReactLatest(ref.on_input(), lambda ev: nuspace.atomic(slot.set(nu.float(ev["value"]))))
        return nuspace.bracketed(
            v.init() >> v.order.set(nu.str(order)) >> v.controls.total.set(total) >> v.controls.phason.set(phason)
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(s.order.on_change(), s.total.on_change(), s.phason.on_change()), nu.let(paint, r=ask)),
                drag(v.controls.total, s.total), drag(v.controls.phason, s.phason),
                nu.ReactEvery(v.order.on_change(), nu.let(lambda n: nuspace.atomic(s.order.set(n)), n=nu.int(v.order))),
                nu.ReactEvery(v.take.on_click(), nu.let(lambda r: put(d, text(r, "text"), 6) >> v.note.set("It is on the workbench, its offsets in the text."), r=ask)),
            )
        )

    return out
