"""The bench's head: what is on it, where to start from, undo, save."""

from nustd import json, time, uuid

from ._kit import START, STEPS, atlas, bench, lab, nu, nuspace, put, text, ui

BLANK = "name New tiling\ninflate 2\ntile A: (0,0), (1,0), (1,1), (0,1)\nrule A:\n  A at (0,0)\n  A at (1,0)\n  A at (0,1)\n  A at (1,1)\n"
OPTIONS = [{"value": e.key, "label": e.name} for e in atlas.ENTRIES] + [{"value": "blank", "label": "A square, to start plain"}]


class Tools(ui.Row):
    start = ui.SelectRef.slot(options=OPTIONS, placeholder="Start from a known one", searchable=True)
    undo = ui.ButtonRef.slot(label="Undo", icon="undo-2", variant="ghost")
    save = ui.ButtonRef.slot(label="Save experiment", icon="bookmark")


class Head(ui.Row):
    name = ui.InlineEditRef.slot(label="Name", placeholder="Name it")
    tools = Tools.slot(gap=2, basis={"start": 230})


class View(ui.Column):
    title = ui.HeadingRef.slot(label="Workbench", size="h2", subtitle="Write a tiling, grow it, measure it, change it. Every known one can be laid here and altered.")
    head = Head.slot(justify="between", wrap=True)
    said = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, steps = bench(workbench)
        t = v.head.tools

        def begin(key):
            pick = nu.SwitchDo(key, {e.key: put(d, e.text, e.depth) for e in atlas.ENTRIES} | {"blank": put(d, BLANK, 4)})
            return pick >> v.said.set("")

        def undo():
            past = nu.List(nu.Object(d.past).fallback([]))
            back = lambda p: d.text.set(p[nu.List(p).len() - 1]) >> d.past.set(nu.List(p)[: nu.List(p).len() - 1])
            return nuspace.atomic(nu.IfDo(past.len() > 0, nu.let(back, p=past)))

        def save():
            def write(f, at, id, body, n):
                row = nu.Dict.of(name=text(f, "name"), text=body, steps=n, saved=at, facts=text(f, "facts"), remark="")
                bad = text(f, "error")
                return nu.IfDo(bad == "", nuspace.atomic(d.experiments[nu.Str(id)].set(row)) >> v.said.set("Saved with its measurements."), v.said.set(bad))

            return v.head.tools.save.set_loading(True) >> nu.let(
                lambda body, n: nu.let(lambda f, at, id: write(f, at, id, body, n), f=lab.facts(body, n), at=time.time(), id=nu.str(uuid.uuid4())),
                body=now, n=steps,
            ) >> v.head.tools.save.set_loading(False)

        rename = nu.let(lambda s: put(d, lab.renamed(now, s)), s=nu.Str(v.head.name))
        return nuspace.bracketed(
            nuspace.atomic(d.text.init(START) >> d.steps.init(STEPS) >> d.experiments.init({}) >> d.questions.init({}))
            >> v.init()
            >> nu.ParallelAsync(
                nu.Reconcile(d.text.on_change(), nu.let(lambda c: v.head.name.set(text(c, "name")), c=lab.check(now))),
                nu.Reconcile(d.past.on_change(), nu.let(lambda n: t.undo.set_disabled(n == 0), n=nu.List(nu.Object(d.past).fallback([])).len())),
                nu.ReactEvery(t.start.on_change(), nu.let(begin, key=nu.Str(t.start))),
                nu.ReactEvery(t.undo.on_click(), undo()),
                nu.ReactEvery(t.save.on_click(), save()),
                nu.ReactEvery(v.head.name.on_change(), rename),
            )
        )

    return out
