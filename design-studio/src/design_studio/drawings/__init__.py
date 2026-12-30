"""The drawings: html documents made from the tokens. Plain Python.

:data:`DRAWINGS` has all that need nothing but the tokens and a theme, by name. The Block
``drawing`` shows any of them.
"""

from __future__ import annotations

from .components import gallery
from .foundations import elevation, motion, palette, space, specimen
from .mark import assets
from .mocks import app, hero, readme, social
from .overview import overview
from .review import contrast_sheet


__all__ = ["DRAWINGS"]


#: By name: from the tokens and ``dusk``, ``dawn`` or ``auto`` to a whole document.
DRAWINGS = {
    "overview": overview,
    "palette": palette,
    "type": specimen,
    "space": space,
    "elevation": elevation,
    "motion": motion,
    "mark": assets,
    "components": gallery,
    "site": hero,
    "app": app,
    "social-card": social,
    "readme": readme,
    "contrast": contrast_sheet,
}
