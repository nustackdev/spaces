"""Long searches, in a Cell of their own: they go on when no page is open, and no page waits for them.

A page that has one asks it with :func:`begin` and follows its State, :class:`Search`. The Cell has the
class ``mp-proc``, so it works in its own process.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import Future
from dataclasses import replace
from threading import Thread
from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.state import state
from nucell_std.sys import ctl

from . import draw, wang
from .dissect import alike, dissections, edge_to_edge
from .lang import parse, spell
from .measure import stars
from .patch import grow


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["CUTS", "EDGES", "NOTHING", "PERIOD", "SEARCH", "Search", "begin", "beside"]


#: What can be looked for: all cuts of a tile, all rules that stay edge to edge, a period of Wang tiles.
CUTS, EDGES, PERIOD = "cuts", "edges", "period"

#: The most ways that are shown, of all that are found.
SHOWN = 24


class Search(nu.Shape):
    """What the Cell of a search keeps."""

    #: ``{what, text, tile, mirrored}``, the last two for :data:`CUTS`.
    asked = kv.ObjectRef.slot()
    #: From the ask until the answer.
    searching = kv.BoolRef.slot()
    #: ``{text, note, ways, rows}``: what it was asked about, the answer in words, and what was found.
    #: ``ways`` are ``{key, title, note, src, rules}``, ``rows`` a period and whether there is one.
    found = kv.ObjectRef.slot()


#: What a search has found before the first one.
NOTHING = {"text": "", "note": "", "ways": [], "rows": []}


# --- the searches ---


def _s(count: int) -> str:
    return "" if count == 1 else "s"


def _cuts(text: str, tile: str, mirrored: bool) -> dict:
    """Every way to cut the inflated tile into tiles."""
    d = parse(text)
    if d.kind != "substitution":
        return {"note": "Dissections are for substitutions: say inflate and give the tiles."}
    tile = tile if tile in d.tiles else next(iter(d.tiles))
    got = dissections(d, tile, max_ways=240, seconds=25, flips=mirrored)
    count = len(got.ways)
    cut = f"to cut the inflated {tile} into these tiles"
    if got.complete and count:
        said = f"There {'is' if count == 1 else 'are'} exactly {count} way{_s(count)} {cut}."
    elif got.complete:
        said = f"There is no way {cut}."
    elif count:
        said = f"At least {count} way{_s(count)} {cut}. Stopped early, so there may be more."
    else:
        said = f"Stopped early, with no way found {cut}. There may be one."
    note = f"{said} {got.tried:,} placements tried in {got.seconds:.1f} s."

    def way(i: int, kids: list) -> dict:
        flipped = sum(kid.flip for kid in kids)
        return {
            "key": f"cut-{i}",
            "title": f"Way {i + 1}",
            "note": f"{len(kids)} pieces, {flipped} mirrored",
            "src": draw.uri(draw.rule(d, tile, 0, 220, 1.35, numbers=False, kids=kids)),
            "rules": {tile: [spell(kid) for kid in kids]},
        }

    return {"note": note, "ways": [way(i, kids) for i, kids in enumerate(got.ways[:SHOWN])]}


def _edges(text: str) -> dict:
    """Every full set of rules whose tiles meet edge to edge."""
    d = parse(text)
    if d.kind != "substitution":
        return {"note": "This search is for substitutions."}
    got = edge_to_edge(d, seconds=45, most=200)
    groups, count = alike(d, got.found)[:SHOWN], len(got.found)
    note = (
        f"{got.tried:,} of {got.total:,} full sets of rules tried. {count} stay{'s' * (count == 1)} edge to edge "
        f"for seven steps, in {len(groups)} group{_s(len(groups))} with the same corners."
    )
    if not got.complete:
        note += " Stopped early, so there may be more."

    def way(i: int, rules: dict, same: int) -> dict:
        p = grow(replace(d, rules=rules), 7, 1500)
        return {
            "key": f"edge-{i}",
            "title": f"{stars(p)['kinds']} kinds of corner",
            "note": f"{same} labelling{_s(same)}",
            "src": draw.uri(draw.svg(p, px=220, aspect=1.35, zoom=1.5)),
            "rules": {tile: [spell(kid) for kid in kids] for tile, kids in rules.items()},
        }

    return {"note": note, "ways": [way(i, *group) for i, group in enumerate(groups)]}


def _period(text: str, upto: int = 6) -> dict:
    """Whether the Wang tiles have a tiling with a small vertical period."""
    tiles = [sides for _, sides in parse(text).wang]
    side, stuck = wang.largest_square(tiles, 10)
    answers: dict[int, bool | None] = {}
    for period in range(1, upto + 1):
        answers[period] = wang.period(tiles, period)
        if answers[period] is not False:
            break
    last = max(answers)
    ruled_out = [period for period, answer in answers.items() if answer is False]
    if answers[last]:
        note = f"There is a tiling with vertical period {last}, so this set is not aperiodic."
    elif stuck:
        note = f"No square of side {side + 1} can be filled, so these tiles do not tile the plane."
    elif ruled_out:
        note = (
            f"No tiling of the plane by this set has a vertical period of {ruled_out[-1]} or less. "
            "This is decided exactly, not sampled."
        )
    else:
        note = "Not decided."
    said = {True: "yes", False: "no", None: "too many columns to decide"}
    return {"note": note, "rows": [[period, said[answer]] for period, answer in answers.items()]}


async def _aside(fn: Callable[..., dict], **asked: object) -> dict:
    """``fn`` on a thread that no exit waits for, so a space can be closed while it searches."""
    done: Future = Future()
    done.set_running_or_notify_cancel()

    def work() -> None:
        try:
            done.set_result(fn(**asked))
        except Exception as error:
            done.set_exception(error)

    Thread(target=work, daemon=True).start()
    return await asyncio.wrap_future(done)


@nu.host
async def _Found(asked: dict) -> dict:
    asked = dict(asked)
    look = {CUTS: _cuts, EDGES: _edges, PERIOD: _period}[asked.pop("what")]
    return NOTHING | {"text": asked["text"]} | await _aside(look, **asked)


# --- the Cell ---


def search() -> nu.Nu:
    """Look for what was asked. One that is cut off begins again."""
    mine = state(Search)
    answer = nu.let(
        lambda found: kv.atomic(mine.found.set(found) >> mine.searching.set(False)),
        found=_Found(kv.atomic(mine.asked)),
    )
    return nu.IfDo(kv.atomic(mine.searching), answer)


SEARCH = Spec("search", "0.1.0", search)


def beside() -> nu.Str:
    """The id of the search on the page of this Block."""
    cells = Cell.from_id(Here.cell).parent().children()
    return cells.filter(lambda cell: cell.spec == f"tiling_lab.{SEARCH.name}").first().id


def begin(cell: nu.StrArg, what: str, text: nu.StrArg, **how: nu.Nu) -> nu.Nu:
    """Have the search look for something. ``how`` is what else it is asked."""
    kept = state(Search, cell)
    asked = kept.asked.set(nu.Dict.of(what=what, text=text, **how))
    return kv.atomic(asked >> kept.searching.set(True) >> ctl.wake(cell))
