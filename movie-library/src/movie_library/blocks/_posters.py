"""A grid of posters, each with a link to its film. The library and the pages of people draw one."""

from __future__ import annotations

import nu
import nustd.ui as ui


__all__ = ["Poster", "draw_posters"]


class Caption(ui.Line):
    link = ui.LinkRef.slot()
    note = ui.TextRef.slot()


class Poster(ui.Column):
    """The item of the grid."""

    image = ui.ImageRef.slot(radius="md", fit="cover")
    caption = Caption.slot()


def draw_posters(grid: ui.GridRef, films: nu.ListArg[dict[str, str]]) -> nu.Nu:
    """Show these films and no others, in this order: ``{key, src, title, href, note}`` each."""
    films = nu.List(films)
    keys = films.iter().map(lambda film: film["key"]).to_list()

    def draw(film: nu.Ref) -> nu.Nu:
        poster = grid[nu.Str(film["key"])]
        return (
            poster.image.set(film["src"], alt=film["title"])
            >> poster.caption.link.set(href=film["href"], label=film["title"])
            >> poster.caption.note.set(nu.Str("  ") + film["note"])
        )

    return nu.ForEachDo(films, draw) >> grid.keep(keys) >> grid.set_order(keys)
