"""A design system as a space: tokens, and everything that is drawn from them, live.

- :mod:`.design`: the tokens and what is worked out from them.
- :mod:`.drawings`: html made from the tokens.
- :mod:`.studio`: what a studio and a release keep.
- :mod:`.edits`: changing the tokens, with a history.
- :mod:`.blocks` and :mod:`.jobs`: the Specs.
- :mod:`.pages`: what is on every Page.
- :mod:`.recipes`: the Recipes, one for the space and one for a release.
"""

from . import blocks, jobs
from .recipes import RECIPES


__all__ = ["RECIPES", "SPECS"]


SPECS = (*blocks.SPECS, jobs.BUILD, jobs.TEAM)
