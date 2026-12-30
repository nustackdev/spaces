"""Settings from the ui kit: a form to save, switches that save themselves, and a dialog that asks first."""

from __future__ import annotations

from functools import partial

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.page import on_params, params

from .site import links, site_recipes


__all__ = ["RECIPES", "SPECS"]


ZONES = ["America/Santiago", "Atlantic/Canary", "Africa/Windhoek", "Australia/Sydney", "UTC"]
ANGLES = ["Sexagesimal", "Decimal degrees"]

#: What each setting is until somebody changes it.
WORKSPACE = {
    "name": "Meridian Atacama",
    "address": "meridian.network/atacama",
    "zone": "America/Santiago",
    "coordinates": "Sexagesimal",
    "about": "Two reflectors and a spectrograph at 2,400 m, run for the southern transient programs.",
}
OBSERVING = {"book": True, "report": True, "moon": False, "airmass": 2.0}


class Kept(nu.Shape):
    """What it keeps."""

    #: The settings that somebody changed, by name.
    changed = kv.PrimitiveDictRef.slot()


def _change(values: nu.DictArg[str, object]) -> nu.Nu:
    changed = state(Kept).changed
    return kv.atomic(changed.set(nu.Dict(changed.fallback({})).merge(values)))


def _follow(controls: dict[str, ui.Ref], defaults: dict[str, object]) -> nu.Nu:
    """Keep each control at what is kept, whoever changed it."""
    changed = state(Kept).changed

    def show(now: nu.Ref) -> nu.Nu:
        return nu.Sequential(
            *(
                one.set(nu.Dict(now).get_item(name, defaults[name]))
                for name, one in controls.items()
            )
        )

    return nu.Reconcile(
        kv.atomic(changed.on_change()), nu.let(show, now=kv.atomic(changed.fallback({})))
    )


# --- the sections: each draws itself in a Column, and goes on ---


def _field(parent: ui.Ref, key: str, control: ui.Ref, label: str, help: str = "") -> ui.Ref:
    """The control of a new field."""
    return parent[key].to(ui.FieldRef.slot(label=label, help=help)).control.to(control)


def _workspace(main: ui.Ref) -> nu.Nu:
    """Fields that are saved together."""
    form = main["form"].to(ui.FormRef.slot(gap=4))
    pair = form["pair"].to(ui.GridRef.slot(max_columns=2, min_cell_width=220, gap=4))
    name, about = ui.InputRef.slot(required=True), ui.TextAreaRef.slot(rows=3)
    address = ui.InputRef.slot(mono=True, required=True)
    zones, angles = ui.SelectRef.slot(options=ZONES), ui.SelectRef.slot(options=ANGLES)
    controls = {
        "name": _field(pair, "name", name, "Name"),
        "address": _field(pair, "address", address, "Address", "Where members sign in."),
        "zone": _field(pair, "zone", zones, "Time zone", "Plans and reports use it."),
        "coordinates": _field(pair, "coordinates", angles, "Coordinates"),
        "about": _field(form, "about", about, "About", "A line or two for the sign-in page."),
    }
    end = form["end"].to(ui.RowRef.slot(gap=3))
    save = end["save"].to(ui.ButtonRef.slot(label="Save changes", submit=True))
    saved = end["saved"].to(ui.TextRef.slot(tone="secondary", size="sm"))

    def keep(sent: nu.Ref) -> nu.Nu:
        values = nu.Dict(sent["values"])
        change = _change(nu.Dict(values["pair"]).merge(nu.Dict.of(about=values["about"])))
        return change >> saved.set("Saved") >> nu.Delay(2.0) >> saved.set("")

    drawn = nu.Sequential(*(one.init() for one in (*controls.values(), save, saved)))
    return drawn >> nu.ParallelAsync(
        nu.ReactLatest(form.on_submit(), keep), _follow(controls, WORKSPACE)
    )


def _observing(main: ui.Ref) -> nu.Nu:
    """Switches and a slider, each saved as it is moved, and a button that puts them back."""
    airmass = ui.SliderRef.slot(min=1.0, max=3.0, step=0.1)
    lower = "Lower keeps targets higher in the sky."
    controls = {
        "book": main["book"].to(ui.SwitchRef.slot(label="Book clear nights on their own")),
        "report": main["report"].to(ui.SwitchRef.slot(label="Email the morning report")),
        "moon": main["moon"].to(
            ui.SwitchRef.slot(label="Skip nights within three days of full moon")
        ),
        "airmass": _field(main, "airmass", airmass, "Highest airmass", lower),
    }
    end = main["end"].to(ui.RowRef)
    reset = end["reset"].to(
        ui.ButtonRef.slot(label="Reset", icon="rotate-ccw", variant="secondary", size="sm")
    )

    def keep(name: str) -> nu.Nu:
        moved = controls[name].on_change()
        return nu.ReactEvery(moved, lambda said: _change(nu.Dict.of(**{name: said["value"]})))

    drawn = nu.Sequential(*(one.init() for one in (*controls.values(), reset)))
    return drawn >> nu.ParallelAsync(
        *(keep(name) for name in controls),
        nu.ReactEvery(reset.on_click(), _change(OBSERVING)),
        _follow(controls, OBSERVING),
    )


