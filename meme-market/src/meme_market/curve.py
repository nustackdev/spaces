"""The bonding curve, as far as watching it needs: price, market cap, progress to graduation.

A launchpad coin trades against a constant-product curve over virtual
reserves, ``vquote * vtok = k``, until its real tokens run out and it
graduates to a pool on the AMM. Every ``TradeEvent`` carries the reserves
after its trade, so a watcher reads the curve off the event.

Quote amounts are in the quote's smallest unit (lamports for SOL), tokens in
raw units: every launchpad coin has 6 decimals.
"""

from __future__ import annotations


__all__ = [
    "GENESIS_RTOK",
    "SUPPLY",
    "TOKEN_DECIMALS",
    "market_cap",
    "price",
    "progress",
]


#: Raw units in one token: every launchpad coin has 6 decimals.
TOKEN_DECIMALS = 6

#: The real coins a curve starts with, raw: 793.1M of them.
GENESIS_RTOK = 793_100_000_000_000

#: A coin's total supply, raw: 1B tokens. Mayhem coins can mint more; the create event says.
SUPPLY = 1_000_000_000_000_000


def price(vquote: int, vtok: int, quote_decimals: int = 9) -> float:
    """The curve's marginal price, in quote per whole token: ``vquote / vtok``, scaled to display units."""
    if vtok <= 0:
        return 0.0
    return vquote / vtok * 10 ** (TOKEN_DECIMALS - quote_decimals)


def market_cap(vquote: int, vtok: int, supply: int = SUPPLY, quote_decimals: int = 9) -> float:
    """The marginal price times the supply, in whole quote units (SOL for a SOL coin)."""
    if vtok <= 0:
        return 0.0
    return vquote * supply / vtok / 10**quote_decimals


def progress(rtok: int, genesis: int = GENESIS_RTOK) -> float:
    """How far to graduation, 0 to 1: the share of the curve's real tokens bought out."""
    if genesis <= 0:
        return 0.0
    return min(1.0, max(0.0, 1.0 - rtok / genesis))
