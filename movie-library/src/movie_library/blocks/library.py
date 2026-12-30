"""The page of the library: what it is, its numbers, a field to add a film, all films twice."""

from __future__ import annotations

import re

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.errors import Exists
from nucell.recipe import use
from nucell.spec import Spec

from movie_library.catalog import catalog, follow, in_order, link_to, stars
from movie_library.credits import people_of
from movie_library.posters import poster_url

from ._posters import Poster, draw_posters


__all__ = ["LIBRARY"]


# --- intro ---


ABOUT = """\
Films, the people who made them, and what we made of them.
Films and people have pages of their own, and all of them show the same: change a rating on one, and the others follow.
Browse by the people, by year on the timeline, or the whole map in the atlas.
"""


class Ways(ui.Grid):
    """The pages to browse by."""

    people = ui.PageLinkRef.slot(
        variant="tile",
        title="People",
        icon="users",
        description="Every director, and everyone in two films or more",
    )
    timeline = ui.PageLinkRef.slot(
        variant="tile",
        title="Timeline",
        icon="calendar",
        description="Every film by year, and decade by decade",
    )
    atlas = ui.PageLinkRef.slot(
        variant="tile",
        title="Atlas",
        icon="compass",
        description="Directors into genres, and all that is kept",
    )


class Intro(ui.Column):
    about = ui.MarkdownRef.slot()
    ways = Ways.slot(max_columns=3, min_cell_width=200, gap=3)


class IntroView(nu.Shape):
    page = Intro.slot(gap=4)


@nu.host
def _Links(films: dict, pages: dict) -> dict[str, str]:
    return {name: link_to(pages, "browse", name) for name in pages["browse"]}


def intro(library: str) -> nu.Nu:
    page = IntroView.page

    def draw(now: nu.Ref) -> nu.Nu:
        ways = (page.ways.people, page.ways.timeline, page.ways.atlas)
        names = ("people", "timeline", "atlas")
        return nu.Sequential(
            *(way.set_href(now[name]) for way, name in zip(ways, names, strict=True))
        )

    return ui.boot(page) >> page.about.set(ABOUT) >> follow(library, _Links, draw=draw)


# --- stats ---


STATS = {
    "films": "Films",
    "watched": "Watched",
    "rating": "Our average",
    "hours": "Hours of film",
    "people": "People",
    "best": "Our favourite",
}


class StatsView(nu.Shape):
    tiles = ui.GridRef.slot(max_columns=6, min_cell_width=140, gap=3)


@nu.host
def _Stats(films: dict, pages: dict) -> dict[str, str]:
    rated = [film["rating"] for film in films.values() if film["rating"]]
    best = max(films.values(), key=lambda film: film["rating"]) if rated else {"title": "-"}
    return {
        "films": str(len(films)),
        "watched": f"{sum(film['watched'] for film in films.values())} of {len(films)}",
        "rating": f"{sum(rated) / len(rated):.1f}" if rated else "-",
        "hours": str(round(sum(film["runtime"] for film in films.values()) / 60)),
        "people": str(len(people_of(films))),
        "best": best["title"],
    }


def stats(library: str) -> nu.Nu:
    def draw(now: nu.Ref) -> nu.Nu:
        def tile(name: str, label: str) -> nu.Nu:
            card = StatsView.tiles[name].to(ui.CardRef.slot(size="sm"))
            return card[0].to(ui.StatRef.slot(label=label)).set_value(now[name])

        return nu.Sequential(*(tile(*one) for one in STATS.items()))

    return follow(library, _Stats, draw=draw)


# --- add a film ---


class AddView(nu.Shape):
    form = ui.FormRef.slot(clear_on_submit=True)


@nu.host
def _Typed(text: str) -> dict[str, object]:
    """``"Oppenheimer (2023)"`` as a title and a year, ``0`` when there is none."""
    match = re.fullmatch(r"(.+?)\s*\((\d{4})\)", text.strip())
    title, year = match.groups() if match else (text.strip(), 0)
    return {"title": title, "year": int(year)}


