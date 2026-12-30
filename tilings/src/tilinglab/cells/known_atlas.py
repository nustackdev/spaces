"""The shelf: twelve substitutions, each drawn from its rule when the page opens."""

from ._kit import lab, nu, nuspace, seen, text, ui
from .known_shown import SHELF


class One(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.5", fit="cover")
    by = ui.TextRef.slot(tone="muted", size="sm")
    footer = ui.ButtonRef.slot(label="Show", size="sm", variant="outline")


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Atlas", level=3)
    grid = ui.Grid.slot(One, min_cell_width=190, max_columns=4, gap=4)


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(substitution="", **_):
    def out():
        v = Page.view
        s = seen(substitution)
        picture = lambda e: nu.let(lambda r: v.grid[e.key].media.set(text(r, "src")), r=lab.thumb(e.text, e.depth, 1.5, 1.5))
        start = nu.Sequential(*(v.grid[e.key].init() >> v.grid[e.key].set_title(e.name) >> v.grid[e.key].by.set(e.by) for e in SHELF))
        draw = nu.Sequential(*(picture(e) for e in SHELF))
        mark = nu.let(lambda now: nu.Sequential(*(v.grid[e.key].footer.set_disabled(nu.Str(now) == e.key) for e in SHELF)), now=s.entry.fallback(SHELF[0].key))
        return nuspace.bracketed(v.init() >> start >> nu.ParallelAsync(
            draw,
            nu.Reconcile(s.entry.on_change(), mark),
            *(nu.ReactEvery(v.grid[e.key].footer.on_click(), nuspace.atomic(s.entry.set(e.key) >> s.steps.set(e.depth))) for e in SHELF),
        ))

    return out
