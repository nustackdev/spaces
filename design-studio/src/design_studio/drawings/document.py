"""What every drawing is made with: a whole html document that carries the tokens as CSS variables.

Every document has its own fonts, as a frame reaches nothing outside it. No body names a color:
it reaches for ``var(--afterglow)``, ``var(--r-md)`` or ``var(--dur-fast)``, so one change to a
token moves every drawing that uses it.

``mode`` is the theme it is drawn in: ``dusk``, ``dawn``, or ``auto`` for that of the viewer's
system. Some drawings show both themes side by side whatever the mode.
"""

from __future__ import annotations

from design_studio.design import logo
from design_studio.design.tokens import THEMES, num, theme

from . import fonts


FACES = (
    "@font-face{font-family:Inter;src:url(data:font/woff2;base64,"
    + fonts.INTER
    + ") format('woff2');font-weight:400 600}"
    "@font-face{font-family:'JetBrains Mono';src:url(data:font/woff2;base64,"
    + fonts.MONO
    + ") format('woff2')}"
)


def colors(tokens: dict[str, str], name: str) -> str:
    """One theme's colors and every scalar token, as CSS variables."""
    th = theme(tokens, name)
    out = [f"--{k}:{v}" for k, v in th.items()]
    out.append(f"--scheme:{'dark' if name == 'dusk' else 'light'}")
    shadows = {
        "dusk": (
            "inset 0 1px 0 rgba(255,255,255,.03),0 1px 2px rgba(0,0,0,.3)",
            "inset 0 1px 0 rgba(255,255,255,.05),0 2px 4px rgba(0,0,0,.24),0 8px 20px rgba(0,0,0,.3)",
            "inset 0 1px 0 rgba(255,255,255,.05),0 8px 16px rgba(0,0,0,.26),0 24px 56px rgba(0,0,0,.34)",
        ),
        "dawn": (
            "0 1px 1px rgba(26,29,36,.04),0 1px 3px rgba(26,29,36,.06)",
            "0 2px 4px rgba(26,29,36,.05),0 6px 16px rgba(26,29,36,.08)",
            "0 4px 8px rgba(26,29,36,.05),0 20px 48px rgba(26,29,36,.12)",
        ),
    }[name]
    out += [f"--sh-raised:{shadows[0]}", f"--sh-floating:{shadows[1]}", f"--sh-modal:{shadows[2]}"]
    return ";".join(out)


def scalars(tokens: dict[str, str]) -> str:
    """Every token that is no color, as CSS variables."""
    out = [
        f"--font-sans:'{tokens['type.sans']}',Inter,ui-sans-serif,system-ui,sans-serif",
        f"--font-mono:'{tokens['type.mono']}','JetBrains Mono',ui-monospace,monospace",
    ]
    for step in ("xs", "sm", "base", "lg", "xl", "2xl", "3xl", "display", "hero"):
        out.append(f"--fs-{step}:{num(tokens, f'type.{step}'):g}px")
    out.append(f"--fw-title:{num(tokens, 'type.title-weight'):g}")
    out.append(f"--tr-display:{num(tokens, 'type.tracking'):g}em")
    u = num(tokens, "space.unit")
    out.append(f"--u:{u:g}px")
    for k in (1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24):
        out.append(f"--s{k}:{u * k:g}px")
    out.append(f"--control:{num(tokens, 'space.control'):g}px")
    for r in ("sm", "md", "lg", "xl"):
        out.append(f"--r-{r}:{num(tokens, f'radius.{r}'):g}px")
    for m in ("fast", "base", "slow"):
        out.append(f"--dur-{m}:{num(tokens, f'motion.{m}'):g}ms")
    for e in ("ease-out", "ease-in", "ease-in-out"):
        out.append(f"--{e}:cubic-bezier({tokens[f'motion.{e}']})")
    return ";".join(out)


def tokens_css(tokens: dict[str, str], mode: str, on: str = ":root") -> str:
    """The tokens as CSS variables of what the selector ``on`` finds, with the colors of ``mode``."""
    if mode in THEMES:
        return f"{on}{{{scalars(tokens)};{colors(tokens, mode)}}}"
    dusk = f"@media (prefers-color-scheme: dark){{{on}{{{colors(tokens, 'dusk')}}}}}"
    return f"{on}{{{scalars(tokens)};{colors(tokens, 'dawn')}}}{dusk}"


