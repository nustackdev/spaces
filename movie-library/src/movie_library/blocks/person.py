"""The page of a person: their films, who they worked with, and our ratings of them."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec

from movie_library.catalog import follow, link_to, slug
from movie_library.credits import NOBODY, count_films, has_page, people_of
from movie_library.posters import poster_url

from ._posters import Poster, draw_posters


__all__ = ["PERSON"]


# --- about ---


class Head(ui.Row):
    face = ui.AvatarRef.slot(size="xl")
    role = ui.TextRef.slot()


class About(ui.Column):
    head = Head.slot(gap=4)
    films = ui.GridRef.slot(Poster, max_columns=8, min_cell_width=130, gap=4)


class AboutView(nu.Shape):
    page = About.slot(gap=6)


@nu.host
def _About(films: dict, pages: dict, name: str) -> dict:
    me = people_of(films).get(name, NOBODY)
    roles = [role for role, keys in (("Director", me["directed"]), ("Actor", me["acted"])) if keys]
    years = [films[key]["year"] for key in me["films"] if films[key]["year"]]
    rated = [films[key]["rating"] for key in me["films"] if films[key]["rating"]]
    said = [" and ".join(roles), count_films(len(me["films"])) if roles else "No films here yet"]
    if years:
        said[1] += f", {min(years)} to {max(years)}" if min(years) < max(years) else f", {years[0]}"
    if rated:
        said.append(f"we give them {sum(rated) / len(rated):.1f} on average")
    posters = [
        {
            "key": key,
            "src": poster_url(films[key]),
            "title": films[key]["title"],
            "href": link_to(pages, "film", key),
            "note": f"{films[key]['year'] or ''}  {'directed' if key in me['directed'] else 'acted'}",
        }
        for key in me["films"]
    ]
    return {"role": "  ·  ".join(filter(None, said)), "films": posters}


def about(library: str, person: str) -> nu.Nu:
    page = AboutView.page

    def draw(now: nu.Ref) -> nu.Nu:
        return page.head.role.set(now["role"]) >> draw_posters(page.films, now["films"])

    first = ui.boot(page) >> page.head.face.set_name(person)
    return first >> follow(library, _About, person, draw=draw)


# --- worked with ---


class WorkedWithView(nu.Shape):
    both = ui.GridRef.slot(cols=2, stack_below=800, gap=4)


@nu.host
def _WorkedWith(films: dict, pages: dict, name: str) -> dict:
    people = people_of(films)
    mine = people.get(name, NOBODY)["films"]
    shared = {
        other: [films[key]["title"] for key in person["films"] if key in mine]
        for other, person in people.items()
        if other != name
    }
    close = sorted(filter(shared.get, shared), key=lambda other: (-len(shared[other]), other))[:10]

    def link(other: str) -> dict[str, str]:
        href = link_to(pages, "person", slug(other)) if has_page(people[other]) else ""
        return {"href": href, "title": other} if href else {"title": other}

    return {
        "rows": [
            {"key": slug(other), "person": link(other), "films": ", ".join(shared[other])}
            for other in close
        ],
        "ratings": [[films[key]["title"], films[key]["rating"]] for key in mine],
    }


def worked_with(library: str, person: str) -> nu.Nu:
    both = WorkedWithView.both
    people = both[0, 0].to(
        ui.CardRef.slot(title="Worked with", subtitle="most films together first")
    )
    table = people["people"].to(
        ui.DataTableRef.slot(
            columns=[
                {
                    "key": "person",
                    "label": "Person",
                    "cell": ui.PageLinkRef.slot(variant="inline"),
                    "width": 200,
                },
                {"key": "films", "label": "Films together", "wrap": "truncate"},
            ],
            row_key="key",
            label="Worked with",
            density="compact",
        )
    )
    ratings = both[0, 1].to(ui.CardRef.slot(title="Our ratings", subtitle="their films, by year"))
    bars = ratings["ratings"].to(ui.BarChart.slot(horizontal=True, y_max=10, height=220))

    def draw(now: nu.Ref) -> nu.Nu:
        return table.set_rows(now["rows"]) >> bars.set(now["ratings"])

    return follow(library, _WorkedWith, person, draw=draw)


PERSON = (
    Spec("person.about", "0.1.0", about),
    Spec("person.worked-with", "0.1.0", worked_with),
)
