"""The mark: every asset at every size."""

from __future__ import annotations

from design_studio.design import logo

from .document import lockup, mark, page, scoped


ASSETS_CSS = """
.ground{padding:26px 26px 20px}.label{font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);margin-bottom:16px}
.row{display:flex;flex-wrap:wrap;align-items:flex-end;gap:26px}.ladder{margin-top:26px;gap:20px}
figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:8px}figcaption{font-size:11px;color:var(--ink-3)}
.lock{margin-top:24px;display:flex;align-items:center;gap:40px}
"""


def assets(tokens: dict[str, str], mode: str = "auto") -> str:
    """Every asset large on both grounds, the square down the size ladder, the lockup."""

    def ground(name: str) -> str:
        big = "".join(
            f"<figure>{mark(tokens, n, 150)}<figcaption>{n}</figcaption></figure>"
            for n in logo.ASSETS
        )
        ladder = "".join(
            f"<figure>{mark(tokens, 'square', s, small=s <= logo.SMALL)}<figcaption>{s}</figcaption></figure>"
            for s in (16, 24, 32, 48, 64, 96, 128)
        )
        inner = (
            f'<div class="ground"><div class="label">on {name}</div><div class="row">{big}</div>'
            f'<div class="row ladder">{ladder}</div><div class="lock">{lockup(tokens, 40, uid=name)}</div></div>'
        )
        return scoped(tokens, name, inner)

    return page(
        tokens, ground("dusk") + ground("dawn"), mode=mode, css=ASSETS_CSS, pad=0, glyph=True
    )
