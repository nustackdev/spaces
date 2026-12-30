"""Pages to watch a store in nuspace, live.

One Recipe makes them, as many times as there are stores::

    Log           what is in the store: its streams, its series
      Messages    one stream, from either end, filtered
      Metrics     one series over a window, as a chart
      Config      which store, how often it is read, how much of it

They only read. What each part is about:

- :mod:`.settings`: what the Pages of one log share, in the State of the Log Page.
- :mod:`.opening`: from the path in there to an open store.
- :mod:`.reads`: what is read of it, each read bounded.
- :mod:`.shown`: from what was read to what is shown. Plain Python.
- :mod:`.blocks`: the programs, a module each. They draw and react, and set up nothing.
- :mod:`.recipes`: what makes the Pages.

This needs nuspace, ``pip install "nulog[space]"``. ``import nulog`` never loads it.
"""

from __future__ import annotations

from .blocks import SPECS
from .recipes import RECIPES


__all__ = ["RECIPES", "SPECS"]
