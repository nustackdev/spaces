"""The page of a film: its poster and credits, our rating, our notes, films like it, and its facts to edit."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.recipe import use
from nucell.run import Here
from nucell.spec import Spec

from movie_library.catalog import catalog, follow, link_to, slug
from movie_library.credits import has_page, people_of
from movie_library.genres import GenreIcon
from movie_library.posters import poster_url


__all__ = ["FILM"]


# --- about ---


class Credits(ui.Column):
    facts = ui.TextRef.slot(tone="muted")
    directed = ui.LineRef.slot()
    cast = ui.RowRef.slot(gap=2, wrap=True)
    back = ui.LinkRef.slot(label="Back to the library")


class Front(ui.Grid):
    poster = ui.ImageRef.slot(width=240, radius="md")
    credits = Credits.slot(gap=3)


class AboutView(nu.Shape):
    front = Front.slot(cols="240px 1fr", stack_below=520, gap=6)


@nu.host
def _About(films: dict, pages: dict, key: str) -> dict:
    film, people = films[key], people_of(films)

    def person(name: str) -> dict[str, str]:
        # Under another key once there is a page, as it is then drawn as a link.
        href = link_to(pages, "person", slug(name)) if has_page(people[name]) else ""
        return {"key": ("link-" if href else "text-") + slug(name), "name": name, "href": href}

    director, cast = film["director"], [person(name) for name in film["cast"]]
    minutes = f"{film['runtime']} min" if film["runtime"] else ""
    facts = [str(film["year"] or ""), minutes, " / ".join(film["genres"])]
    return {
        "poster": poster_url(film),
        "title": film["title"],
        "facts": "  ·  ".join(filter(None, facts)),
        "director": person(director) if director else {"name": "unknown", "href": ""},
        "cast": cast,
        "keys": ["with", *(one["key"] for one in cast)] if cast else [],
    }


def about(library: str, film: str) -> nu.Nu:
    front = AboutView.front
    credits = front.credits
    by = credits.directed[0].to(ui.TextRef.slot(value="Directed by ", weight="medium"))
    director = credits.directed[1].to(ui.LinkRef)
    with_ = credits.cast["with"].to(ui.TextRef.slot(value="With", weight="medium"))

    def person(one: nu.Ref) -> nu.Nu:
        at = credits.cast[nu.Str(one["key"])]
        link = at.to(ui.LinkRef).set(href=one["href"], label=one["name"])
        return nu.IfDo(one["href"] != "", link, at.to(ui.TextRef).set(one["name"]))

    def draw(now: nu.Ref) -> nu.Nu:
        cast = nu.ForEachDo(now["cast"], person)
        return (
            front.poster.set(now["poster"], alt=now["title"])
            >> credits.facts.set(now["facts"])
            >> director.set(href=now["director"]["href"], label=now["director"]["name"])
            >> with_.init()
            >> cast
            >> credits.cast.keep(now["keys"])
            >> credits.cast.set_order(now["keys"])
        )

    first = ui.boot(front) >> by.init() >> credits.back.set_href(nu.Str("/id/") + library)
    return first >> follow(library, _About, film, draw=draw)


# --- rating ---


class Ours(ui.Grid):
    rating = ui.SliderRef.slot(label="Our rating", min=0, max=10, step=0.5)
    watched = ui.SwitchRef.slot(label="Watched")
    rank = ui.StatRef.slot(label="In our library")


class RatingView(nu.Shape):
    ours = Ours.slot(cols="1fr auto auto", stack_below=520, gap=6)


@nu.host
def _Ours(films: dict, pages: dict, key: str) -> dict:
    film, best = films[key], sorted(films, key=lambda other: -films[other]["rating"])
    rank = f"#{best.index(key) + 1} of {len(films)}" if film["rating"] else "unrated"
    return {"rating": film["rating"], "watched": film["watched"], "rank": rank}


def rating(library: str, film: str) -> nu.Nu:
    kept, ours = catalog(library).films[film], RatingView.ours

    def draw(now: nu.Ref) -> nu.Nu:
        shown = ours.rating.set(now["rating"]) >> ours.watched.set(now["watched"])
        return shown >> ours.rank.set_value(now["rank"])

    return ui.boot(ours) >> nu.ParallelAsync(
        follow(library, _Ours, film, draw=draw),
        nu.ReactEvery(
            ours.rating.on_change(),
            lambda said: kv.atomic(kept.rating.set(nu.float(said["value"]))),
        ),
        nu.ReactEvery(
            ours.watched.on_change(), lambda said: kv.atomic(kept.watched.set(said["value"]))
        ),
    )


# --- notes ---


class NotesView(nu.Shape):
    card = ui.CardRef.slot(title="Our notes", subtitle="markdown, kept as you type")


def notes(library: str, film: str) -> nu.Nu:
    kept = catalog(library).films[film].notes
    text = NotesView.card["text"].to(ui.MarkdownRef.slot(placeholder="What we thought."))
    show = text.set(kv.atomic(kept)) >> text.set_readonly(False)
    return nu.ParallelAsync(
        nu.ReactEvery(text.on_change(), lambda said: kv.atomic(kept.set(said["value"]))),
        nu.Reconcile(kv.atomic(kept.on_change()), show),
    )


# --- related films ---


class RelatedView(nu.Shape):
    card = ui.CardRef.slot(title="Related films", subtitle="sharing a person, or two genres")


@nu.host
def _Related(films: dict, pages: dict, key: str) -> list[dict]:
    def people(film: dict) -> set[str]:
        return {film["director"], *film["cast"]} - {""}

    me, found = films[key], []
    for other, film in films.items():
        shared = sorted(people(me) & people(film))
        genres = sorted(set(me["genres"]) & set(film["genres"]))
        if other == key or not (shared or len(genres) >= 2):
            continue
        row = {
            "key": other,
            "film": {"href": link_to(pages, "film", other), "title": film["title"]},
            "year": film["year"] or None,
            "shares": ", ".join(shared) if shared else "also " + " / ".join(genres),
        }
        found.append((-len(shared), film["year"], row))
    return [row for *_, row in sorted(found, key=lambda one: one[:2])][:8]


def related(library: str, film: str) -> nu.Nu:
    card = RelatedView.card
    table = card["films"].to(
        ui.DataTableRef.slot(
            columns=[
                {"key": "film", "label": "Film", "cell": ui.PageLinkRef.slot(variant="inline")},
                {"key": "year", "label": "Year", "kind": "number", "width": 80, "align": "end"},
                {"key": "shares", "label": "Shares", "wrap": "truncate"},
            ],
            row_key="key",
            label="Related films",
            density="compact",
        )
    )
    none = card["none"].to(
        ui.TextRef.slot(value="Nothing is like this film yet.", tone="muted", size="sm")
    )

    def draw(now: nu.Ref) -> nu.Nu:
        some, empty = none.hide() >> table.display(), table.hide() >> none.display()
        return table.set_rows(now) >> nu.IfDo(nu.List(now).len() > 0, some, empty)

    return follow(library, _Related, film, draw=draw)


# --- facts ---


class When(ui.Row):
    year = ui.NumberInputRef.slot(label="Year", min=1880, max=2100)
    runtime = ui.NumberInputRef.slot(label="Minutes", min=0, max=600)


class Edit(ui.Collapsible):
    when = When.slot(gap=3)
    director = ui.InputRef.slot(label="Director")
    cast = ui.TagInputRef.slot(label="Cast", placeholder="A name, then Enter")
    genres = ui.TagInputRef.slot(label="Genres", placeholder="Sci-Fi, Crime, Drama...")
    save = ui.ButtonRef.slot(label="Save facts", icon="save")


class FactsView(nu.Shape):
    edit = Edit.slot(title="Edit the facts", open=False)


@nu.host
def _Typed(year: int | None, runtime: int | None, director: str, cast: list, genres: list) -> dict:
    """What is in the fields, as a film has it. An empty number is ``0``."""
    facts = {"year": int(year or 0), "runtime": int(runtime or 0), "director": director.strip()}
    return facts | {"cast": list(cast), "genres": list(genres)}


def facts(library: str, film: str) -> nu.Nu:
    kept, edit = catalog(library).films[film], FactsView.edit
    fields = {
        "year": edit.when.year,
        "runtime": edit.when.runtime,
        "director": edit.director,
        "cast": edit.cast,
        "genres": edit.genres,
    }

    def draw(now: nu.Ref) -> nu.Nu:
        def number(name: str) -> nu.Nu:
            return nu.If(now[name] == 0, None, now[name])

        numbers = edit.when.year.set(number("year")) >> edit.when.runtime.set(number("runtime"))
        words = (fields[name].set(now[name]) for name in ("director", "cast", "genres"))
        return nu.Sequential(numbers, *words)

    def save(typed: nu.Ref) -> nu.Nu:
        written = nu.Sequential(*(getattr(kept, name).set(typed[name]) for name in fields))
        icon = Cell.from_id(Here.cell).parent().set_attribute("icon", GenreIcon(typed["genres"]))
        # They may credit somebody who has no page yet.
        people = nu.let(lambda _: nu.Noop(), _=use("movie_library.people", library=library))
        return kv.atomic(written) >> icon >> people

    # Not on each change of the film: a new rating would undo what is typed here and not saved.
    change = nu.OnAny(*(getattr(kept, name).on_change() for name in fields))
    now = nu.Dict.of(
        year=kept.year,
        runtime=kept.runtime,
        director=kept.director,
        cast=nu.list(kept.cast),
        genres=nu.list(kept.genres),
    )
    typed = _Typed(edit.when.year, edit.when.runtime, edit.director, edit.cast, edit.genres)
    return ui.boot(edit) >> nu.ParallelAsync(
        nu.Reconcile(kv.atomic(change), nu.let(draw, now=kv.atomic(now))),
        nu.ReactEvery(edit.save.on_click(), nu.let(save, typed=typed)),
    )


FILM = (
    Spec("film.about", "0.1.0", about),
    Spec("film.rating", "0.1.0", rating),
    Spec("film.notes", "0.1.0", notes),
    Spec("film.related", "0.1.0", related),
    Spec("film.facts", "0.1.0", facts),
)
