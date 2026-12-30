"""The Recipes: what adds the Cells, ready to use. The programs in them are in :mod:`.blocks` and :mod:`.sync`.

``market`` is the whole space, made of the others::

    meme-market         Page     the market at a glance
    ├── coins           Page     all coins and trades
    │   └── coin        Page     one coin, the one in its address
    ├── monitor         Page     the sync at work
    ├── settings        Page     what it reads, and how fast
    └── sync            a job    follows the chain, whether a page is open or not

Each Block is told which sync it reads, by id. So it can go to any other Page, and a space can have
two markets.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nuspace
from nucell.cell import Cell, add, make
from nucell.recipe import Recipe
from nucell_std.sys import ctl
from nuspace.page import made, put, spec_args
from nuspace.std.pages import BOARD

from . import blocks
from .sync import SYNC


if TYPE_CHECKING:
    from collections.abc import Callable

    from nucell.spec import Spec


__all__ = ["RECIPES"]


INTRO = """\
### The meme coin market, live

Every coin that is launched, every trade on its curve and every graduation, read from the blocks of Solana as they come.
A job of its own follows the chain and keeps what it sees in this space, and each page here shows a part of that.
It only watches: no wallets, no buying, no advice.
"""

ABOUT = """\
### How the sync works

- It is a Cell of its own, `sync`, and runs with no page open. It comes back after an error, and when the space is started again it goes on from the block it read last.
- It asks for the tip of the chain and for one block after the other, over JSON-RPC. In each block it finds what the launchpad says it did: a coin **created**, a **trade** with the reserves of the curve after it, a curve **completed**, its liquidity **migrated** to the AMM. Prices, market caps and progress come from those reserves.
- It reads every block and skips none, so all numbers are whole. The chain makes about 4 blocks a second. A slower sync falls behind, and the bar says how far. **Start over** with slot 0 brings it back to the tip.
- The public endpoint allows 6 blocks in 10 seconds, so there it reads one every two seconds. To keep up, set an endpoint of your own.
- A coin stays for six hours after its last trade, and four thousand coins at most, each with its newest trades and a candle for each minute.
- After an error it waits, a second at first and then twice as long each time, up to 30.
- The picture of a coin is painted from its address. With **Show pictures** on, the ones coins come with are read too, from IPFS and nowhere else.
"""


def _block(spec: Spec, **args: object) -> Callable[[nu.Ref], nu.Nu]:
    """One of the Blocks here, with these args."""
    name = spec.name.split(".")[-1]
    content = {"spec": f"meme_market.{spec.name}", "version": spec.version}
    return lambda page: add(page, name, cls=["block"], args=spec_args(**args), **content)


def _text(text: str) -> Callable[[nu.Ref], nu.Nu]:
    """A text that people can edit."""
    return lambda page: nu.let(
        lambda ids: Cell.from_id(ids[0]).set_name("about"),
        ids=nuspace.add("nuspace.markdown", page, text=text),
    )


def _page(name: str, icon: str, *blocks: Callable[[nu.Ref], nu.Nu]) -> nu.List[str]:
    """Make a wide Page, and yield its id in a list. Each of ``blocks`` adds one to the Page with this id."""

    def filled(page: nu.Ref) -> nu.Nu:
        new = make(
            name,
            cls=["page", "mp-proc"],
            attributes={"icon": icon},
            spec="nuspace.board",
            version=BOARD.version,
            into=page,
        )
        whole = nu.Sequential(new, *(block(page) for block in blocks))
        return nu.let(lambda _: nu.List.of(page), _=whole)

    return nu.List(nu.let(filled, page=""))


def new_sync() -> nu.Nu:
    """The job, running from now on."""
    return made(
        "sync",
        cls=["mp-proc"],
        spec="meme_market.sync",
        version=SYNC.version,
        keep=lambda id: ctl.start(id),
    )


def new_coin_page(sync: nu.StrArg) -> nu.List[str]:
    """The Page that shows the coin in its address."""
    return _page("coin", "lucide:circle-dollar-sign", _block(blocks.COIN, sync=sync))


def new_coins_page(sync: nu.StrArg, coin_page: nu.StrArg) -> nu.List[str]:
    """The Page with all coins and trades, each a link to ``coin_page``."""
    return _page(
        "coins",
        "lucide:coins",
        _block(blocks.STATUS, sync=sync),
        _block(blocks.TOTALS, sync=sync),
        _block(blocks.COINS, sync=sync, coin_page=coin_page),
        _block(blocks.TRADES, sync=sync, coin_page=coin_page),
        _block(blocks.LAUNCHES, sync=sync, coin_page=coin_page),
    )


def new_monitor_page(sync: nu.StrArg) -> nu.List[str]:
    """The Page that shows the sync at work."""
    return _page(
        "monitor",
        "lucide:activity",
        _block(blocks.STATUS, sync=sync),
        _block(blocks.SYNC_HEALTH, sync=sync),
        _block(blocks.SYNC_CHARTS, sync=sync),
        _block(blocks.SYNC_ERRORS, sync=sync),
    )


def new_settings_page(sync: nu.StrArg) -> nu.List[str]:
    """The Page to set what the sync reads, with how it works."""
    return _page(
        "settings",
        "lucide:settings",
        _block(blocks.STATUS, sync=sync),
        _block(blocks.SETTINGS, sync=sync),
        _block(blocks.SYNC_STATE, sync=sync),
        _text(ABOUT),
    )


def new_market() -> nu.Nu:
    """All of it. The sync comes first, as the others are told of it."""

    def pages(sync: nu.Ref, coin: nu.Ref) -> nu.Nu:
        return nu.let(
            lambda coins, monitor, settings: whole(sync, coin, coins, monitor, settings),
            coins=new_coins_page(sync[0], coin[0]),
            monitor=new_monitor_page(sync[0]),
            settings=new_settings_page(sync[0]),
        )

    def whole(
        sync: nu.Ref, coin: nu.Ref, coins: nu.Ref, monitor: nu.Ref, settings: nu.Ref
    ) -> nu.Nu:
        def link(page: nu.Ref, title: str, icon: str, about: str) -> nu.Nu:
            return nu.Dict.of(id=page[0], title=title, icon=icon, about=about)

        links = nu.List.of(
            link(
                coins, "Coins", "coins", "Every coin, the trades as they come, the newest launches"
            ),
            link(
                monitor,
                "Monitor",
                "activity",
                "The sync itself: blocks a second, lag, latency, errors",
            ),
            link(
                settings, "Settings", "settings", "The RPC endpoint, the pace, and where to start"
            ),
        )
        page = _page(
            "meme-market",
            "lucide:flame",
            _text(INTRO),
            _block(blocks.PAGE_LINKS, pages=links),
            _block(blocks.STATUS, sync=sync[0]),
            _block(blocks.TOTALS, sync=sync[0]),
            _block(blocks.TRADES_CHART, sync=sync[0]),
            _block(blocks.LAUNCHES, sync=sync[0], coin_page=coin[0]),
        )

        def placed(page: nu.Ref) -> nu.Nu:
            inside = nu.List(coins) + nu.List(monitor) + nu.List(settings) + nu.List(sync)
            return nu.let(lambda _: page, _=put(coin, coins[0]) >> put(inside, page[0]))

        return nu.let(placed, page=page)

    return nu.let(
        lambda sync: nu.let(lambda coin: pages(sync, coin), coin=new_coin_page(sync[0])),
        sync=new_sync(),
    )


RECIPES = (
    Recipe(
        "market",
        "The meme coin market on Solana, live: launches, trades and a page for every coin.",
        new_market,
        {"title": "Meme market", "icon": "lucide:flame", "menu": "page"},
    ),
    # In no menu: these are for a program, as they are told which sync they show.
    Recipe("sync", "The job that follows the chain.", new_sync),
    Recipe("coins", "The page with all coins and trades.", new_coins_page),
    Recipe("coin", "The page that shows the coin in its address.", new_coin_page),
    Recipe("monitor", "The page that shows the sync at work.", new_monitor_page),
    Recipe("settings", "The page to set what the sync reads.", new_settings_page),
)
