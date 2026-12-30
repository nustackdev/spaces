# Movie library

A [nuspace](https://nustack.dev) for the films you watch. Every film and every person in it is a live page, and all
pages show the same films: change a rating on one, and the table, the numbers, the posters, the timeline and the people
follow at once, in every window.

![The page of a library](docs/library.png)

## Start

Needs Python 3.10 or newer.

    pip install "git+https://github.com/nustackdev/spaces#subdirectory=movie-library"
    nuspace run my-space

Then `+`, and pick **Movie library**. It comes with twenty films, to edit and add to.

## What is in it

| Page | For |
| --- | --- |
| Movie library | the numbers, a field to add a film, all films as a table to edit and as posters |
| a film | its poster and credits, our rating and notes, related films, its facts to edit |
| People | every director, and everyone in two films or more |
| a person | their films, who they worked with, our ratings of them |
| Timeline | every film by year and rating, and decade by decade |
| Atlas | which director makes what, and all that the library keeps |

A film you add gets its page right away. Open that and edit the facts: whoever is credited and has no page yet gets one.

The posters are painted from the facts of a film. Nothing is fetched, so all of it works offline.

## From a script

A script or an agent adds a film with the same Recipe as the field on the page. The space may be running or not:

```python
import nu
from nucell.cell import Cell
from nucell.recipe import use
from nuspace.std.spaces import local

film = use(
    "movie_library.film",
    library=Cell.from_path("/Movie-library"),
    title="Barbie",
    year=2023,
    director="Greta Gerwig",
    cast=["Margot Robbie", "Ryan Gosling"],
    genres=["Comedy"],
    runtime=114,
)

nu.run_in_loop(local.open("my-space", body=nu.print(film)))
```

## How it is built

- `catalog.py`: what a library keeps. It is in the State of its page, and every Block finds it by the id of that
- `blocks/`: the Specs, a module for each kind of page. One Spec draws the notes of all films, with the film in its args
- `recipes.py`: a film, the pages of people, and the library, which is made with the other two
- `credits.py`, `genres.py`, `posters.py`: who is in which film, icons, and the posters
- `opening_films.py`: the twenty films

## License

Apache 2.0, see [LICENSE](LICENSE).
