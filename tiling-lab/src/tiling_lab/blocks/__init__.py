"""The Blocks, a module for each page, and :mod:`.workbench` with some.

Each module names its Specs, called as the page and the Block on it: ``symmetry.pattern``. How they sit
on the pages is in :mod:`tiling_lab.pages`.
"""

from __future__ import annotations

from . import aperiodic, home, projection, substitution, symmetry, workbench


__all__ = ["SPECS"]


SPECS = (
    *home.SPECS,
    *symmetry.SPECS,
    *substitution.SPECS,
    *aperiodic.SPECS,
    *projection.SPECS,
    *workbench.SPECS,
)
