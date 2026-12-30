"""The same tiling in numbers: its rules, its matrix, what its inflation is."""

from ._kit import atlas, lab, nu, nuspace, of, seen, shown, text, ui
from .known_shown import SHELF


class View(ui.Column):
    head = ui.HeadingRef.slot(label="The rule", level=3)
    rules = ui.Grid.slot(ui.ImageRef.slot(alt="A rule", aspect="1.35"), min_cell_width=130, max_columns=2, gap=2)
    table = ui.DataTableRef.slot(columns=[{"key": "a", "label": "Measured", "wrap": "wrap"}, {"key": "b", "label": "Value", "wrap": "wrap"}], variant="borderless", density="compact", label="Measurements")
    note = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(substitution="", **_):
    def out():
        v = Page.view
        s = seen(substitution)
        key = s.entry.fallback(SHELF[0].key)

        def one(e):
            names = list(lab.parse(e.text).tiles)
            at = lambda i: v.rules[f"r{i}"]
            draw = lambda i, n: nu.let(lambda r: at(i).set(text(r, "src")) >> at(i).display(), r=lab.rule_thumb(e.text, n))
            return nu.Sequential(*(draw(i, n) for i, n in enumerate(names)), *(at(i).hide() for i in range(len(names), 4))) >> nu.let(
                lambda r: shown(r, v.note, v.table.set_rows(of(r, "rows"))), r=lab.measures(e.text, e.depth))

        return nuspace.bracketed(v.init() >> nu.Reconcile(s.entry.on_change(), nu.SwitchDo(key, {e.key: one(e) for e in SHELF})))

    return out
