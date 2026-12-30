"""Where a coin is shown: the address of the ``coin`` Page, with the mint as its param."""

from __future__ import annotations


__all__ = ["coin_href"]


def coin_href(page: str, mint: str) -> str:
    """The address of the coin with this mint. ``page`` is the id of the Page that shows it."""
    return f"/id/{page}?mint={mint}"
