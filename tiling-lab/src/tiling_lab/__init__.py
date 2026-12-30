"""A lab for the mathematics of tilings: define tiles and rules, grow patches, measure them, find every rule that fits.

The mathematics, plain Python with no nu in it:

- :mod:`.lang`: the language a tiling is written in, and :mod:`.edits`, changes to such a text.
- :mod:`.patch`: growing one. :mod:`.wang`: the solver for Wang tiles, and their periods.
- :mod:`.measure`: algebra, corners, neighbour pairs and diffraction.
- :mod:`.dissect`: the searches for rules.
- :mod:`.wallpaper`: the seventeen groups. :mod:`.families`: multigrids and spectres by their numbers.
- :mod:`.atlas`: the tilings that are known.
- :mod:`.draw`, :mod:`.pictures`, :mod:`.report`, :mod:`.evidence`: all of it as pictures, rows and words.

The space:

- :mod:`.state`: what a lab keeps. :mod:`.bench`: what is done with it.
- :mod:`.blocks`: the Specs of its Blocks. :mod:`.search`: that of the long searches.
- :mod:`.pages` and :mod:`.first_things`: what is on every page, and what a new lab starts with.
- :mod:`.recipes`: what makes it.
"""

from .blocks import SPECS as BLOCKS
from .recipes import RECIPES
from .search import SEARCH


__all__ = ["RECIPES", "SPECS"]


SPECS = (*BLOCKS, SEARCH)
