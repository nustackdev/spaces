"""What the checks see: every pair of colors as itself, and a proposal before and after."""

from __future__ import annotations

from html import escape

from design_studio.design import checks, color

from .document import KIT, page, scoped, tokens_css


SHEET_CSS = """
.themed{padding:18px 20px}
.sheet{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.pr{border-radius:var(--r-md);padding:9px 11px;display:flex;justify-content:space-between;align-items:center;border:1px solid var(--line-subtle);gap:8px}
.pr .t{font-size:13px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pr .w{font-size:10.5px;opacity:.8}
.pr .r{font-family:var(--font-mono);font-size:12px;flex:none;padding:1px 6px;border-radius:var(--r-sm);background:rgba(127,127,127,.14)}
.pr.fail{outline:2px solid var(--ember);outline-offset:1px}.pr.under{outline:1px dashed var(--sunset);outline-offset:1px}
.head{display:flex;justify-content:space-between;margin-bottom:12px}.head b{font-size:var(--fs-xl);font-weight:var(--fw-title)}
"""


def contrast_sheet(tokens: dict[str, str], mode: str = "auto") -> str:
    """Every pair set as itself, Dusk beside Dawn: a word on its ground, the ratio, a ring when it falls short."""
    rows = checks.run(tokens)["pairs"]

    def side(name: str) -> str:
        cells = []
        fails = 0
        for r in rows:
            ratio = float(r[name])
            low = float(r["min"])
            state = "fail" if ratio < low else ("under" if ratio < float(r["target"]) else "")
            fails += state == "fail"
            cells.append(
                f'<div class="pr {state}" style="background:{r[f"{name}_bg"]};color:{r[f"{name}_fg"]}">'
                f'<div style="min-width:0"><div class="t">{escape(str(r["what"]))}</div><div class="w">{escape(str(r["pair"]))}</div></div>'
                f'<span class="r">{ratio:.2f}</span></div>'
            )
        verdict = "every pair reads" if not fails else f"{fails} under the bar"
        inner = f'<div class="head"><b>{name.title()}</b><span class="quiet">{verdict}</span></div><div class="sheet">{"".join(cells)}</div>'
        return scoped(tokens, name, inner)

    return page(tokens, side("dusk") + side("dawn"), mode=mode, css=SHEET_CSS, pad=0)


PROPOSAL_CSS = """
.diff{display:flex;flex-direction:column;gap:8px}
.dr{display:grid;grid-template-columns:150px 150px 24px 1fr;gap:10px;align-items:center;font-size:12px}
.dr .sw2{display:flex;align-items:center;gap:8px;font-family:var(--font-mono)}.dr .sw2 i{width:28px;height:20px;border-radius:var(--r-sm);border:1px solid var(--line)}
.dr .arrow{color:var(--ink-4);text-align:center}.dr .key{font-family:var(--font-mono);color:var(--ink-2)}
.ab{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:16px}.ab .k{margin-bottom:6px}
.prev{border:1px solid var(--line);border-radius:var(--r-lg);padding:16px;background:var(--ground)}
.prev h3{margin:0 0 6px;font-size:22px;letter-spacing:-.01em;font-weight:var(--fw-title)}.prev h3 span{color:var(--ink-twilight)}
.prev .row{display:flex;gap:8px;margin-top:12px;align-items:center}
.ver{margin-top:14px;display:flex;flex-direction:column;gap:6px}
"""


def proposal(tokens: dict[str, str], prop: dict, mode: str = "auto") -> str:
    """A teammate's proposal: what it changes, before and after, and what the checks say about it."""
    changes = prop["changes"]
    after = {**tokens, **changes}
    diff = []
    for k, v in changes.items():
        old = tokens[k]
        if color.is_hex(old) and color.is_hex(v):
            a, b = (
                f'<span class="sw2"><i style="background:{old}"></i>{old}</span>',
                f'<span class="sw2"><i style="background:{v}"></i>{v}</span>',
            )
        else:
            a, b = (
                f'<span class="sw2">{escape(old)}</span>',
                f'<span class="sw2">{escape(v)}</span>',
            )
        diff.append(
            f'<div class="dr"><span class="key">{escape(k)}</span>{a}<span class="arrow">&#8594;</span>{b}</div>'
        )
    before_rows = {r["key"]: r for r in checks.run(tokens)["pairs"] + checks.run(tokens)["rules"]}
    after_res = checks.run(after)
    notes = []
    for r in after_res["pairs"] + after_res["rules"]:
        was = before_rows.get(r["key"], {}).get("verdict")
        if r["verdict"] != was:
            cls = {"pass": "ok", "under target": "warn", "fail": "bad"}[str(r["verdict"])]
            where = (
                f"{r.get('dusk', '')} / {r.get('dawn', '')}"
                if "dusk" in r
                else str(r.get("seen", ""))
            )
            notes.append(
                f'<div class="call {cls}"><b>{escape(str(r["verdict"]).title())}.</b>{escape(str(r.get("pair", r["key"])))}, now {escape(where)}</div>'
            )
    if not notes:
        notes.append('<div class="call ok"><b>Clean.</b>Every check stays where it was.</div>')

    def preview(side: str, label: str) -> str:
        return (
            f'<div class="{side}"><div class="k">{label}</div>'
            '<div class="prev"><h3>One system, <span>every surface.</span></h3>'
            '<div class="quiet">Tokens drawn into the kit, live.</div>'
            '<div class="row"><button class="btn primary sm">Accept</button><button class="btn secondary sm">Later</button>'
            '<span class="badge">draft</span><span class="badge info">live</span><span class="sw on"></span></div></div></div>'
        )

    body = (
        f'<div class="diff">{"".join(diff)}</div>'
        f'<div class="ab">{preview("now", "now")}{preview("then", "with the proposal")}</div>'
        f'<div class="ver">{"".join(notes)}</div>'
    )
    css = KIT + PROPOSAL_CSS + tokens_css(after, mode, on=".then")
    return page(tokens, body, mode=mode, css=css, pad=18)
