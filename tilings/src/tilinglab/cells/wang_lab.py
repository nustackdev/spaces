"""Wang tiles: a square filled by a solver, and small periods ruled out exactly."""

from ._kit import atlas, bench, lab, nu, nuspace, of, put, seen, shown, text, ui

STRIPES = "name A periodic set\nwang\ntile 1: a c a b\ntile 2: a b a c\ntile 3: b b a c\ntile 4: a c b b\n"
SETS = [("jeandel-rao", "Jeandel-Rao, 11", atlas.JEANDEL_RAO), ("kari-culik", "Kari-Culik, 13", atlas.KARI_CULIK), ("periodic", "A periodic one, 4", STRIPES)]
ABOUT = {
    "jeandel-rao": "Eleven tiles in four colours. Jeandel and Rao showed by computer that ten are never enough, so this is as small as an aperiodic set can be.",
    "kari-culik": "Read a row as a real number, by the average of its colours. Going up divides by 3 or doubles. Since no product of 2s and 1/3s is 1, no column repeats.",
    "periodic": "Made up here to have something that fails the test: its colours b and c take turns.",
}


class Buttons(ui.Row):
    ask = ui.ButtonRef.slot(label="Look for a period", icon="search")
    take = ui.ButtonRef.slot(label="Take the set to the workbench", icon="arrow-right", variant="outline")


class Side(ui.Column):
    about = ui.TextRef.slot(tone="secondary")
    tiles = ui.ImageRef.slot(alt="The tiles", aspect="2")
    buttons = Buttons.slot(gap=2, wrap=True)
    said = ui.TextRef.slot()
    table = ui.DataTableRef.slot(columns=[{"key": "p", "label": "Vertical period"}, {"key": "a", "label": "Is there a tiling with it?"}], density="compact", label="Periods")


class Both(ui.Row):
    image = ui.ImageRef.slot(alt="A filled square", aspect="1")
    side = Side.slot(gap=3)


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Wang tiles", level=2, subtitle="Squares that may not be turned. Sides that touch must have the same colour.")
    pick = ui.SegmentedControlRef.slot(options=[{"value": k, "label": n} for k, n, _ in SETS])
    both = Both.slot(gap=6, align="start", grow={"image": 1, "side": 1}, stack_below=700)


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(aperiodic="", workbench="", **_):
    def out():
        v = Page.view
        side = v.both.side
        s = seen(aperiodic)
        d, _t, _n = bench(workbench)
        key = s.wang.fallback(SETS[0][0])
        body = nu.Switch(key, {k: nu.Literal(t) for k, _n2, t in SETS}, default=nu.Literal(SETS[0][2]))
        about = nu.Switch(key, {k: nu.Literal(t) for k, t in ABOUT.items()}, default=nu.Literal(""))
        show = (
            v.pick.set(key) >> side.about.set(about) >> side.said.set("") >> side.table.hide()
            >> nu.let(lambda t: nu.let(lambda r: shown(r, side.said, v.both.image.set(text(r, "src"))), r=lab.thumb(t, 5, 1, 1.3)) >> nu.let(lambda r: side.tiles.set(text(r, "src")), r=lab.tileset(t)), t=body)
        )
        answer = lambda r: shown(r, side.said, side.said.set(text(r, "said")) >> side.table.display() >> side.table.set_rows(of(r, "rows")))
        ask = side.buttons.ask.set_loading(True) >> nu.let(answer, r=lab.period(body)) >> side.buttons.ask.set_loading(False)
        return nuspace.bracketed(
            v.init()
            >> nu.ParallelAsync(
                nu.Reconcile(s.wang.on_change(), show),
                nu.ReactEvery(v.pick.on_change(), nu.let(lambda k: nuspace.atomic(s.wang.set(k)), k=nu.Str(v.pick))),
                nu.ReactLatest(side.buttons.ask.on_click(), ask),
                nu.ReactEvery(side.buttons.take.on_click(), put(d, body, 5) >> side.said.set("The set is on the workbench. Take a tile out and see whether it still fills a square.")),
            )
        )

    return out
