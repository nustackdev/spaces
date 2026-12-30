"""The tokens themselves: the palette, type, spacing, elevation and motion."""

from __future__ import annotations

from html import escape

from design_studio.design import checks, color
from design_studio.design.tokens import COLORS, THEMES, changed, num, theme

from .document import KIT, page, scoped


PALETTE_CSS = """
.two{display:grid;grid-template-columns:1fr 1fr;gap:0}.themed{padding:20px 22px}
.grp{margin-bottom:18px}.grp:last-child{margin-bottom:0}.grp .k{margin-bottom:8px}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:8px}
.chip .s{height:44px;border-radius:var(--r-md);border:1px solid var(--line-subtle);display:flex;align-items:flex-end;padding:4px 6px;font-size:10px;font-weight:600}
.chip .n{font-size:11px;font-weight:500;margin-top:5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.chip .h{font-size:10.5px;color:var(--ink-3);font-family:var(--font-mono)}
.chip.ch .s{outline:2px solid var(--afterglow-focus);outline-offset:1px}
.head{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px}
.head b{font-size:var(--fs-xl);font-weight:var(--fw-title)}
"""


def _chips(tokens: dict[str, str], name: str) -> str:
    th, moved = theme(tokens, name), changed(tokens)
    out = []
    for g in dict.fromkeys(group for group, *_ in COLORS):
        chips = []
        for grp, tok, *_ in COLORS:
            if grp != g:
                continue
            ratio = color.contrast(th["ink-1"], th[tok])
            label = "Aa" if ratio >= 4.5 else ""
            ink = th["ink-1"] if ratio >= 4.5 else "#ffffff"
            cls = "chip ch" if f"{name}:{tok}" in moved else "chip"
            chips.append(
                f'<div class="{cls}"><div class="s" style="background:{th[tok]};color:{ink}">{label}</div>'
                f'<div class="n">{tok}</div><div class="h">{th[tok]}</div></div>'
            )
        out.append(
            f'<div class="grp"><div class="k">{g}</div><div class="chips">{"".join(chips)}</div></div>'
        )
    return "".join(out)


def palette(tokens: dict[str, str], mode: str = "auto") -> str:
    """Every color, Dusk beside Dawn. Changed tokens get a ring."""
    sides = "".join(
        scoped(
            tokens,
            t,
            f'<div class="head"><b>{t.title()}</b><span class="quiet">{"dark" if t == "dusk" else "light"}</span></div>'
            + _chips(tokens, t),
        )
        for t in THEMES
    )
    return page(tokens, f'<div class="two">{sides}</div>', mode=mode, css=PALETTE_CSS, pad=0)


TYPE_CSS = """
.two{display:grid;grid-template-columns:1fr 1fr}.themed{padding:22px 26px}
.step{display:grid;grid-template-columns:86px 1fr;gap:16px;align-items:baseline;padding:10px 0;border-bottom:1px solid var(--line-subtle)}
.step:last-child{border-bottom:0}.step .m{font-family:var(--font-mono);font-size:11px;color:var(--ink-3);line-height:1.4}
.step .m b{color:var(--ink-2);font-weight:500;display:block;font-family:var(--font-sans);font-size:12px}
.sample{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.voices{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:18px}
.voice{border:1px solid var(--line);border-radius:var(--r-lg);padding:14px 16px;background:var(--ground-card)}
.voice .big{font-size:40px;letter-spacing:-.02em;line-height:1.1;margin:6px 0}
pre{margin:8px 0 0;font-family:var(--font-mono);font-size:12.5px;line-height:1.6;color:var(--ink-2)}
.kw{color:var(--afterglow-text)}.st{color:var(--aurora)}.fn{color:var(--starlight)}.cm{color:var(--ink-3)}.ty{color:var(--sunset)}
"""


_TYPE = (
    ("hero", "Computational space", 600),
    ("display", "Everything is connected", 600),
    ("3xl", "One system, every surface", 600),
    ("2xl", "Afterglow is us acting in the sky", 600),
    ("xl", "Reading breathes. Tools are dense, pages are not.", 400),
    ("lg", "Run block  ·  Open beside  ·  Duplicate", 500),
    ("base", "Default app text sits at thirteen pixels, neutral tracking.", 400),
    ("sm", "Secondary text, dense table cells, metadata", 400),
    ("xs", "MICRO LABEL  ·  BADGE  ·  11PX FLOOR", 500),
)