BASE = """
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--ground);color:var(--ink-1);font-family:var(--font-sans);font-size:var(--fs-base);line-height:1.5;
  -webkit-font-smoothing:antialiased;color-scheme:var(--scheme)}
code,.mono{font-family:var(--font-mono);font-variant-ligatures:none}
.k{font-size:var(--fs-xs);font-weight:500;letter-spacing:.04em;text-transform:uppercase;color:var(--ink-3)}
.muted{color:var(--ink-2)}.quiet{color:var(--ink-3)}
.t-dusk{background:var(--ground)}
"""


#: For a narrow window: what is side by side goes one below the other.
NARROW = """
@media (max-width:640px){
  .two,.cols,.cols2,.ab,.gl,.sheet,.voices,.stage,.split,.fam,.app,.pair,.win{grid-template-columns:minmax(0,1fr)!important}
  .lv,.radii,.grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .app{height:auto}.app .sb,.win aside,header nav a{display:none}
  .dr{grid-template-columns:1fr 1fr}.dr .key{grid-column:1/-1}.dr .arrow{display:none}
  .markcell{gap:16px}.sample{white-space:normal}
  h1{font-size:34px}.actions{flex-wrap:wrap}.scale{zoom:.2}
}
"""


def page(
    tokens: dict[str, str],
    body: str,
    *,
    mode: str = "auto",
    css: str = "",
    pad: int = 20,
    glyph: bool = False,
) -> str:
    """A whole document around ``body``, the tokens as variables, in ``mode``."""
    defs = logo.glyph_defs() if glyph else ""
    return (
        '<!doctype html><html><head><meta charset="utf-8"><style>'
        + FACES
        + tokens_css(tokens, mode)
        + BASE
        + f"body{{padding:{pad}px}}"
        + css
        + NARROW
        + f"</style></head><body>{defs}{body}</body></html>"
    )


def scoped(tokens: dict[str, str], name: str, inner: str, cls: str = "") -> str:
    """``inner`` drawn in one theme whatever the document's mode."""
    return f'<div class="themed {cls}" style="{colors(tokens, name)};background:var(--ground);color:var(--ink-1)">{inner}</div>'


def mark(
    tokens: dict[str, str],
    name: str,
    size: int,
    *,
    small: bool = False,
    css: str = "",
    uid: str = "",
) -> str:
    """One mark inline, pointing at the document's one glyph (``page(glyph=True)``)."""
    svg = logo.asset(tokens, name, small=small, shared=True, uid=uid)
    attrs = f'width="{size}" height="{size}" role="img" aria-label="Nu {name}" style="display:block;flex:none;{css}"'
    return svg.replace("<svg ", f"<svg {attrs} ", 1)


def lockup(tokens: dict[str, str], height: int, uid: str = "lk") -> str:
    """The mark beside the wordmark, inline."""
    svg = logo.lockup(tokens, "var(--ink-1)", shared=True, uid=uid)
    return svg.replace(
        "<svg ", f'<svg height="{height}" width="{height * 300 / 64:.0f}" style="display:block" ', 1
    )


