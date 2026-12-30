"""The Blocks, a module for each, or for those of one Page. All but one take ``sync``, the id of the Cell they read."""

from .coin import COIN
from .coins import COINS
from .launches import LAUNCHES
from .monitor import SYNC_CHARTS, SYNC_ERRORS, SYNC_HEALTH
from .page_links import PAGE_LINKS
from .settings import SETTINGS
from .status import STATUS
from .sync_state import SYNC_STATE
from .totals import TOTALS
from .trades import TRADES
from .trades_chart import TRADES_CHART


__all__ = [
    "COIN",
    "COINS",
    "LAUNCHES",
    "PAGE_LINKS",
    "SETTINGS",
    "STATUS",
    "SYNC_CHARTS",
    "SYNC_ERRORS",
    "SYNC_HEALTH",
    "SYNC_STATE",
    "TOTALS",
    "TRADES",
    "TRADES_CHART",
]