def _danger(main: ui.Ref) -> nu.Nu:
    """A button that does nothing before somebody said yes."""
    box = main["box"].to(ui.CardRef.slot(variant="outline", padding=4))
    row = box["row"].to(ui.RowRef.slot(gap=4, wrap=True, grow={"words": 1}))
    words = row["words"].to(ui.ColumnRef.slot(gap=1))
    what = ui.TextRef.slot(value="Delete this workspace", weight="semibold")
    then = "All its settings go, and it begins anew."
    delete = row["delete"].to(
        ui.ButtonRef.slot(label="Delete workspace", icon="trash-2", variant="danger")
    )

    dialog = main["dialog"].to(ui.DialogRef.slot(title="Delete this workspace?"))
    buttons = dialog["buttons"].to(ui.RowRef.slot(gap=2, justify="end"))
    no = buttons["no"].to(ui.ButtonRef.slot(label="Keep it", variant="secondary"))
    yes = buttons["yes"].to(ui.ButtonRef.slot(label="Delete", variant="danger"))

    drawn = nu.Sequential(
        words["what"].to(what).init(),
        words["then"].to(ui.TextRef.slot(value=then, tone="secondary", size="sm")).init(),
        delete.init(),
        dialog["text"].to(ui.TextRef.slot(value=then)).init(),
        no.init(),
        yes.init(),
    )
    gone = kv.atomic(state(Kept).changed.set({}))
    return drawn >> nu.ParallelAsync(
        nu.ReactEvery(delete.on_click(), dialog.set_open(True)),
        nu.ReactEvery(no.on_click(), dialog.set_open(False)),
        nu.ReactEvery(yes.on_click(), gone >> dialog.set_open(False)),
    )


#: By their name in the address: the label, the icon, what is said of it, and what draws it.
SECTIONS = {
    "workspace": (
        "Workspace",
        "settings",
        "Shown on every page and in every email.",
        _workspace,
    ),
    "observing": (
        "Observing",
        "target",
        "What a new request starts with. Each request can change them.",
        _observing,
    ),
    "danger": ("Danger zone", "shield", "What can't be taken back.", _danger),
}


def _draw(to: dict[str, str], section: str) -> nu.Nu:
    """The sections down the side, and one of them beside that."""
    root = ui.ContainerRef("settings")
    layout = root["layout"].to(
        ui.GridRef.slot(cols="240px 1fr", gap=10, align="start", stack_below=768)
    )
    side = layout[0, 0].to(ui.ColumnRef.slot(gap=6))
    back = ui.LinkRef.slot(
        label="Dashboard", href=to["dashboard"], icon="arrow-left", variant="muted"
    )
    drawn = [root.init(), side["back"].to(back).init()]
    nav = side["nav"].to(ui.NavListRef.slot(label="Settings"))
    for name, (label, icon, _, _) in SECTIONS.items():
        href = f"{to['settings']}?section={name}"
        link = ui.NavLinkRef.slot(label=label, href=href, icon=icon, active=name == section)
        drawn.append(nav[name].to(link).init())

    label, _, about, draw = SECTIONS[section]
    main = layout[0, 1].to(ui.ColumnRef.slot(gap=5, max_width="panel"))
    title = ui.HeadingRef.slot(label=label, level=1, size="3xl", subtitle=about)
    return nu.Sequential(*drawn, main["title"].to(title).init(), draw(main))


def settings() -> nu.Nu:
    """The section in the address, drawn anew when that is another one."""
    sections = {name: links(partial(_draw, section=name)) for name in SECTIONS}
    shown = nu.SwitchDo(params().get_item("section", ""), sections, sections["workspace"])
    return nu.ReactLatest(on_params(), ui.Clear() >> shown, initial=True)


SPECS = (Spec("settings", "0.1.0", settings),)

RECIPES = site_recipes(
    *SPECS,
    "A form, switches and a dialog from the ui kit, all of them kept.",
    title="Settings",
    icon="lucide:wrench",
)