def add_film(library: str) -> nu.Nu:
    form = AddView.form
    line = form["line"].to(ui.InputGroupRef.slot())
    title = line["title"].to(
        ui.InputRef.slot(placeholder="A film to add, eg Oppenheimer (2023)", required=True)
    )
    button = line["add"].to(ui.ButtonRef.slot(label="Add film", icon="plus", submit=True))

    def add(typed: nu.Ref) -> nu.Nu:
        film = use("movie_library.film", library=library, title=typed["title"], year=typed["year"])
        there = form.set_errors({"line": {"title": "It is in the library already"}})
        added = nu.let(lambda _: nu.Noop(), _=film)
        return nu.IfDo(
            typed["title"] != "", nu.TryCatch(added, errors=Exists, catch=lambda _: there)
        )

    def submitted(said: nu.Ref) -> nu.Nu:
        return nu.let(add, typed=_Typed(said["values"]["line"]["title"]))

    return title.init() >> button.init() >> nu.ReactEvery(form.on_submit(), submitted)


# --- all films, as a table ---


class FilmsView(nu.Shape):
    table = ui.DataTableRef.slot(
        columns=[
            {
                "key": "title",
                "label": "Title",
                "editable": False,
                "cell": ui.PageLinkRef.slot(variant="inline"),
            },
            {
                "key": "year",
                "label": "Year",
                "kind": "number",
                "editable": False,
                "width": 80,
                "align": "end",
            },
            {"key": "director", "label": "Director", "editable": False, "hide_below": 640},
            {
                "key": "genres",
                "label": "Genres",
                "editable": False,
                "wrap": "truncate",
                "hide_below": 800,
            },
            {
                "key": "rating",
                "label": "Our rating",
                "kind": "number",
                "width": 120,
                "align": "end",
            },
            {"key": "watched", "label": "Watched", "kind": "bool", "width": 100},
        ],
        row_key="key",
        editable=True,
        label="Films",
        density="compact",
    )


@nu.host
def _Rows(films: dict, pages: dict) -> list[dict]:
    return [
        {
            "key": key,
            "title": {"href": link_to(pages, "film", key), "title": film["title"]},
            "year": film["year"] or None,
            "director": film["director"],
            "genres": ", ".join(film["genres"]),
            "rating": film["rating"] or None,
            "watched": film["watched"],
        }
        for key, film in in_order(films)
    ]


@nu.host
def _Rating(typed: float) -> float:
    return min(max(float(typed), 0.0), 10.0)


def films(library: str) -> nu.Nu:
    table = FilmsView.table

    def edit(said: nu.Ref) -> nu.Nu:
        film, value = catalog(library).films[nu.Str(said["key"])], said["value"]
        edits = {
            "rating": film.rating.set(_Rating(value)),
            "watched": film.watched.set(nu.bool(value)),
        }
        return kv.atomic(nu.SwitchDo(said["column"], edits))

    return nu.ParallelAsync(
        follow(library, _Rows, draw=table.set_rows),
        nu.ReactEvery(table.on_edit(), edit),
    )


# --- all films, as posters ---


class PostersView(nu.Shape):
    card = ui.CardRef.slot(title="Posters", subtitle="our favourites first")


@nu.host
def _Posters(films: dict, pages: dict) -> list[dict]:
    best = sorted(films.items(), key=lambda item: (-item[1]["rating"], item[1]["title"]))
    return [
        {
            "key": key,
            "src": poster_url(film),
            "title": film["title"],
            "href": link_to(pages, "film", key),
            "note": f"{film['year'] or ''}  {stars(film['rating'])}",
        }
        for key, film in best
    ]


def posters(library: str) -> nu.Nu:
    grid = PostersView.card["posters"].to(
        ui.GridRef.slot(Poster, max_columns=6, min_cell_width=150, gap=4)
    )
    return follow(library, _Posters, draw=lambda now: draw_posters(grid, now))


LIBRARY = (
    Spec("library.intro", "0.1.0", intro),
    Spec("library.stats", "0.1.0", stats),
    Spec("library.add-film", "0.1.0", add_film),
    Spec("library.films", "0.1.0", films),
    Spec("library.posters", "0.1.0", posters),
)
