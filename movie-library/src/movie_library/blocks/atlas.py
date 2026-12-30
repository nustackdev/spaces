"""The atlas: which director makes what, and all that the library keeps."""

from __future__ import annotations

from collections import Counter

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import State
from nustd.ui.lens import LensRef, browse

from movie_library.catalog import Catalog, follow


__all__ = ["ATLAS"]


class GenresView(nu.Shape):
    card = ui.CardRef.slot(title="Who makes what", subtitle="directors into genres")


@nu.host
def _Flows(films: dict, pages: dict) -> list[list]:
    flows = Counter(
        (film["director"], genre)
        for film in films.values()
        for genre in film["genres"]
        if film["director"]
    )
    return [[director, genre, count] for (director, genre), count in sorted(flows.items())]


def genres(library: str) -> nu.Nu:
    chart = GenresView.card["chart"].to(ui.SankeyChart.slot(height=520))
    return follow(library, _Flows, draw=chart.set)


def store(library: str) -> nu.Nu:
    """All that is kept, as it lies in the store, live."""
    # As ``catalog`` has it, less the look for the Cell in ``Store``: the lens reads one store.
    kept = State.cells[library].to(kv.ShapeRef.slot(Catalog))
    return browse(LensRef("store"), Catalog, prefix=kept)


ATLAS = (
    Spec("atlas.genres", "0.1.0", genres),
    Spec("atlas.store", "0.1.0", store),
)
