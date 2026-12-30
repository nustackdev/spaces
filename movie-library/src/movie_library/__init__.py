"""A movie library: films, the people who made them, and what we made of them, as live pages.

- :mod:`.catalog`: what a library keeps, and how its Blocks read it.
- :mod:`.blocks`: the Specs of its Blocks, a module for each kind of page.
- :mod:`.recipes`: what makes a library, a film, and the pages of people.
- :mod:`.credits`, :mod:`.genres`, :mod:`.posters`: who is in which film, icons, and the posters.
- :mod:`.opening_films`: the films a new library has.
"""

from .blocks import ATLAS, FILM, LIBRARY, PEOPLE, PERSON, TIMELINE
from .recipes import RECIPES


__all__ = ["RECIPES", "SPECS"]


SPECS = (*LIBRARY, *FILM, *PERSON, *PEOPLE, *TIMELINE, *ATLAS)
