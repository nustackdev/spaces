"""The experiments: each a definition with what was measured when it was kept. Lay one back on the bench to go on."""

import json as _json

from ._kit import atlas, bench, lab, nu, nuspace, put, text, ui


@nu.host
def Rows(experiments):
    """The experiments side by side, one row each."""
    word = lambda x: "" if x is None else ("yes" if x else "no") if isinstance(x, bool) else f"{x:.5g}" if isinstance(x, float) else str(x)
    out = []
    for key, e in dict(experiments or {}).items():
        f = _json.loads(e.get("facts") or "{}")
        settled = f.get("stars_settled")
        out.append({
            "id": key, "name": e.get("name", ""), "inflation": word(f.get("inflation")), "poly": f.get("minpoly") or "", "pisot": word(f.get("pisot")),
            "stars": word(f.get("vertex_stars")) + ("" if settled in (None, True) else " ↑"), "pairs": "" if "neighbours" not in f else str(f["neighbours"]) if f["finite"] else "do not close", "ways": word(f.get("orientations")) + ("" if f.get("ways_settled") in (None, True) else " ↑"),
            "ee": word(f.get("edge_to_edge")), "rot": word(f.get("rotation")), "valid": word(f.get("valid")),
        })
    return out


class Foot(ui.Row):
    lay = ui.ButtonRef.slot(label="Lay on the bench", icon="arrow-up", size="sm", variant="outline")
    drop = ui.ButtonRef.slot(icon="trash-2", tooltip="Delete this experiment", size="sm", variant="ghost")


class One(ui.Card):
    media = ui.ImageRef.slot(alt="", aspect="1.6", fit="cover")
    facts = ui.TextRef.slot(tone="secondary", size="sm")
    remark = ui.TextAreaRef.slot(placeholder="Add a remark", size="sm", rows=1, auto_resize=True)
    footer = Foot.slot(justify="between")


COLUMNS = [
    {"key": "name", "label": "Experiment", "min_width": 150}, {"key": "inflation", "label": "Inflation", "kind": "number"}, {"key": "poly", "label": "Root of"},
    {"key": "pisot", "label": "Pisot"}, {"key": "ee", "label": "Edge to edge"}, {"key": "stars", "label": "Corners"},
    {"key": "pairs", "label": "Neighbour pairs"}, {"key": "ways", "label": "Directions"}, {"key": "rot", "label": "Diffraction"},
]


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Experiments", level=3)
    none = ui.TextRef.slot(tone="muted")
    cards = ui.Grid.slot(One, min_cell_width=220, max_columns=4, gap=4)
    table = ui.DataTableRef.slot(columns=COLUMNS, row_key="id", density="compact", label="Experiments side by side", clickable_rows=True)
    foot = ui.TextRef.slot(tone="muted", size="sm")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, _now, _steps = bench(workbench)

        def one(key):
            c, e = v.cards[key], d.experiments[key]
            draw = nu.IfDo(e.exists(), (
                c.set_title(e.name.fallback("")) >> c.facts.set(lab.summary(e.facts.fallback("{}"))) >> c.remark.set(e.remark.fallback(""))
                >> nu.let(lambda t, n: nu.let(lambda r: c.media.set(text(r, "src")), r=lab.thumb(t, n, 1.6, 1.5)), t=e.text.fallback(atlas.CHAIR), n=e.steps.fallback(4))
            ))
            return nu.TryCatch(
                c.init() >> nu.ParallelAsync(
                    nu.Reconcile(e.on_change(), draw),
                    nu.ReactEvery(c.footer.lay.on_click(), put(d, e.text.fallback(atlas.CHAIR), e.steps.fallback(4))),
                    nu.ReactEvery(c.footer.drop.on_click(), nuspace.atomic(e.erase())),
                    nu.ReactEvery(c.remark.on_change(), nu.let(lambda s: nuspace.atomic(e.remark.set(s)), s=nu.Str(c.remark))),
                ),
                finally_=v.cards.remove(key),
            )

        def table(rows):
            some = nu.List(rows).len() > 0
            return nu.IfDo(some, (
                v.none.hide() >> v.table.display() >> v.table.set_rows(rows) >> v.foot.set("↑ was still rising at the last step. Click a row to lay it on the bench.")
            ), v.table.hide() >> v.foot.set("") >> v.none.display() >> v.none.set("Nothing kept yet. Save what is on the bench and it appears here with its measurements."))

        lay = lambda ev: nu.let(lambda key: put(d, d.experiments[nu.Str(key)].text.fallback(atlas.CHAIR), d.experiments[nu.Str(key)].steps.fallback(4)), key=ev["key"])
        return nuspace.bracketed(
            nuspace.atomic(d.experiments.init({}))
            >> v.init()
            >> nu.ParallelAsync(
                nu.ReconcileLatestEach(nu.list(d.experiments.keys()), d.experiments.on_children_change(), one),
                nu.Reconcile(d.experiments.on_change(), nu.let(table, rows=Rows(d.experiments.extract()))),
                nu.ReactEvery(v.table.on_row_click(), lay),
            )
        )

    return out
