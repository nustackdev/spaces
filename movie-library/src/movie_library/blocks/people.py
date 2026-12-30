"""The page of all people who have one of their own."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec

from movie_library.catalog import follow, link_to, slug
from movie_library.credits import count_films, has_page, people_of


__all__ = ["PEOPLE"]


class Name(ui.Column):
    link = ui.LinkRef.slot()
    note = ui.TextRef.slot(tone="muted", size="sm")


class Person(ui.Row):
    face = ui.AvatarRef.slot(size="lg")
    name = Name.slot(gap=0)


class Page(ui.Column):
    intro = ui.TextRef.slot(
        value="Every director, and everyone who appears in two films or more. More come as films are added.",
        tone="muted",
    )
    people = ui.GridRef.slot(Person, max_columns=4, min_cell_width=260, gap=3)


class View(nu.Shape):
    page = Page.slot(gap=4)


@nu.host
def _People(films: dict, pages: dict) -> list[dict[str, str]]:
    people = [(name, person) for name, person in people_of(films).items() if has_page(person)]
    people.sort(key=lambda one: (not one[1]["directed"], -len(one[1]["films"]), one[0]))
    return [
        {
            "key": slug(name),
            "name": name,
            "href": link_to(pages, "person", slug(name)),
            "note": f"{'Director' if person['directed'] else 'Actor'}, {count_films(len(person['films']))}",
        }
        for name, person in people
    ]


def people(library: str) -> nu.Nu:
    grid = View.page.people

    def one(person: nu.Ref) -> nu.Nu:
        at = grid[nu.Str(person["key"])]
        link = at.name.link.set(href=person["href"], label=person["name"])
        return at.face.set_name(person["name"]) >> link >> at.name.note.set(person["note"])

    def draw(now: nu.Ref) -> nu.Nu:
        keys = nu.List(now).iter().map(lambda person: person["key"]).to_list()
        return nu.ForEachDo(now, one) >> grid.keep(keys) >> grid.set_order(keys)

    return ui.boot(View.page) >> follow(library, _People, draw=draw)


PEOPLE = (Spec("people.list", "0.1.0", people),)
