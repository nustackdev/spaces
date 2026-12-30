"""The workbench: a tiling as text, grown, measured and changed, and all that came of it.

- :mod:`.bench`: what is on it, its text, its patch and its rules.
- :mod:`.measured`: what is computed from it.
- :mod:`.rules`: the search for every rule there is.
- :mod:`.kept`: the experiments, the questions and the notes.
"""

from __future__ import annotations

from . import bench, kept, measured, rules


__all__ = ["SPECS"]


SPECS = (*bench.SPECS, *measured.SPECS, *rules.SPECS, *kept.SPECS)
