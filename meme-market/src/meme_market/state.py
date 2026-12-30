"""What is kept, all of it in the State of the sync Cell.

The sync writes :class:`Market`, the ``settings`` Block writes :class:`Settings`, and every other
Block only reads. A Block is told which sync it follows as an arg, ``sync``, the id of its Cell::

    state(Market, sync).coins[mint]

A coin is three entries under its mint, so its page reads those three and nothing else, however
many coins there are.
"""

from __future__ import annotations

import nu
import nustd.kv as kv


__all__ = ["RATE", "Market", "Settings", "settings_of"]


#: Blocks a second at most, until somebody sets it: as fast as the chain makes them, and a little more.
RATE = 5.0


class Market(nu.Shape):
    """What the sync has seen."""

    #: By mint: the coin as :func:`~.market.new_coin` has it, its newest trades, and its candles of a minute.
    coins = kv.DictRef.slot(kv.PrimitiveDictRef)
    trades = kv.DictRef.slot(kv.PrimitiveListRef)
    candles = kv.DictRef.slot(kv.PrimitiveListRef)
    #: The top coins, a list for each order of :data:`~.market.ORDERS`.
    ranking = kv.PrimitiveDictRef.slot()
    #: The newest trades and launches of all coins, and the newest errors.
    latest = kv.PrimitiveListRef.slot()
    launches = kv.PrimitiveListRef.slot()
    errors = kv.PrimitiveListRef.slot()
    #: What coins are paired with, by mint: ``[symbol, decimals]``.
    quotes = kv.PrimitiveDictRef.slot()
    #: How the sync is doing, its totals and rates.
    stats = kv.PrimitiveDictRef.slot()
    #: Where on the chain it is, to go on from there.
    position = kv.PrimitiveDictRef.slot()
    #: The rates every few seconds, by unix second.
    metrics = kv.Kh57Ref.slot(object)


class Settings(nu.Shape):
    """What a person sets. The sync reads it on every turn."""

    #: The RPC endpoint, ``""`` for the public one.
    rpc = kv.StrRef.slot()
    #: Blocks a second, at most.
    rate = kv.FloatRef.slot()
    #: The slot to start from, 0 for the tip of the chain.
    start = kv.IntRef.slot()
    #: One up each time the sync is to start over from there.
    restarts = kv.IntRef.slot()
    #: Whether the coins' own pictures are read and shown. Anyone can launch a coin, and some are explicit.
    pictures = kv.BoolRef.slot()


def settings_of(ref: Settings) -> nu.Dict:
    """All of the settings as a dict, with what they are when nobody set them."""
    return nu.Dict.of(
        rpc=ref.rpc.fallback(""),
        rate=ref.rate.fallback(RATE),
        start=ref.start.fallback(0),
        restarts=ref.restarts.fallback(0),
        pictures=ref.pictures.fallback(False),
    )
