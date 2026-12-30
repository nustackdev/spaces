"""The meme coin market on Solana as a nuspace: launches, trades and a page for every coin, live.

- :mod:`.recipes`: what makes the space, and each Page of it.
- :mod:`.sync`: the job that follows the chain.
- :mod:`.market`: what that job knows and does next, with :mod:`.chain`, which reads a block, and
  :mod:`.curve`, the math of a price.
- :mod:`.state`: what is kept.
- :mod:`.blocks`: what is drawn from it, with :mod:`.text` and :mod:`.avatar`.
"""

from . import blocks
from .recipes import RECIPES
from .sync import SYNC


__all__ = ["RECIPES", "SPECS"]


SPECS = (SYNC, *(getattr(blocks, name) for name in blocks.__all__))