KIT = """
.btn{display:inline-flex;align-items:center;gap:var(--s2);height:var(--control);padding:0 var(--s3);border-radius:var(--r-md);
  font:500 var(--fs-lg)/1 var(--font-sans);border:1px solid transparent;cursor:pointer;white-space:nowrap;
  transition:background var(--dur-fast) var(--ease-out),box-shadow var(--dur-fast) var(--ease-out),transform var(--dur-fast) var(--ease-out)}
.btn.primary{background:var(--afterglow);color:var(--on-afterglow);border-color:var(--afterglow-ring,var(--afterglow-pressed))}
.btn.primary:hover,.btn.primary.hov{background:var(--afterglow-hover)}.btn.primary:active,.btn.primary.prs{background:var(--afterglow-pressed)}
.btn.secondary{background:var(--ground-overlay);color:var(--ink-1);border-color:var(--line);box-shadow:var(--sh-raised)}
.btn.secondary:hover,.btn.secondary.hov{background:var(--ground-hover)}
.btn.ghost{background:transparent;color:var(--ink-1)}.btn.ghost:hover,.btn.ghost.hov{background:var(--hover)}
.btn.danger{background:var(--ember-solid);color:#fff}
.btn.sm{height:calc(var(--control) - 8px);font-size:var(--fs-sm);padding:0 var(--s2)}
.btn.icon{width:var(--control);padding:0;justify-content:center}
.btn:focus-visible,.btn.foc{outline:2px solid var(--afterglow-focus);outline-offset:2px}
.btn.off{opacity:.45;cursor:default}
.input{white-space:nowrap;overflow:hidden;height:var(--control);border-radius:var(--r-md);border:1px solid var(--line-strong);background:var(--ground-overlay);
  color:var(--ink-1);padding:0 var(--s3);font:400 var(--fs-lg)/1 var(--font-sans);display:flex;align-items:center;min-width:0;
  transition:box-shadow var(--dur-fast) var(--ease-out),border-color var(--dur-fast) var(--ease-out)}
.input.ph{color:var(--ink-4)}.input.foc{border-color:var(--afterglow-focus);box-shadow:0 0 0 3px color-mix(in srgb,var(--afterglow-focus) 30%,transparent)}
.input.bad{border-color:var(--ember)}.err{color:var(--ember);font-size:var(--fs-sm);margin-top:var(--s1)}
.lab{font-size:var(--fs-sm);font-weight:500;color:var(--ink-2);margin-bottom:var(--s1)}
.sw{width:34px;height:20px;border-radius:999px;background:var(--line-strong);position:relative;flex:none;transition:background var(--dur-fast) var(--ease-out)}
.sw::after{content:"";position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;
  box-shadow:0 1px 2px rgba(0,0,0,.25);transition:transform var(--dur-fast) var(--ease-out)}
.sw.on{background:var(--afterglow)}.sw.on::after{transform:translateX(14px)}
.cb{width:16px;height:16px;border-radius:var(--r-sm);border:1px solid var(--line-strong);background:var(--ground-overlay);flex:none;
  display:grid;place-items:center;color:#fff;font-size:11px;line-height:1}
.cb.on{background:var(--afterglow);border-color:var(--afterglow)}.rd{border-radius:50%}.rd.on{background:var(--ground-overlay);box-shadow:inset 0 0 0 4px var(--afterglow);border-color:var(--afterglow)}
.slider{position:relative;height:16px;display:flex;align-items:center}.slider .tr{height:4px;border-radius:2px;background:var(--line);width:100%}
.slider .fl{position:absolute;left:0;height:4px;border-radius:2px;background:var(--afterglow)}
.slider .th{position:absolute;width:16px;height:16px;border-radius:50%;background:#fff;border:1px solid var(--line-strong);box-shadow:var(--sh-raised);margin-left:-8px}
.seg{display:inline-flex;padding:2px;border-radius:var(--r-md);background:var(--ground-deep);border:1px solid var(--line-subtle)}
.seg span{padding:4px var(--s3);border-radius:var(--r-sm);font-size:var(--fs-sm);font-weight:500;color:var(--ink-2)}
.seg span.on{background:var(--ground-overlay);color:var(--ink-1);box-shadow:var(--sh-raised)}
.tabs{display:flex;gap:var(--s4);border-bottom:1px solid var(--line-subtle)}.tabs span{padding:var(--s2) 0;font-weight:500;color:var(--ink-3);font-size:var(--fs-lg)}
.tabs span.on{color:var(--ink-1);box-shadow:inset 0 -2px 0 var(--afterglow-line)}
.badge{display:inline-flex;align-items:center;gap:4px;height:20px;padding:0 var(--s2);border-radius:var(--r-sm);font-size:var(--fs-xs);font-weight:500;
  background:var(--afterglow-soft);color:var(--afterglow-text)}
.badge.info{background:var(--starlight-soft);color:var(--starlight)}.badge.ok{background:var(--aurora-soft);color:var(--aurora)}
.badge.warn{background:var(--sunset-soft);color:var(--sunset)}.badge.bad{background:var(--ember-soft);color:var(--ember)}
.badge.note{background:var(--moonlight-soft);color:var(--moonlight)}.badge.plain{background:var(--hover);color:var(--ink-2)}
.dot{width:6px;height:6px;border-radius:50%;background:currentColor;display:inline-block}
.call{border-radius:var(--r-lg);padding:var(--s3) var(--s4);font-size:var(--fs-base);border:1px solid}
.call b{font-weight:600;margin-right:6px}
.call.ok{background:var(--aurora-soft);color:var(--aurora);border-color:color-mix(in srgb,var(--aurora) 35%,transparent)}
.call.warn{background:var(--sunset-soft);color:var(--sunset);border-color:color-mix(in srgb,var(--sunset) 35%,transparent)}
.call.bad{background:var(--ember-soft);color:var(--ember);border-color:color-mix(in srgb,var(--ember) 35%,transparent)}
.call.note{background:var(--moonlight-soft);color:var(--moonlight);border-color:color-mix(in srgb,var(--moonlight) 35%,transparent)}
.card{background:var(--ground-card);border:1px solid var(--line);border-radius:var(--r-lg)}
.raised{background:var(--ground-overlay);border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--sh-raised)}
.floating{background:var(--ground-overlay);border:1px solid var(--line);border-radius:var(--r-md);box-shadow:var(--sh-floating)}
.modal{background:var(--ground-overlay);border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--sh-modal)}
.menu{padding:4px;min-width:180px}.menu div{padding:6px var(--s2);border-radius:var(--r-sm);display:flex;justify-content:space-between;font-size:var(--fs-base)}
.menu div.on{background:var(--hover)}.menu kbd{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--ink-3)}
.menu hr{border:0;border-top:1px solid var(--line-subtle);margin:4px 0}.menu .bad{color:var(--ember)}
.tip{display:inline-block;background:var(--ink-1);color:var(--ground);font-size:var(--fs-sm);padding:4px var(--s2);border-radius:var(--r-sm)}
.prog{height:6px;border-radius:3px;background:var(--hover);overflow:hidden}.prog i{display:block;height:100%;background:var(--starlight);border-radius:3px}
.tbl{width:100%;border-collapse:collapse;font-size:var(--fs-base)}.tbl th{text-align:left;font-weight:500;color:var(--ink-3);font-size:var(--fs-sm);padding:6px var(--s3);border-bottom:1px solid var(--line)}
.tbl td{padding:7px var(--s3);border-bottom:1px solid var(--line-subtle)}.tbl tr.sel td{background:var(--press)}.tbl tr:hover td{background:var(--hover)}
.tbl .num{font-family:var(--font-mono);text-align:right}
.stat .v{font-size:var(--fs-3xl);font-weight:var(--fw-title);letter-spacing:-.01em}.stat .d{font-size:var(--fs-sm)}
.up{color:var(--aurora)}.down{color:var(--ember)}
.ring{outline:2px solid var(--afterglow-focus);outline-offset:2px}
.live{display:inline-flex;align-items:center;gap:6px;color:var(--starlight);font-size:var(--fs-sm);font-weight:500}
.live .dot{animation:pulse 1.6s var(--ease-in-out) infinite}
@keyframes pulse{50%{opacity:.35}}
"""


