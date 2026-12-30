"""The controls of a kit, in families."""

from __future__ import annotations

from design_studio.design import checks
from design_studio.design.files import plan
from design_studio.design.tokens import THEMES

from .document import KIT, bars, lines, page


#: Families of the gallery, in order.
FAMILIES = ("actions", "inputs", "navigation", "feedback", "data", "surfaces")


def _family(name: str, tokens: dict[str, str]) -> str:
    if name == "actions":
        return """
<div class="row"><button class="btn primary">Run block</button><button class="btn secondary">Duplicate</button>
<button class="btn ghost">Cancel</button><button class="btn danger">Delete page</button></div>
<div class="row"><button class="btn primary hov">Hover</button><button class="btn primary prs">Pressed</button>
<button class="btn primary foc">Focused</button><button class="btn primary off">Disabled</button></div>
<div class="row"><button class="btn secondary sm">Small</button><button class="btn ghost sm">&#8943; More</button>
<button class="btn secondary icon" aria-label="add">+</button><button class="btn ghost icon" aria-label="close">&#215;</button></div>"""
    if name == "inputs":
        return """
<div class="cols">
 <div><div class="lab">Page name</div><div class="input">Quarterly review</div></div>
 <div><div class="lab">Search</div><div class="input ph">Find a page, a block, a token</div></div>
 <div><div class="lab">Endpoint</div><div class="input foc">api.helio-labs.dev/v2</div></div>
 <div><div class="lab">Batch size</div><div class="input bad">-12</div><div class="err">Must be 1 or more.</div></div>
</div>
<div class="row" style="gap:28px">
 <label class="row tight"><span class="sw on"></span>Live sync</label><label class="row tight"><span class="sw"></span>Compact</label>
 <label class="row tight"><span class="cb on">&#10003;</span>Pinned</label><label class="row tight"><span class="cb"></span>Archived</label>
 <label class="row tight"><span class="cb rd on"></span>Dusk</label><label class="row tight"><span class="cb rd"></span>Dawn</label>
</div>
<div class="row" style="gap:28px"><div style="flex:1"><div class="lab">Learning rate</div><div class="slider"><div class="tr"></div>
<div class="fl" style="width:38%"></div><div class="th" style="left:38%"></div></div></div>
<div><div class="lab">View</div><div class="seg"><span>List</span><span class="on">Board</span><span>Timeline</span></div></div></div>"""
    if name == "navigation":
        return """
<div class="tabs"><span class="on">Overview</span><span>Runs</span><span>Checkpoints</span><span>Settings</span></div>
<div class="cols" style="grid-template-columns:200px 1fr;gap:20px">
 <div class="side"><div class="si on">&#9670; Design</div><div class="si">&#9671; Tokens</div><div class="si sub">Color</div><div class="si sub">Type</div><div class="si">&#9671; Components</div><div class="si">&#9671; Mocks</div></div>
 <div><div class="crumbs">Design <span>/</span> Tokens <span>/</span> <b>Color</b></div>
 <div class="row" style="margin-top:16px"><span class="pg">&#8249;</span><span class="pg on">1</span><span class="pg">2</span><span class="pg">3</span><span class="pg">&#8250;</span></div>
 <div class="row" style="margin-top:14px"><span class="kbdl">Search</span><kbd class="kb">Ctrl</kbd><kbd class="kb">K</kbd></div></div>
</div>"""
    if name == "feedback":
        return """
<div class="row"><span class="badge">Draft</span><span class="badge info">Live</span><span class="badge ok"><i class="dot"></i>Passing</span>
<span class="badge warn">Under target</span><span class="badge bad">Failing</span><span class="badge note">Note</span><span class="badge plain">v1.4.0</span></div>
<div class="stack">
<div class="call ok"><b>Release cut.</b>Thirty files written, every check passing.</div>
<div class="call warn"><b>Careful.</b>ink-3 on ground-deep sits at 4.6, just over the bar.</div>
<div class="call bad"><b>Fails.</b>White on the new Afterglow reads 3.9, under 4.5.</div>
<div class="call note"><b>Note.</b>Chart slots are their own set: a blue in a chart is not Starlight.</div></div>
<div class="row" style="gap:20px;align-items:center"><div style="flex:1"><div class="lab">Exporting assets</div><div class="prog"><i style="width:64%"></i></div></div>
<span class="tip">Copied to clipboard</span><span class="live"><i class="dot"></i>Syncing</span></div>"""
    if name == "data":
        summ = checks.summary(tokens)
        ratios = sorted(float(r[t]) for r in checks.run(tokens)["pairs"] for t in THEMES)
        files = len(plan())
        rows = (
            ("tokens", "78", "+4", "up"),
            ("contrast pairs", "52", "0", ""),
            ("components", "31", "+2", "up"),
            ("open proposals", "3", "-1", "down"),
        )
        body = "".join(
            f'<tr{" class=sel" if i == 1 else ""}><td>{a}</td><td class="num">{b}</td><td class="num {c3}">{c}</td></tr>'
            for i, (a, b, c, c3) in enumerate(rows)
        )
        return f"""
<div class="cols" style="grid-template-columns:repeat(3,1fr)">
 <div class="card stat" style="padding:14px 16px"><div class="k">Checks passing</div><div class="v">{summ["pass"] + summ["under"]} / {summ["total"]}</div><div class="d {"down" if summ["fail"] else "up"}">{summ["fail"]} failing</div></div>
 <div class="card stat" style="padding:14px 16px"><div class="k">Median contrast</div><div class="v">{ratios[len(ratios) // 2]:.1f}</div><div class="d quiet">dusk and dawn</div></div>
 <div class="card stat" style="padding:14px 16px"><div class="k">Assets per release</div><div class="v">{files}</div><div class="d quiet">svg, png, ico, css</div></div>
</div>
<div class="cols" style="grid-template-columns:1.1fr 1fr 1fr">
 <div class="card" style="padding:4px 0"><table class="tbl"><tr><th>what</th><th class="num">count</th><th class="num">change</th></tr>{body}</table></div>
 <div class="card" style="padding:14px"><div class="k" style="margin-bottom:8px">Blocks run per day</div>{bars([12, 18, 15, 24, 31, 27, 36], ["chart-1"])}</div>
 <div class="card" style="padding:14px"><div class="k" style="margin-bottom:8px">Three series, in slot order</div>
 {lines([[3, 4, 3.6, 5, 5.4, 6.2, 7], [2, 2.6, 3.1, 2.8, 3.6, 4.1, 4.6], [1, 1.4, 1.2, 2.2, 2.0, 2.6, 3.4]], ["chart-1", "chart-2", "chart-3"])}</div>
</div>"""
    return """
<div class="cols" style="grid-template-columns:repeat(4,1fr);align-items:start">
 <div class="card" style="padding:14px"><div class="k">0 flat</div><div class="muted" style="margin-top:6px">Cards and panels in a document.</div></div>
 <div class="raised" style="padding:14px"><div class="k">1 raised</div><div class="muted" style="margin-top:6px">Elevated cards, a thumb.</div></div>
 <div class="floating menu"><div class="on">Open beside <kbd>Ctrl Enter</kbd></div><div>Rename <kbd>F2</kbd></div><div>Duplicate</div><hr><div class="bad">Delete</div></div>
 <div class="scrimbox"><div class="modal" style="padding:16px"><div style="font-weight:var(--fw-title)">Delete this page?</div>
 <div class="muted" style="margin:6px 0 14px;font-size:var(--fs-sm)">Its blocks go with it.</div>
 <div class="row" style="justify-content:flex-end"><button class="btn ghost sm">Cancel</button><button class="btn danger sm">Delete</button></div></div></div>
</div>"""