def specimen(tokens: dict[str, str], mode: str = "auto") -> str:
    """The type ladder, each step set at its size, then the two voices."""
    steps = []
    for step, text, weight in _TYPE:
        px = num(tokens, f"type.{step}")
        w = num(tokens, "type.title-weight") if weight == 600 else weight
        tr = num(tokens, "type.tracking") if px >= 32 else (0.01 if px <= 12 else 0)
        steps.append(
            f'<div class="step"><div class="m"><b>{step}</b>{px:g}px · {w:g}</div>'
            f'<div class="sample" style="font-size:{px:g}px;font-weight:{w:g};letter-spacing:{tr:g}em;line-height:1.15">{escape(text)}</div></div>'
        )
    code = (
        '<span class="kw">def</span> <span class="fn">swatch</span>():\n'
        '    <span class="cm"># drawn again whenever a token moves</span>\n'
        '    <span class="kw">return</span> live(tokens, '
        'draw(<span class="st">"afterglow"</span>))'
    )
    voices = (
        f'<div class="voices"><div class="voice"><div class="k">words · {escape(tokens["type.sans"])}</div>'
        f'<div class="big" style="font-weight:var(--fw-title)">Aa Gg Rr 0123</div><div class="muted">Plain letters that get out of the way. 400 to read, 500 for controls, 600 for titles.</div></div>'
        f'<div class="voice"><div class="k">code · {escape(tokens["type.mono"])}</div><pre>{code}</pre></div></div>'
    )
    return page(tokens, "".join(steps) + voices, mode=mode, css=TYPE_CSS, pad=22)


SPACE_CSS = """
.ladder{display:flex;flex-direction:column;gap:6px}.lad{display:grid;grid-template-columns:40px 1fr 60px;gap:12px;align-items:center;font-size:12px}
.lad i{display:block;height:12px;background:var(--starlight-soft);border:1px solid color-mix(in srgb,var(--starlight) 45%,transparent);border-radius:2px}
.lad .m{font-family:var(--font-mono);color:var(--ink-3);text-align:right}.lad.bad i{background:var(--ember-soft);border-color:var(--ember)}
.radii{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin-top:6px}
.rad{height:84px;border:1.5px solid var(--line-strong);background:var(--ground-card);display:flex;align-items:flex-end;padding:8px;font-size:12px;color:var(--ink-2)}
.cols2{display:grid;grid-template-columns:1fr 1.25fr;gap:32px}h4{margin:0 0 12px;font-size:12px;font-weight:600;color:var(--ink-2)}
.grid4{background-image:linear-gradient(var(--line-subtle) 1px,transparent 1px),linear-gradient(90deg,var(--line-subtle) 1px,transparent 1px);
  background-size:var(--u) var(--u);border-radius:var(--r-lg);border:1px solid var(--line);padding:calc(var(--u)*4);margin-top:18px}
.grid4 .card{padding:calc(var(--u)*3) calc(var(--u)*4);display:flex;gap:calc(var(--u)*3);align-items:center}
"""


def space(tokens: dict[str, str], mode: str = "auto") -> str:
    """The spacing ladder on the grid, the radii, a card laid on the grid."""
    unit = num(tokens, "space.unit")
    steps = checks.grid(tokens)
    top = max(steps)
    ladder = "".join(
        f'<div class="lad{" bad" if s % 4 else ""}"><span class="quiet">{k}</span><i style="width:{s / top * 100:.1f}%"></i><span class="m">{s}px</span></div>'
        for k, s in zip((1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24), steps, strict=False)
    )
    radii = "".join(
        f'<div class="rad" style="border-radius:{r}">{n}<br>{v}</div>'
        for n, r, v in (
            ("none", "0", "0px"),
            ("sm", "var(--r-sm)", f"{num(tokens, 'radius.sm'):g}px"),
            ("md", "var(--r-md)", f"{num(tokens, 'radius.md'):g}px"),
            ("lg", "var(--r-lg)", f"{num(tokens, 'radius.lg'):g}px"),
            ("xl", "var(--r-xl)", f"{num(tokens, 'radius.xl'):g}px"),
        )
    )
    card = (
        '<div class="grid4"><div class="card"><button class="btn primary">Run</button><div><div style="font-weight:500">Laid on the grid</div>'
        f'<div class="quiet" style="font-size:12px">padding {unit * 3:g} and {unit * 4:g}, gap {unit * 3:g}, all in units of {unit:g}</div></div></div></div>'
    )
    body = (
        f'<div class="cols2"><div><h4>Spacing, in units of {unit:g}px</h4><div class="ladder">{ladder}</div></div>'
        f'<div><h4>Radius</h4><div class="radii">{radii}</div>{card}</div></div>'
    )
    return page(tokens, body, mode=mode, css=KIT + SPACE_CSS, pad=22)


