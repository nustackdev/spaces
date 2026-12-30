"""The Recipe of the whole space: its pages, with their Blocks, and all that a new lab keeps."""

from __future__ import annotations

import nu
import nustd.kv as kv
from nu.lang import UNSET, Unset
from nucell.cell import Cell, add
from nucell.recipe import Recipe
from nucell_std.state import state
from nuspace.page import made, put, spec_args
from nuspace.page.arrangement import LayoutState, Named
from nuspace.std.pages import BOARD

from . import atlas
from .bench import ask, keep
from .first_things import EXPERIMENTS, NOTES, QUESTIONS
from .pages import HOME, PAGES
from .search import NOTHING, SEARCH, Search
from .state import Lab, lab_of


__all__ = ["RECIPES"]


#: What is on the bench and what each page shows at first.
FIRST = {
    "bench": {"text": atlas.PENROSE_KD, "steps": 7, "past": [], "tile": "", "piece": 0},
    "symmetry": {
        "group": "p4g",
        "u": 0.21,
        "v": 0.13,
        "stretch": 0.62,
        "lean": 72.0,
        "show": ["tiles", "motif", "symmetry"],
        "motif": [],
    },
    "substitution": {"key": "penrose-kd", "steps": 8},
    "aperiodic": {"angle": 45.0, "wang": "jeandel-rao"},
    "projection": {
        "order": 5,
        "total": 0.0,
        "phason": 0.0,
        "left": "ammann-beenker",
        "right": "bench",
    },
}


def _page(page: nu.DictArg, name: nu.StrArg, lab: nu.StrArg | Unset = UNSET) -> nu.List[str]:
    """Make one of :mod:`.pages`, and yield its id in a list. Without a ``lab`` it is that itself."""
    page = nu.Dict(page)

    def fill(id: nu.Ref) -> nu.Nu:
        args = spec_args(lab=id if lab is UNSET else lab)
        cell = Cell.from_id(id)

        def block(name: nu.Ref) -> nu.Nu:
            spec = nu.Str("tiling_lab.") + nu.Str(page["name"]) + "." + nu.Str(name)
            return add(id, name, cls=["block"], spec=spec, version="0.1.0", args=args)

        ids = nu.dict(
            cell.children().map(lambda child: nu.Tuple.of(child.name, child.id)).to_list()
        )
        return (
            cell.set_attribute("icon", page["icon"])
            >> nu.ForEachDo(page["blocks"], block)
            >> kv.atomic(state(LayoutState, id).rows.set(Named(page["rows"], ids)))
            >> nu.IfDo(page["searches"], _search(id))
        )

    return made(
        name,
        cls=["page", "mp-proc"],
        spec=f"nuspace.{BOARD.name}",
        version=BOARD.version,
        keep=fill,
    )


def _search(page: nu.Ref) -> nu.Nu:
    """Add a search to a page. It has a process of its own, and works when it is asked."""

    def fill(id: nu.Ref) -> nu.Nu:
        kept = state(Search, id)
        looks = {"icon": "lucide:search"}
        content = {"spec": f"tiling_lab.{SEARCH.name}", "version": SEARCH.version}
        added = add(page, "search", cls=["mp-proc"], attributes=looks, into=id, **content)
        return added >> kv.atomic(kept.searching.set(False) >> kept.found.set(NOTHING))

    return nu.let(fill, id="")


def _first(lab: Lab) -> nu.Nu:
    """All that a new lab keeps."""
    # One by one, as a Shape that is set whole keeps its lists in another way than their refs do.
    shown = (
        getattr(getattr(lab, part), name).set(value)
        for part, held in FIRST.items()
        for name, value in held.items()
    )
    empty = lab.experiments.set({}) >> lab.questions.set({}) >> lab.pages.set({})
    texts, asked = [list(one) for one in EXPERIMENTS], [list(one) for one in QUESTIONS]
    return (
        kv.atomic(nu.Sequential(*shown) >> lab.notes.set(NOTES) >> empty)
        >> nu.ForEachDo(texts, lambda one: keep(lab, one[0], one[1], one[2]))
        >> nu.ForEachDo(asked, lambda one: ask(lab, one[0], one[1]))
    )


def new_lab() -> nu.List[str]:
    """The page of the lab, with the others in it, the first experiments, questions and notes."""

    def fill(ids: nu.Ref) -> nu.Nu:
        id = nu.Str(nu.List(ids)[0])
        lab = lab_of(id)

        def page(one: nu.Ref) -> nu.Nu:
            def place(made: nu.Ref) -> nu.Nu:
                return put(made, id) >> kv.atomic(lab.pages[one["name"]].set(nu.List(made)[0]))

            return nu.let(place, made=_page(one, one["name"], id))

        filled = _first(lab) >> nu.ForEachDo(PAGES, page)
        return nu.let(lambda _: ids, _=filled)

    return nu.List(nu.let(fill, ids=_page(HOME, "tiling-lab")))


LAB_RECIPE = Recipe(
    "lab",
    "The mathematics of tilings: define tiles and rules, grow patches, measure them, find every rule that fits.",
    new_lab,
    {"title": "Tiling lab", "icon": "lucide:hexagon", "menu": "page"},
)

RECIPES = (LAB_RECIPE,)
