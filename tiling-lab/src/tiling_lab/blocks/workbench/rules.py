"""The search for rules: all cuts of the inflated tile, and all rules that stay edge to edge."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell_std.state import state

from tiling_lab import edits, search
from tiling_lab.bench import lay
from tiling_lab.blocks._drawing import block
from tiling_lab.state import Lab


__all__ = ["SPECS"]


class Way(ui.Card):
    media = ui.ImageRef.slot(alt="A way to cut it", aspect="1.35")
    note = ui.TextRef.slot(tone="muted", size="sm")
    footer = ui.ButtonRef.slot(label="Use", icon="arrow-up", size="sm", variant="outline")


class Ask(ui.Row):
    cuts = ui.ButtonRef.slot(label="Every way to cut the tile", icon="scissors")
    mirrored = ui.CheckboxRef.slot(label="Mirrored pieces allowed", value=True)
    edges = ui.ButtonRef.slot(
        label="Rules that stay edge to edge", icon="link-2", variant="outline"
    )


class RulesView(ui.Column):
    head = ui.HeadingRef.slot(
        label="Find rules",
        level=3,
        subtitle="Searches all cuts of the inflated tile into the tiles above. Give the tiles and the factor; the "
        "rule may still be missing.",
    )
    ask = Ask.slot(gap=3, wrap=True)
    note = ui.TextRef.slot(tone="secondary")
    ways = ui.Grid.slot(Way, min_cell_width=170, max_columns=6, gap=3)


class Rules(nu.Shape):
    view = RulesView.slot(gap=3)


@nu.host
def _Shown(found: dict, searching: bool, text: str) -> dict:
    """What the search says to the tiling on the bench: nothing, when it was asked about other tiles."""
    if searching:
        note = "Searching in the background. It takes up to a minute, and goes on when you leave."
        return {"note": note, "ways": []}
    if found["text"] != text and not edits.same_tiles(found["text"], text):
        return {"note": "", "ways": []}
    return {"note": found["note"], "ways": found["ways"]}


_Ruled = nu.host(edits.ruled, name="Ruled")


def rules(lab: Lab) -> nu.Nu:
    """Asks the search, and shows what it found. A way is laid on the bench with a click."""
    view, bench = Rules.view, lab.bench
    asks = {search.CUTS: view.ask.cuts, search.EDGES: view.ask.edges}

    def draw(way: nu.Ref) -> nu.Nu:
        card = view.ways[way["key"]]
        titled = card.set_title(way["title"]) >> card.note.set(way["note"])
        return card.media.set(way["src"]) >> titled >> card.footer.init()

    def use(way: nu.Ref) -> nu.Nu:
        ruled = lay(lab, _Ruled(bench.text, way["rules"]))
        return nu.ReactEvery(view.ways[way["key"]].footer.on_click(), ruled)

    def show(said: nu.Ref) -> nu.Nu:
        ways = nu.List(said["ways"])
        keys = ways.iter().map(lambda way: way["key"]).to_list()
        drawn = view.note.set(said["note"]) >> nu.ForEachDo(ways, draw) >> view.ways.keep(keys)
        return drawn >> nu.ForEachParAsync(ways, use)

    def with_search(cell: nu.Ref) -> nu.Nu:
        kept = state(search.Search, cell)

        def busy(what: str) -> nu.Nu:
            going = nu.And(kept.searching, kept.asked["what"] == what)
            return asks[what].set_loading(going) >> asks[what].set_disabled(kept.searching)

        cuts = {"tile": bench.tile, "mirrored": nu.bool(view.ask.mirrored)}
        changes = (kept.searching.on_change(), kept.found.on_change(), bench.text.on_change())
        shown = nu.let(show, said=_Shown(kept.found, kept.searching, bench.text))
        return nu.ParallelAsync(
            nu.ReactLatest(nu.OnAny(*changes), shown, initial=True),
            nu.Reconcile(kept.searching.on_change(), busy(search.CUTS) >> busy(search.EDGES)),
            nu.ReactEvery(
                view.ask.cuts.on_click(), search.begin(cell, search.CUTS, bench.text, **cuts)
            ),
            nu.ReactEvery(view.ask.edges.on_click(), search.begin(cell, search.EDGES, bench.text)),
        )

    return ui.boot(view) >> nu.let(with_search, cell=search.beside())


SPECS = (block("workbench.rules", rules),)
