"""The Blocks, one module for each kind of page. Each names its Specs in the order they have on the page.

All take the id of the library they are of. Those of a film take its key too, and those of a
person the name.
"""

from .atlas import ATLAS
from .film import FILM
from .library import LIBRARY
from .people import PEOPLE
from .person import PERSON
from .timeline import TIMELINE


__all__ = ["ATLAS", "FILM", "LIBRARY", "PEOPLE", "PERSON", "TIMELINE"]
