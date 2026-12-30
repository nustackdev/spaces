"""What the generators say about the group, and a board to draw the motif on."""

from ._kit import lab, nu, nuspace, of, seen, shown, ui
from .symmetry_pattern import FIRST


class View(ui.Column):
    head = ui.HeadingRef.slot(label="From the generators", level=3)
    table = ui.DataTableRef.slot(columns=[{"key": "a", "label": "Counted", "wrap": "wrap"}, {"key": "b", "label": "Value", "wrap": "wrap"}], variant="borderless", density="compact", label="The group")
    note = ui.TextRef.slot(tone="muted")
    draw = ui.HeadingRef.slot(label="Draw the motif", level=3, subtitle="Every copy in every pattern follows.")
    board = ui.SketchBoardRef.slot(width=300, height=220, tools=["pen", "line", "rect", "ellipse"], controls=["tools", "undo", "clear"], defaults={"size": 0.03}, label="Motif")
    key = ui.TextRef.slot(tone="muted", size="sm", value="Lens, triangle, square, hexagon: centres of order 2, 3, 4, 6. Solid lines are mirrors, dashed ones glides. Dotted gold is a lattice cell.")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(symmetry="", **_):
    def out():
        v = Page.view
        s = seen(symmetry)
        now = (s.group.fallback(FIRST), s.u.fallback(0.21), s.v.fallback(0.13), s.stretch.fallback(0.62), s.lean.fallback(72.0))
        rows = lambda r: shown(r, v.note, v.table.set_rows(of(r, "rows")))
        strokes = nu.Object(s.strokes).fallback([])
        return nuspace.bracketed(
            v.init() >> v.board.set(strokes)
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(s.group.on_change(), s.u.on_change(), s.v.on_change()), nu.let(rows, r=lab.pattern(*now, "", []))),
                nu.ReactLatest(v.board.on_change(), nu.let(lambda k: nuspace.atomic(s.strokes.set(k)), k=nu.Object(v.board))),
            )
        )

    return out
