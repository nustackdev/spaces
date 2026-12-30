"""The whole system in one frame."""

from __future__ import annotations

from html import escape

from design_studio.design.tokens import theme

from .document import KIT, lockup, mark, page


OVERVIEW_CSS = """
.gl{display:grid;grid-template-columns:1.05fr 1fr 1fr;gap:0;border-radius:var(--r-xl);overflow:hidden;border:1px solid var(--line)}
.gl>div{padding:22px 24px;min-height:228px}.gl .k{margin-bottom:10px}
.markcell{display:flex;flex-direction:column;justify-content:space-between}
.strip{display:flex;height:34px;border-radius:var(--r-md);overflow:hidden;margin-bottom:8px}.strip i{flex:1}
.aa{font-size:46px;font-weight:var(--fw-title);letter-spacing:var(--tr-display);line-height:1}.aa span{color:var(--ink-twilight)}
.mini{display:flex;gap:8px;align-items:center;margin-top:14px;flex-wrap:wrap}
"""


def overview(tokens: dict[str, str], mode: str = "auto") -> str:
    """The system in one frame: the mark, the sky and its lights, the voice, the controls."""
    d, n = theme(tokens, "dusk"), theme(tokens, "dawn")
    sky = "".join(
        f'<i style="background:{d[t]}"></i>'
        for t in (
            "ground-deep",
            "ground",
            "ground-raised",
            "ground-card",
            "ground-overlay",
            "line-strong",
            "ink-3",
            "ink-1",
        )
    )
    day = "".join(
        f'<i style="background:{n[t]}"></i>'
        for t in (
            "ink-1",
            "ink-3",
            "line-strong",
            "line",
            "ground-hover",
            "ground-deep",
            "ground",
            "ground-card",
        )
    )
    lights = "".join(
        f'<i style="background:{d[t]}"></i>'
        for t in (
            "afterglow",
            "afterglow-text",
            "starlight",
            "aurora",
            "sunset",
            "ember",
            "moonlight",
        )
    )
    body = f"""
<div class="gl">
 <div class="markcell" style="background:var(--ground-card)"><div class="k">the mark</div>
  <div style="display:flex;gap:18px;align-items:center">{mark(tokens, "square", 104)}{mark(tokens, "circle", 64, uid="c")}{mark(tokens, "text-only", 52, uid="t")}</div>
  {lockup(tokens, 30)}</div>
 <div><div class="k">the sky and its lights</div><div class="strip">{sky}</div><div class="strip">{day}</div><div class="strip">{lights}</div></div>
 <div style="background:var(--ground-card)"><div class="k">the voice</div><div class="aa">Aa <span>Gg</span></div>
  <div class="quiet" style="margin-top:6px">{escape(tokens["type.sans"])} for words, <code>{escape(tokens["type.mono"])}</code> for code</div>
  <div class="mini"><button class="btn primary sm">Accept</button><button class="btn secondary sm">Decline</button><span class="badge ok">passing</span><span class="sw on"></span></div></div>
</div>"""
    return page(tokens, body, mode=mode, css=KIT + OVERVIEW_CSS, pad=0, glyph=True)
