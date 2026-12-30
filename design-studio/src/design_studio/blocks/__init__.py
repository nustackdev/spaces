"""The Blocks, by what they are about, and their Specs.

- :mod:`.home`: the front page.
- :mod:`.tokens` and :mod:`.charts`: the tokens as controls, tables and charts.
- :mod:`.drawing`: anything that is drawn from them, and the theme it is drawn in.
- :mod:`.mark`, :mod:`.checks`, :mod:`.proposals`, :mod:`.releases`: a Page each.
"""

from . import charts, checks, drawing, home, mark, proposals, releases, tokens


__all__ = ["SPECS"]


SPECS = (
    *(home.CONTENTS, home.NUMBERS, home.ACTIVITY),
    *(tokens.CONTROLS, tokens.UNDO, tokens.COLOR_TABLE, tokens.TOKEN_TABLE, tokens.HISTORY),
    *(charts.COLOR_STEPS, charts.EASINGS),
    *(drawing.DRAWING, drawing.THEME),
    *(mark.MARK_VARIANTS, mark.MARK_SOURCE),
    *(checks.CHECK_SUMMARY, checks.PAIRS, checks.RULES),
    *(proposals.INBOX, proposals.OPEN_PROPOSAL, proposals.DECIDED),
    *(releases.NEW_RELEASE, releases.RELEASE_TABLE, releases.BUILD_PROGRESS),
    *(releases.RELEASE_IMAGES, releases.RELEASE_FILES, releases.RELEASE_CSS),
)
