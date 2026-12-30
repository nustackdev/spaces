"""The Recipe makes the space, with all that is on its pages."""

import nu
import nuspace
import nustd.kv as kv
from nucell.cell import Cell
from nucell.store import ROOT, Store, init_store
from nucell_std.state import State

from tiling_lab.pages import HOME, PAGES
from tiling_lab.state import lab_of


class Out(nu.Shape):
    names = nu.ObjectRef.slot()
    experiments = nu.ObjectRef.slot()
    questions = nu.IntRef.slot()


def test_the_recipe_makes_the_space():
    def look(ids):
        page = Cell.from_id(nu.List(ids)[0])
        lab = lab_of(page)
        return (
            Out.names.set(page.descendants().map(lambda cell: cell.name).to_list())
            >> Out.experiments.set(kv.atomic(lab.experiments.extract()))
            >> Out.questions.set(kv.atomic(lab.questions.len()))
        )

    got = {}
    program = nu.let(look, ids=nuspace.add("tiling_lab.lab", ROOT))
    stores = kv.memory_navigator(tags=(Store,)), kv.memory_navigator(tags=(State,))
    term = nu.With(*stores, body=init_store() >> program)
    nu.run_in_loop(term, nu.Context().bind(dict, got, Out))

    pages = [HOME, *PAGES]
    blocks = [block for page in pages for block in page["blocks"]]
    searches = ["search" for page in pages if page["searches"]]
    assert sorted(got["names"]) == sorted([page["name"] for page in PAGES] + blocks + searches)
    assert len(got["experiments"]) == 8
    assert all(one["facts"]["valid"] for one in got["experiments"].values())
    assert got["questions"] == 4
