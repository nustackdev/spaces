"""The timeline: every film by year and rating, and decade by decade."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec

from movie_library.catalog import follow, in_order, link_to, stars


__all__ = ["TIMELINE"]


# --- by year ---


class ByYearView(nu.Shape):
    card = ui.CardRef.slot(
        title="Every film by year and our rating",
        subtitle="unrated and undated films are in the table below",
    )


@nu.host
def _Points(films: dict, pages: dict) -> dict[str, list[dict]]:
    """A series for each first genre."""
    points: dict[str, list[dict]] = {}
    for film in films.values():
        if film["rating"] and film["year"]:
            name = f"{film['title']} ({film['year']})  {stars(film['rating'])}"
            genre = next(iter(film["genres"]), "Other")
            points.setdefault(genre, []).append(
                {"name": name, "value": [str(film["year"]), film["rating"]]}
            )
    return dict(sorted(points.items()))


def by_year(library: str) -> nu.Nu:
    chart = ByYearView.card["chart"].to(
        ui.ScatterChart.slot(
            # Only says what the series of the data look like. With a name it would be in the legend.
            series=("",),
            symbol_size=14,
            # Years as numbers would show as 1,968.
            x_type="time",
            x_label="Year",
            y_label="Our rating",
            x_format="{yyyy}",
            tooltip_format="{b}",
            legend=True,
            height=360,
            option={"xAxis": {"boundaryGap": ["3%", "3%"]}},
        )
    )
    return follow(library, _Points, draw=chart.set)


# --- by decade ---


class ByDecadeView(nu.Shape):
    card = ui.CardRef.slot(title="Decade by decade", subtitle="every film, oldest first")


@nu.host
def _Rows(films: dict, pages: dict) -> list[dict]:
    return [
        {
            "key": key,
            "decade": f"{film['year'] // 10 * 10}s" if film["year"] else "undated",
            "year": film["year"] or None,
            "film": {"href": link_to(pages, "film", key), "title": film["title"]},
            "director": film["director"] or "unknown",
            "rating": stars(film["rating"]),
        }
        for key, film in in_order(films)
    ]


def by_decade(library: str) -> nu.Nu:
    table = ByDecadeView.card["films"].to(
        ui.DataTableRef.slot(
            columns=[
                {"key": "decade", "label": "Decade", "width": 100, "hide_below": 640},
                {"key": "year", "label": "Year", "kind": "number", "width": 80, "align": "end"},
                {"key": "film", "label": "Film", "cell": ui.PageLinkRef.slot(variant="inline")},
                {"key": "director", "label": "Director", "hide_below": 640},
                {"key": "rating", "label": "Our rating", "width": 110, "align": "end"},
            ],
            row_key="key",
            label="Decade by decade",
            density="compact",
        )
    )
    return follow(library, _Rows, draw=table.set_rows)


TIMELINE = (
    Spec("timeline.by-year", "0.1.0", by_year),
    Spec("timeline.by-decade", "0.1.0", by_decade),
)
