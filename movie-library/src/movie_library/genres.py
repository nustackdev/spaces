"""The icon of a film, by its first genre."""

from __future__ import annotations

import nu


__all__ = ["GenreIcon"]


ICONS = {
    "Sci-Fi": "🚀",
    "Crime": "🕵️",
    "Drama": "🎭",
    "Horror": "👻",
    "Thriller": "🗝️",
    "Western": "🤠",
    "Animation": "✨",
    "Fantasy": "🪄",
    "Action": "💥",
    "Adventure": "🧭",
    "Comedy": "😄",
    "Romance": "💌",
}


@nu.host
def GenreIcon(genres: list[str]) -> str:
    """The icon for the page of a film with these genres."""
    return "emoji:" + ICONS.get(next(iter(genres), ""), "🎬")
