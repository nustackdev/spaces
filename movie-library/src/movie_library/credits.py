"""Who is in the films, and in which. Plain Python over the films as they are kept."""

from __future__ import annotations

from .catalog import in_order


__all__ = ["NOBODY", "count_films", "has_page", "people_of"]


#: Somebody who is in no film.
NOBODY = {"films": [], "directed": [], "acted": []}


def people_of(films: dict[str, dict]) -> dict[str, dict[str, list[str]]]:
    """Everyone credited, by name: ``films``, ``directed`` and ``acted``, the keys of films by year."""
    people: dict[str, dict[str, list[str]]] = {}
    for key, film in in_order(films):
        roles = [(film["director"], "directed"), *((name, "acted") for name in film["cast"])]
        for name, role in roles:
            if not name:
                continue
            person = people.setdefault(name, {"films": [], "directed": [], "acted": []})
            if key not in person["films"]:
                person["films"].append(key)
            person[role].append(key)
    return people


def has_page(person: dict[str, list[str]]) -> bool:
    """Every director has a page, and everyone else in two films or more."""
    return bool(person["directed"]) or len(person["films"]) >= 2


def count_films(count: int) -> str:
    return f"{count} film" if count == 1 else f"{count} films"
