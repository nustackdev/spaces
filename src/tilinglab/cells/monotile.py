"""One tiling, all its shapes: the spectre's two edge lengths pulled apart, live."""

from ._kit import bench, lab, nu, nuspace, put, seen, shown, text, ui

STOPS = {"comet": 0.0, "turtle": 30.0, "spectre": 45.0, "hat": 60.0, "chevron": 90.0}


class Stops(ui.Row):
    comet = ui.ButtonRef.slot(label="Comets", size="sm", variant="ghost")
    turtle = ui.ButtonRef.slot(label="Turtles", size="sm", variant="ghost")
    spectre = ui.ButtonRef.slot(label="Spectre", size="sm", variant="ghost")
    hat = ui.ButtonRef.slot(label="Hats", size="sm", variant="ghost")
    chevron = ui.ButtonRef.slot(label="Chevrons", size="sm", variant="ghost")


class View(ui.Column):
    head = ui.HeadingRef.slot(label="One tiling, many tiles", size="h2", eyebrow="Aperiodic monotiles", subtitle=(
        "Every corner of the spectre tiling is a sum of unit steps in twelve directions. Stretch the six even directions by one length and the six odd ones by another, "
        "and the same tiling is made of hats and turtles. Drag to go through all of them."))
    image = ui.ImageRef.slot(alt="The tiling at this ratio", aspect="1.7", fit="cover")
    ratio = ui.SliderRef.slot(min=0, max=90, step=0.5, label="Balance of the two edge lengths, as an angle", value=45)
    stops = Stops.slot(justify="between", wrap=True, gap=1)
    said = ui.TextRef.slot(tone="secondary")
    take = ui.ButtonRef.slot(label="Take this one to the workbench", icon="arrow-right", variant="outline")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(aperiodic="", workbench="", **_):
    def out():
        v = Page.view
        s = seen(aperiodic)
        d, _t, _n = bench(workbench)
        ratio = s.ratio.fallback(45.0)
        draw = nu.let(lambda x: nu.let(lambda r: shown(r, v.said, v.image.set(text(r, "src")) >> v.said.set(text(r, "said"))), r=lab.morph(x)), x=ratio)
        go = lambda name, at: nu.ReactEvery(getattr(v.stops, name).on_click(), nuspace.atomic(s.ratio.set(at)) >> v.ratio.set(at))
        return nuspace.bracketed(
            v.init() >> v.ratio.set(ratio)
            >> nu.ParallelAsync(
                nu.Reconcile(s.ratio.on_change(), draw),
                nu.ReactLatest(v.ratio.on_input(), lambda ev: nuspace.atomic(s.ratio.set(nu.float(ev["value"])))),
                *(go(name, at) for name, at in STOPS.items()),
                nu.ReactEvery(v.take.on_click(), nu.let(lambda t: put(d, t, 3) >> v.said.set("It is on the workbench, with its edge lengths in the text."), t=lab.edges(ratio))),
            )
        )

    return out
