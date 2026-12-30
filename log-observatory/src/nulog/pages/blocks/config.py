"""Which store the Pages of a log read, how often, and how much of it."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..opening import Look
from ..settings import COUNT, EVERY, WINDOWS, Checked, Log, settings


__all__ = ["CONFIG"]


class Body(ui.Column):
    """What it draws: what is at the path, and the form."""

    check = ui.AlertRef.slot()
    form = ui.CardRef.slot(
        title="Store", subtitle="For this Log page and the pages in it", max_width="prose"
    )


class View(nu.Shape):
    """Its place on the Page."""

    body = Body.slot(gap=4)


_body = View.body


_path = (
    _body.form[0]
    .to(ui.FieldRef.slot(label="nulog store", help="The directory nulog.store(path) writes"))
    .control.to(ui.InputRef.slot(placeholder="/path/to/logs.db", mono=True))
)
_numbers = _body.form[1].to(ui.GridRef.slot(cols=3, gap=4, stack_below=560))


def _setting(at: int, label: str, control: nu.shape.Slot) -> ui.Ref:
    return _numbers[0, at].to(ui.FieldRef.slot(label=label)).control.to(control)


_every = _setting(
    0, "Read every, in seconds", ui.NumberInputRef.slot(min=EVERY[0], max=EVERY[1], step=0.5)
)
_count = _setting(
    1, "Messages in a read", ui.NumberInputRef.slot(min=COUNT[0], max=COUNT[1], step=50)
)
_window = _setting(2, "Metrics window", ui.SelectRef.slot(options=list(WINDOWS)))

_save = _body.form.footer[0].to(ui.ButtonRef.slot(label="Save", icon="save"))
_hint = _body.form.footer[1].to(ui.TextRef.slot(tone="muted", size="sm"))


def _show_check(path: nu.StrArg) -> nu.Nu:
    def draw(at: nu.Ref) -> nu.Nu:
        at = nu.Dict(at)
        tone = nu.Switch(at["state"], {"ok": "ok", "unset": "info"}, "danger")
        return _body.check.set(at["title"], body=at["note"], variant=tone)

    return nu.let(draw, at=Look(path))


def config(log: str) -> nu.Nu:
    """The settings in a form, which are kept on Save. All that read the store follow them."""
    kept = state(Log, log)

    def draw(now: nu.Ref) -> nu.Nu:
        now = nu.Dict(now)
        fields = _path.set(now["path"]) >> _every.set(now["every"]) >> _count.set(now["count"])
        return fields >> _window.set(now["window"]) >> _show_check(now["path"])

    def keep(asked: nu.Ref) -> nu.Nu:
        names = ("path", "every", "count", "window")
        writes = (getattr(kept, name).set(nu.Dict(asked)[name]) for name in names)
        return kv.atomic(nu.Sequential(*writes))

    show = nu.let(draw, now=settings(log))
    asked = Checked(*(nu.Object(one).fallback(None) for one in (_path, _every, _count, _window)))
    save = nu.let(keep, asked=asked) >> show >> _hint.set("Saved. The pages read with these now.")
    # The button, or Enter in a field.
    said = nu.OnAny(_save.on_click(), _path.on_submit(), _every.on_submit(), _count.on_submit())
    hint = _hint.set("Works at once, with no restart.")
    return (
        ui.boot(_body)
        >> _save.init()
        >> hint
        >> nu.ParallelAsync(
            nu.Reconcile(kv.atomic(kept.on_change()), show), nu.ReactEvery(said, save)
        )
    )


CONFIG = Spec("config", "0.1.0", config)
