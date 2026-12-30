"""Small showcases of what can be built on nuspace, each a Page to open, read and copy from.

A module each. The first that is worth reading is :mod:`.counter`, then:

- Kinds of Pages: :mod:`.chat`, :mod:`.log`, :mod:`.feed`, :mod:`.long_list`, :mod:`.document`,
  :mod:`.kanban`, :mod:`.board`, :mod:`.notebook`, :mod:`.slides` and :mod:`.article`.
- Something that goes on: :mod:`.counter` and :mod:`.live_chart`.
- Whole pages from the ui kit: :mod:`.dashboard`, :mod:`.catalog`, :mod:`.instrument`,
  :mod:`.settings` and :mod:`.landing`. What they share is in :mod:`.site`, and what they are about in
  :mod:`.observatory`.

What more than one of them uses:

- :mod:`.recipe`: the Recipe of a showcase, and putting Blocks on a new Page.
- :mod:`.blocks`: a text, a number, a chart and a table, which only draw.
- :mod:`.ticking`: something done again and again, once for all windows.

And :mod:`.space` has them all on one Page.
"""

from . import (
    article,
    blocks,
    board,
    catalog,
    chat,
    counter,
    dashboard,
    document,
    feed,
    instrument,
    kanban,
    landing,
    live_chart,
    log,
    long_list,
    notebook,
    settings,
    site,
    slides,
    space,
)


__all__ = ["RECIPES", "SPECS"]


#: In the order they have on the Page and in the menu.
SHOWCASES = (
    chat,
    document,
    kanban,
    board,
    notebook,
    log,
    feed,
    slides,
    article,
    long_list,
    counter,
    live_chart,
    dashboard,
    catalog,
    instrument,
    settings,
    landing,
)

SPECS = tuple(spec for one in (space, *SHOWCASES, blocks, site) for spec in one.SPECS)

# The first Recipe of a showcase makes its Page.
RECIPES = (
    *space.space_recipes([f"showcase.{one.RECIPES[0].name}" for one in SHOWCASES]),
    *(recipe for one in (*SHOWCASES, blocks) for recipe in one.RECIPES),
)
