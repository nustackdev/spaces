"""Notes, one page of them, kept as you type."""

from ._kit import bench, nu, nuspace, ui


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Notes", level=3)
    page = ui.MarkdownRef.slot(readonly=False, placeholder="Write here. It is kept as you type.")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, _now, _steps = bench(workbench)
        have = d.notes.fallback("")
        return nuspace.bracketed(v.init() >> v.page.set(have) >> nu.ParallelAsync(
            nu.ReactLatest(v.page.on_change(), nu.let(lambda s: nuspace.atomic(d.notes.set(s)), s=nu.Str(v.page))),
            nu.ReactLatest(d.notes.on_change(), nu.let(lambda s: nu.IfDo(nu.Str(v.page) != s, v.page.set(s)), s=have)),
        ))

    return out