def bars(vals: list[float], slots: list[str], w: int = 260, h: int = 120) -> str:
    """A small bar chart, in the chart colors ``slots``."""
    n = len(vals)
    bw = w / n * 0.62
    top = max(vals)
    bars = "".join(
        f'<rect x="{i * w / n + (w / n - bw) / 2:.1f}" y="{h - v / top * (h - 8):.1f}" width="{bw:.1f}" '
        f'height="{v / top * (h - 8):.1f}" rx="2" fill="var(--{slots[i % len(slots)]})"/>'
        for i, v in enumerate(vals)
    )
    grid = "".join(
        f'<line x1="0" x2="{w}" y1="{y}" y2="{y}" stroke="var(--line-subtle)"/>'
        for y in (h * 0.25, h * 0.5, h * 0.75)
    )
    return f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" preserveAspectRatio="none">{grid}{bars}<line x1="0" x2="{w}" y1="{h}" y2="{h}" stroke="var(--line)"/></svg>'


def lines(series: list[list[float]], slots: list[str], w: int = 260, h: int = 120) -> str:
    """A small line chart, a color of ``slots`` for each series."""
    top = max(max(s) for s in series)
    low = min(min(s) for s in series)
    out = []
    for s, slot in zip(series, slots, strict=False):
        pts = " ".join(
            f"{i * w / (len(s) - 1):.1f},{h - 6 - (v - low) / (top - low) * (h - 14):.1f}"
            for i, v in enumerate(s)
        )
        out.append(
            f'<polyline points="{pts}" fill="none" stroke="var(--{slot})" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        )
    grid = "".join(
        f'<line x1="0" x2="{w}" y1="{y}" y2="{y}" stroke="var(--line-subtle)"/>'
        for y in (h * 0.25, h * 0.5, h * 0.75)
    )
    return f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" preserveAspectRatio="none">{grid}{"".join(out)}</svg>'
