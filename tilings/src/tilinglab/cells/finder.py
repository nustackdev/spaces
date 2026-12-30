"""The rule finder. It searches all the ways to cut the inflated tile, and says when the list is complete."""

from nustd import kv

from ._kit import bench, lab, nu, nuspace, of, put, text, ui

MOST = 24


class Found(nu.Shape):
    ways = kv.PrimitiveListRef.slot()
    said = kv.StrRef.slot()
    text = kv.StrRef.slot()  # what was searched


class Way(ui.Card):
    media = ui.ImageRef.slot(alt="A way to cut it", aspect="1.35")
    note = ui.TextRef.slot(tone="muted", size="sm")
    footer = ui.ButtonRef.slot(label="Use", icon="arrow-up", size="sm", variant="outline")


class Ask(ui.Row):
    find = ui.ButtonRef.slot(label="Every way to cut the tile", icon="scissors")
    mirror = ui.CheckboxRef.slot(label="Mirrored pieces allowed", value=True)
    meet = ui.ButtonRef.slot(label="Rules that stay edge to edge", icon="link-2", variant="outline")


class View(ui.Column):
    head = ui.HeadingRef.slot(label="Find rules", level=3, subtitle="Searches all cuts of the inflated tile into the tiles above. Give the tiles and the factor; the rule may still be missing.")
    ask = Ask.slot(gap=3, wrap=True)
    said = ui.TextRef.slot(tone="secondary")
    ways = ui.Grid.slot(Way, min_cell_width=170, max_columns=6, gap=3)


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, _ = bench(workbench)
        mine = nuspace.Cell.from_entry(nuspace.Here.cell).state(Found)
        kept = nu.List(nu.Object(mine.ways).fallback([]))
        card = lambda i: v.ways[f"w{i}"]

        def keep(r):
            bad = text(r, "error")
            good = nuspace.atomic(mine.ways.set(of(r, "ways")) >> mine.said.set(text(r, "said")) >> mine.text.set(now))
            return nu.IfDo(bad == "", good, nuspace.atomic(mine.ways.set([]) >> mine.said.set(bad) >> mine.text.set(now)))

        def search(button, answer):
            wait = v.said.set("Searching in a process of its own. This can take up to a minute.")
            return button.set_loading(True) >> wait >> nu.let(keep, r=answer) >> button.set_loading(False)

        def draw(ways):
            one = lambda i: nu.let(lambda w: card(i).media.set(text(w, "src")) >> card(i).set_title(text(w, "title")) >> card(i).note.set(text(w, "note")) >> card(i).display(), w=nu.List(ways)[i])
            return v.said.set(mine.said.fallback("")) >> nu.Sequential(*(nu.IfDo(nu.List(ways).len() > i, one(i), card(i).hide()) for i in range(MOST)))

        use = lambda i: nu.ReactEvery(card(i).footer.on_click(), nu.let(lambda w: put(d, lab.ruled(now, of(w, "rules"))), w=kept[i]))
        return nuspace.bracketed(
            v.head.init() >> v.ask.init() >> v.said.init() >> v.ways.init()
            >> nu.Sequential(*(card(i).init() >> card(i).hide() for i in range(MOST)))
            >> nu.ParallelAsync(
                nu.ReactEvery(v.ask.find.on_click(), nu.let(lambda t, m: search(v.ask.find, lab.find(now, t, m)), t=d.tile.fallback(""), m=nu.bool(v.ask.mirror))),
                nu.ReactEvery(v.ask.meet.on_click(), search(v.ask.meet, lab.meet(now))),
                nu.Reconcile(nu.OnAny(mine.ways.on_change(), mine.said.on_change(), d.text.on_change()), nu.let(
                    lambda ok: nu.IfDo(ok, nu.let(draw, ways=kept), nu.let(draw, ways=nu.List([])) >> v.said.set("")), ok=lab.fits(now, mine.text.fallback("")))),
                *(use(i) for i in range(MOST)),
            )
        )

    return out