GALLERY_CSS = """
.fam{display:grid;grid-template-columns:120px 1fr;gap:20px;padding:18px 0;border-top:1px solid var(--line-subtle)}
.fam:first-child{border-top:0;padding-top:4px}.fam h3{margin:6px 0 0;font-size:var(--fs-sm);font-weight:600;color:var(--ink-2);text-transform:capitalize}
.body{display:flex;flex-direction:column;gap:14px;min-width:0}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}.row.tight{gap:8px;flex-wrap:nowrap;font-size:var(--fs-base)}
.cols{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.stack{display:flex;flex-direction:column;gap:8px}
.side{background:var(--ground-deep);border-radius:var(--r-lg);padding:6px;border:1px solid var(--line-subtle)}
.si{padding:5px 8px;border-radius:var(--r-sm);color:var(--ink-2);font-size:var(--fs-base)}.si.on{background:var(--press);color:var(--ink-1);font-weight:500}.si.sub{padding-left:26px;color:var(--ink-3)}
.crumbs{color:var(--ink-3);font-size:var(--fs-base)}.crumbs span{margin:0 6px;color:var(--ink-4)}.crumbs b{color:var(--ink-1);font-weight:500}
.pg{min-width:28px;height:28px;border-radius:var(--r-md);display:grid;place-items:center;color:var(--ink-2);font-size:var(--fs-sm)}.pg.on{background:var(--press);color:var(--ink-1);font-weight:500}
.kb{font-family:var(--font-mono);font-size:var(--fs-xs);border:1px solid var(--line);border-bottom-width:2px;border-radius:var(--r-sm);padding:1px 6px;color:var(--ink-2);background:var(--ground-card)}
.kbdl{color:var(--ink-3);font-size:var(--fs-sm);margin-right:2px}
.scrimbox{background:color-mix(in srgb,var(--ground-deep) 70%,transparent);border-radius:var(--r-lg);padding:14px;border:1px dashed var(--line)}
"""


def gallery(
    tokens: dict[str, str], families: tuple[str, ...] = FAMILIES, mode: str = "auto"
) -> str:
    """The kit's controls in families, drawn from the tokens."""
    body = "".join(
        f'<section class="fam"><h3>{f}</h3><div class="body">{_family(f, tokens)}</div></section>'
        for f in FAMILIES
    )
    return page(tokens, body, mode=mode, css=KIT + GALLERY_CSS, pad=22)
