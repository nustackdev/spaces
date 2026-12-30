"""The programs of the Pages, a Block each.

- :mod:`.intro`, :mod:`.overview`: the Log Page.
- :mod:`.status`: the line at the top of every Page.
- :mod:`.messages`, :mod:`.metrics`: a Page each.
- :mod:`.config`, :mod:`.about`: the Config Page.

All but the last get ``log``, the id of the Log Page they are for. What a
person picks in one is kept in its State, so it is there after a reload, and
the same in every window.
"""

from __future__ import annotations

from .about import ABOUT
from .config import CONFIG
from .intro import INTRO
from .messages import MESSAGES
from .metrics import METRICS
from .overview import OVERVIEW
from .status import STATUS


__all__ = [
    "ABOUT",
    "CONFIG",
    "INTRO",
    "MESSAGES",
    "METRICS",
    "OVERVIEW",
    "SPECS",
    "STATUS",
]


SPECS = (INTRO, STATUS, OVERVIEW, MESSAGES, METRICS, CONFIG, ABOUT)
