"""What a library keeps, and how its Blocks read it.

All of it is in the State of one Cell, the page of the library: every film by its key, and the
ids of the pages of films and people. A Block has the id of that Cell in its args, so it finds
the same films wherever its page is moved, and a rating that is changed anywhere shows
everywhere.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell_std.state import state


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["Catalog", "Film", "Pages", "catalog", "follow", "in_order", "link_to", "slug", "stars"]


class Film(nu.Shape):
    """One film: its facts, and what we think of it."""

    title = kv.StrRef.slot()
    #: ``0`` while nobody knows, as ``runtime``.
    year = kv.IntRef.slot()
    director = kv.StrRef.slot()
    cast = kv.ListRef.slot(str)
    genres = kv.ListRef.slot(str)
    #: In minutes.
    runtime = kv.IntRef.slot()
    #: Out of 10, ``0`` while there is none.
    rating = kv.FloatRef.slot()
    watched = kv.BoolRef.slot()
    #: Markdown.
    notes = kv.StrRef.slot()


class Pages(nu.Shape):
    """The ids of the pages of a library."""

    #: By the key of the film.
    film = kv.DictRef.slot(str)
    #: By the slug of the name.
    person = kv.DictRef.slot(str)
    #: ``people``, ``timeline`` and ``atlas``.
    browse = kv.DictRef.slot(str)


class Catalog(nu.Shape):
    """All that a library keeps."""

    films = kv.DictRef.slot(Film)
    pages = kv.ShapeRef.slot(Pages)


def catalog(library: nu.StrArg) -> Catalog:
    """What the library with this id keeps."""
    return state(Catalog, library)


def follow(
    library: nu.StrArg, read: Callable[..., nu.Nu], *args: object, draw: Callable[[nu.Ref], nu.Nu]
) -> nu.Nu:
    """Draw what ``read(films, pages, *args)`` gives, now and on each change in the library."""
    held = catalog(library)
    now = kv.atomic(read(held.films.extract(), held.pages.extract(), *args))
    return nu.Reconcile(kv.atomic(held.on_change()), nu.let(lambda now: draw(now), now=now))


def slug(text: str) -> str:
    """``"Blade Runner 2049"`` as ``"blade-runner-2049"``, for a key."""
    return "-".join(re.findall(r"\w+", text.lower())) or text


def in_order(films: dict[str, dict]) -> list[tuple[str, dict]]:
    """The films by their key, oldest first, and those with no year last."""
    return sorted(films.items(), key=lambda item: item[1]["year"] or 9999)


def link_to(pages: dict[str, dict[str, str]], kind: str, key: str) -> str:
    """The address of a page, ``""`` while there is none."""
    id = pages[kind].get(key)
    return f"/id/{id}" if id else ""


def stars(rating: float) -> str:
    return f"★ {rating:g}" if rating else "unrated"