ELEV_CSS = """
.two{display:grid;grid-template-columns:1fr 1fr}.themed{padding:26px 24px}
.lv{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.lv>div{height:96px;padding:12px;font-size:12px}
.lv b{display:block;font-weight:600;font-size:13px;margin-bottom:2px}
"""


def elevation(tokens: dict[str, str], mode: str = "auto") -> str:
    """The four levels, Dusk beside Dawn."""
    cells = (
        '<div class="lv"><div class="card"><b>0 flat</b><span class="quiet">ground-card, line</span></div>'
        '<div class="raised"><b>1 raised</b><span class="quiet">overlay, raised</span></div>'
        '<div class="floating"><b>2 floating</b><span class="quiet">menus, popovers</span></div>'
        '<div class="modal"><b>3 modal</b><span class="quiet">dialogs, sheets</span></div></div>'
    )
    sides = "".join(scoped(tokens, t, cells) for t in THEMES)
    return page(tokens, f'<div class="two">{sides}</div>', mode=mode, css=KIT + ELEV_CSS, pad=0)


MOTION_CSS = """
.stage{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.box{background:var(--ground-card);border:1px solid var(--line);border-radius:var(--r-lg);height:200px;position:relative;overflow:hidden;padding:12px}
.box .k{position:absolute;left:12px;bottom:10px}
.cap{position:absolute;right:12px;bottom:10px;font-family:var(--font-mono);font-size:11px;color:var(--ink-3)}
.m1{position:absolute;left:50%;top:44%;margin:-10px 0 0 -17px;transform:scale(1.4)}
.m1 .sw::after{animation:thumb 2.4s infinite}.m1 .sw{animation:fill 2.4s infinite}
@keyframes thumb{0%,40%{transform:translateX(0);animation-timing-function:var(--ease-out)}50%,90%{transform:translateX(14px);animation-timing-function:var(--ease-out)}100%{transform:translateX(0)}}
@keyframes fill{0%,40%{background:var(--line-strong)}50%,90%{background:var(--afterglow)}100%{background:var(--line-strong)}}
.m2{position:absolute;left:24px;top:22px}.m2 .floating{position:absolute;top:40px;left:0;transform-origin:top left;animation:menu 2.4s infinite}
@keyframes menu{0%,15%{opacity:0;transform:translateY(4px)}25%,75%{opacity:1;transform:none}85%,100%{opacity:0;transform:translateY(4px)}}
.scrim{position:absolute;inset:0;background:color-mix(in srgb,var(--ground-deep) 70%,transparent);animation:scrim 3s infinite}
.m3 .modal{position:absolute;left:50%;top:50%;width:70%;margin-left:-35%;margin-top:-44px;padding:14px;animation:dlg 3s infinite}
@keyframes scrim{0%,10%{opacity:0}30%,75%{opacity:1}90%,100%{opacity:0}}
@keyframes dlg{0%,10%{opacity:0;transform:scale(.98)}30%,75%{opacity:1;transform:none}90%,100%{opacity:0;transform:scale(.98)}}
"""


def motion(tokens: dict[str, str], mode: str = "auto") -> str:
    """Three live loops, each at its step's duration and the tokens's easing."""
    fast, base, slow = (num(tokens, f"motion.{m}") for m in ("fast", "base", "slow"))

    body = f"""
<div class="stage">
 <div class="box"><div class="m1"><span class="sw"></span></div><div class="k">fast · switch</div><div class="cap">{fast:g}ms</div></div>
 <div class="box"><div class="m2"><button class="btn secondary sm">Actions &#9662;</button>
  <div class="floating menu"><div class="on">Open beside</div><div>Rename</div><div>Duplicate</div></div></div>
  <div class="k">base · menu</div><div class="cap">{base:g}ms</div></div>
 <div class="box m3"><div class="scrim"></div><div class="modal"><b style="font-weight:var(--fw-title)">Cut release v1.5.0?</b>
  <div class="quiet" style="font-size:12px;margin-top:4px">Forty files from the tokens as they stand.</div></div>
  <div class="k">slow · dialog</div><div class="cap">{slow:g}ms</div></div>
</div>"""
    # The share of each loop a move takes is its duration over the loop's length.
    timing = (
        f".m1 .sw::after,.m1 .sw{{animation-duration:{fast * 20 / 1000:.2f}s}}"
        f".m2 .floating{{animation-duration:{base * 13.3 / 1000:.2f}s;animation-timing-function:var(--ease-out)}}"
        f".scrim,.m3 .modal{{animation-duration:{slow * 10.7 / 1000:.2f}s;animation-timing-function:var(--ease-in-out)}}"
    )
    return page(tokens, body, mode=mode, css=KIT + MOTION_CSS + timing, pad=18)
