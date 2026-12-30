"""Numbers in tiles, as three Blocks here show them."""

from __future__ import annotations

import nu
import nustd.ui as ui


__all__ = ["Tile", "set_tiles"]


class Tile(ui.Card):
    """One number, its name, and a word on it."""

    stat = ui.StatRef.slot()


def set_tiles(tiles: nu.Ref, values: nu.Ref) -> nu.Nu:
    """Write ``values`` into a Grid of :class:`Tile`: ``[key, label, value, note, trend]`` each."""

    def one(row: nu.Ref) -> nu.Nu:
        stat = tiles[row[0]].stat
        return stat.set(row[2], label=row[1], delta=row[3], trend=row[4])

    return nu.ForEachDo(values, one)
