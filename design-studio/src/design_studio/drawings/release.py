"""The PNGs of a release, each at its size on a checkered ground."""

from __future__ import annotations

from .document import page


__all__ = ["images"]


#: The ones that are shown.
SHOWN = (
    *("nu-square-512.png", "nu-circle-256.png", "nu-full-bleed-256.png", "nu-text-only-256.png"),
    *("nu-square-64.png", "nu-square-32.png", "nu-square-16.png"),
)

IMAGES_CSS = """
.row{display:flex;flex-wrap:wrap;gap:18px;align-items:flex-end}
figure{margin:0;display:flex;flex-direction:column;gap:6px;align-items:center}
.cv{padding:12px;border-radius:8px;background:repeating-conic-gradient(var(--ground-card) 0 25%,var(--ground-hover) 0 50%) 0 0/16px 16px}
figcaption{font:11px var(--font-mono);color:var(--ink-3)}
"""


def images(tokens: dict[str, str], files: list[dict]) -> str:
    """Those of ``files`` that are drawn so far, by the ``url`` of each."""
    urls = {file["name"]: file["url"] for file in files}
    figures = []
    for name in SHOWN:
        if name in urls:
            size = min(160, int(name.removesuffix(".png").rpartition("-")[2]))
            figures.append(
                f'<figure><div class="cv"><img src="{urls[name]}" width="{size}" height="{size}"></div>'
                f"<figcaption>{name}</figcaption></figure>"
            )
    body = "".join(figures) or '<div class="quiet">The PNGs show here as the job draws them.</div>'
    return page(tokens, f'<div class="row">{body}</div>', css=IMAGES_CSS, pad=18)
