"""The definition as text. What does not read stays here with its error; the bench keeps the last good one."""

from ._kit import bench, lab, nu, nuspace, put, text, ui

HELP = """\
| Write | For |
| --- | --- |
| `inflate phi` | a substitution, scaled by the golden ratio |
| `tile A: 0, 1, e(36)` | a tile by its corners, `e(36)` the unit vector at 36° |
| `rule A:` then `B at (1, 0) turn 72 flip` | what the inflated A is cut into, one piece a line |
| `seam A: 2` | do not draw the second edge, so two halves look whole |
| `lattice (1,0) (0,1)` and `place:` | a periodic tiling instead |
| `grid 5` and `offsets ...` | the dual of a multigrid |
| `wang` and `tile 1: right top left bottom` | Wang tiles by their colours |
| `spectre` and `edges 1 sqrt(3)` | the spectre, its two edge lengths free |

Numbers may use `phi`, `pi`, `i`, `sqrt()` and `e()`. A piece is mirrored first, then turned, then moved.
"""


class Help(ui.Collapsible):
    text = ui.MarkdownRef.slot(value=HELP)


class View(ui.Column):
    code = ui.CodeRef.slot(readonly=False, language="python", min_height=360, max_height=520, line_numbers=True)
    said = ui.StatusPillRef.slot(tone="ok", label="Reads well")
    help = Help.slot(title="How to write one")


class Page(nu.Shape):
    view = View.slot(gap=2)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, _ = bench(workbench)

        def read(typed):
            def judge(c):
                bad = text(c, "error")
                return nu.IfDo(bad == "", v.said.set(tone="ok", label="Reads well") >> put(d, typed), v.said.set(tone="danger", label=bad))

            return nu.let(judge, c=lab.check(typed))

        follow = nu.let(lambda t: nu.IfDo(nu.Str(v.code) != t, v.code.set(t) >> v.said.set(tone="ok", label="Reads well")), t=now)
        return nuspace.bracketed(
            v.init() >> v.code.set(now)
            >> nu.ParallelAsync(
                nu.ReactLatest(v.code.on_change(), nu.let(read, typed=nu.Str(v.code))),
                nu.Reconcile(d.text.on_change(), follow),
            )
        )

    return out
