"""All seventeen, with the same motif. Pick one to work with."""

from ._kit import lab, nu, nuspace, seen, text, ui
from .symmetry_pattern import FIRST, GROUPS


class Foot(ui.Row):
    sign = ui.TextRef.slot(tone="muted", mono=True, size="sm")
    pick = ui.ButtonRef.slot(label="Show", size="sm", variant="outline")


class One(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.3", fit="cover")
    footer = Foot.slot(justify="between")


class View(ui.Column):
    head = ui.HeadingRef.slot(label="The seventeen", level=3, subtitle="There are no others: Fedorov 1891, Pólya 1924.")
    grid = ui.Grid.slot(One, min_cell_width=140, max_columns=6, gap=3)


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(symmetry="", **_):
    def out():
        v = Page.view
        s = seen(symmetry)
        strokes = nu.Object(s.strokes).fallback([])
        fill = lambda g: nu.let(lambda r: v.grid[g].media.set(text(r, "src")), r=lab.swatch(g, strokes))
        start = nu.Sequential(*(v.grid[g].init() >> v.grid[g].set_title(g) >> v.grid[g].footer.sign.set(lab.W.GROUPS[g][2]) for g in GROUPS))
        mark = nu.let(lambda now: nu.Sequential(*(v.grid[g].footer.pick.set_disabled(nu.Str(now) == g) for g in GROUPS)), now=s.group.fallback(FIRST))
        return nuspace.bracketed(
            v.init() >> start
            >> nu.ParallelAsync(
                nu.Reconcile(s.strokes.on_change(), nu.Sequential(*(fill(g) for g in GROUPS))),
                nu.Reconcile(s.group.on_change(), mark),
                *(nu.ReactEvery(v.grid[g].footer.pick.on_click(), nuspace.atomic(s.group.set(g))) for g in GROUPS),
            )
        )

    return out
