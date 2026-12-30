"""What makes the pages: a library with all in it, one film, and the people of the films.

The library is made of the other two. The field that adds a film uses the Recipe of a film too,
and a film whose credits are changed that of the people.
"""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nu.lang import UNSET, Unset
from nucell.cell import Cell, add
from nucell.errors import Exists
from nucell.recipe import Recipe
from nuspace.page import made, put, spec_args
from nuspace.std.pages import BOARD, DOC

from .blocks import ATLAS, FILM, LIBRARY, PEOPLE, PERSON, TIMELINE
from .catalog import catalog, slug
from .credits import has_page, people_of
from .genres import GenreIcon
from .opening_films import FILMS


if TYPE_CHECKING:
    from collections.abc import Sequence

    from nucell.spec import Spec


__all__ = ["RECIPES"]


# --- a page ---


@nu.host
def _PageName(title: str) -> str:
    """``title`` as the name of a Cell, which has ASCII letters, digits and ``-``."""
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return "-".join(re.findall(r"\w+", plain)) or "page"


def _page(
    title: nu.StrArg,
    icon: nu.StrArg,
    blocks: Sequence[Spec],
    kind: Spec = DOC,
    library: nu.StrArg | Unset = UNSET,
    **args: nu.StrArg,
) -> nu.List[str]:
    """Make a page with these Blocks, which all take ``args``, and yield its id in a list.

    Without a ``library`` it is one itself.
    """

    def fill(id: nu.Ref) -> nu.Nu:
        given = spec_args(library=id if library is UNSET else library, **args)

        def block(spec: Spec) -> nu.Nu:
            # ``film.notes`` is called ``notes`` on its page.
            name, full = spec.name.split(".")[-1], f"movie_library.{spec.name}"
            return add(id, name, cls=["block"], spec=full, version=spec.version, args=given)

        look = Cell.from_id(id).set_attribute("icon", icon)
        return kv.atomic(nu.Sequential(look, *map(block, blocks)))

    return made(
        _PageName(title),
        cls=["page", "mp-proc"],
        spec=f"nuspace.{kind.name}",
        version=kind.version,
        keep=fill,
    )


def _after(step: nu.Nu, ids: nu.ListArg[str]) -> nu.List[str]:
    """``ids``, once ``step`` is done."""
    return nu.List(nu.let(lambda _: ids, _=step))


def _placed(ids: nu.List[str], parent: nu.StrArg, into: nu.Ref) -> nu.List[str]:
    """Put a new page into ``parent``, and keep its id in ``into`` once it is there."""

    def place(ids: nu.Ref) -> nu.Nu:
        return _after(put(ids, parent) >> kv.atomic(into.set(nu.List(ids)[0])), ids)

    return nu.List(nu.let(place, ids=ids))


def _done(ids: nu.List[str]) -> nu.Nu:
    """Make them, as a step among others that yields nothing."""
    return nu.let(lambda _: nu.Noop(), _=ids)


# --- the people ---


@nu.host
def _WithoutPage(films: dict, pages: dict) -> list[dict[str, str]]:
    """Who should have a page and has none, directors first."""
    people = {name: one for name, one in people_of(films).items() if has_page(one)}
    names = sorted(people, key=lambda name: (not people[name]["directed"], name))
    keys = ((slug(name), name) for name in names)
    return [{"key": key, "name": name} for key, name in keys if key not in pages["person"]]


def _people(library: nu.StrArg) -> nu.List[str]:
    held = catalog(library)
    parent = kv.atomic(held.pages.browse["people"])

    def person(one: nu.Ref) -> nu.Nu:
        name = one["name"]
        page = _page(name, "lucide:user", PERSON, library=library, person=name)
        return _placed(page, parent, held.pages.person[nu.Str(one["key"])])

    missing = nu.List(kv.atomic(_WithoutPage(held.films.extract(), held.pages.extract())))
    return missing.iter().map(lambda one: person(one)[0]).to_list()


PEOPLE_RECIPE = Recipe(
    "people",
    "A page for each director and each actor of two films or more in a library who has none yet.",
    _people,
)


# --- a film ---


@nu.host
def _FilmKey(films: dict, title: str, year: int) -> str:
    """The key of a film. Two with one title and another year are two films."""
    key = slug(title)
    held = films[key]["year"] if key in films else 0
    return slug(f"{title} {year}") if year and held and held != year else key


def _film(
    library: nu.StrArg,
    title: nu.StrArg,
    year: nu.IntArg = 0,
    director: nu.StrArg = "",
    cast: nu.ListArg[str] = (),
    genres: nu.ListArg[str] = (),
    runtime: nu.IntArg = 0,
    rating: nu.FloatArg = 0.0,
    watched: nu.BoolArg = False,
    notes: nu.StrArg = "",
) -> nu.List[str]:
    """``library`` is the id of its page. All else is as a :class:`~.catalog.Film` has it.

    Raises:
        Exists: The library has it.
    """
    held = catalog(library)
    given = nu.Dict.of(
        title=title,
        year=year,
        director=director,
        cast=nu.list(cast),
        genres=nu.list(genres),
        runtime=runtime,
        rating=rating,
        watched=watched,
        notes=notes,
    )

    def new(key: nu.Ref) -> nu.Nu:
        key = nu.Str(key)
        known = held.films.contains(key)
        there = nu.Reject(known, "the library has ", title, " already", exc_cls=Exists)
        kept = kv.atomic(there >> held.films[key].set(given))
        page = _page(title, GenreIcon(nu.list(genres)), FILM, library=library, film=key)
        placed = _placed(page, library, held.pages.film[key])
        shown = nu.let(lambda ids: _after(_people(library), ids), ids=placed)
        return _after(kept, shown)

    return nu.List(nu.let(new, key=kv.atomic(_FilmKey(held.films.extract(), title, year))))


FILM_RECIPE = Recipe(
    "film",
    "A film in a library, with its page, and pages for the people it brings.",
    _film,
)


# --- the library ---


def _library(films: nu.ListArg[dict[str, object]] = FILMS) -> nu.List[str]:
    """``films`` are a dict each, with all that the Recipe of a film takes but the library."""

    def fill(ids: nu.Ref) -> nu.Nu:
        id = nu.Str(nu.List(ids)[0])
        held = catalog(id)
        nothing = nu.Dict.of(film={}, person={}, browse={})

        def browse(title: str, icon: str, blocks: Sequence[Spec]) -> nu.Nu:
            page = _page(title, icon, blocks, BOARD, library=id)
            return _done(_placed(page, id, held.pages.browse[title.lower()]))

        def film(one: nu.Ref) -> nu.Nu:
            fields = {name: one[name] for name in FILMS[0]}
            return _done(_film(id, **fields))

        filled = (
            kv.atomic(held.films.set({}) >> held.pages.set(nothing))
            >> browse("People", "lucide:users", PEOPLE)
            >> browse("Timeline", "lucide:calendar", TIMELINE)
            >> browse("Atlas", "lucide:compass", ATLAS)
            >> nu.ForEachDo(films, film)
        )
        return _after(filled, ids)

    return nu.List(nu.let(fill, ids=_page("Movie library", "lucide:film", LIBRARY, BOARD)))


LIBRARY_RECIPE = Recipe(
    "library",
    "Your films and the people who made them, a live page each.",
    _library,
    {"title": "Movie library", "icon": "lucide:film", "menu": "page"},
)


RECIPES = (LIBRARY_RECIPE, FILM_RECIPE, PEOPLE_RECIPE)
