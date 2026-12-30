"""How a store is read, and what that costs."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec


__all__ = ["ABOUT"]


_TEXT = """\
### How the store is read

- It is opened **read only**, as a RocksDB secondary: it never takes the lock of the writer, so the program \
that writes the store goes on writing. Each read sees what was written by then.
- **Messages** reads some entries from one end of a stream, which takes the same time at a hundred entries or \
a billion. The level and the text filter keep rows of that read, they never search the whole stream.
- **Metrics** draws a sample of the window, at most 500 points, which takes the same time however many points \
the window holds.
- Nobody tells these pages of a new entry, so they look again and again: that is `Read every`. A stream with \
nothing new is not read again.
- A path with nothing at it is looked at every two seconds. Open the page first and start the writer after, \
and it shows up.
"""


class View(nu.Shape):
    """What it draws."""

    text = ui.MarkdownRef.slot(value=_TEXT)


def about() -> nu.Nu:
    """The text, and nothing else."""
    return ui.boot(View.text) >> nu.Park()


ABOUT = Spec("about", "0.1.0", about)
