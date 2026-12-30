"""The tokens at work: a site, an app, a social card and a README header."""

from __future__ import annotations

from design_studio.design.tokens import theme

from .components import GALLERY_CSS
from .document import KIT, bars, lines, lockup, mark, page, scoped


HERO_CSS = """
header{display:flex;justify-content:space-between;align-items:center;padding:16px 32px;border-bottom:1px solid var(--line-subtle)}
nav{display:flex;gap:24px;font-size:var(--fs-lg);color:var(--ink-2);align-items:center}nav .gh{color:var(--ink-1)}
main{max-width:920px;margin:0 auto;padding:58px 32px 0;text-align:center}
.eyebrow{display:inline-flex;gap:8px;align-items:center;font-size:var(--fs-sm);font-weight:500;color:var(--ink-2);
  border:1px solid var(--line);border-radius:999px;padding:4px 12px 4px 6px;background:var(--ground-card)}
.eyebrow .badge{height:18px}
h1{font-size:var(--fs-hero);line-height:1.04;letter-spacing:var(--tr-display);margin:20px auto 18px;max-width:780px;font-weight:var(--fw-title)}
h1 span{color:var(--ink-twilight)}
.lede{color:var(--ink-2);font-size:var(--fs-xl);max-width:560px;margin:0 auto;line-height:1.55}
.actions{display:flex;gap:12px;justify-content:center;margin-top:28px}.actions .btn{height:40px;padding:0 18px}
.cmd{font-family:var(--font-mono);font-size:var(--fs-base)}
.win{margin:52px auto 0;border-radius:var(--r-xl) var(--r-xl) 0 0;background:var(--ground-raised);border:1px solid var(--line);border-bottom:0;
  box-shadow:var(--sh-modal);text-align:left;overflow:hidden;display:grid;grid-template-columns:170px 1fr;height:220px}
.win aside{background:var(--ground-deep);border-right:1px solid var(--line-subtle);padding:12px 8px}
.win aside div{height:22px;border-radius:var(--r-sm);display:flex;align-items:center;padding:0 8px;font-size:12px;color:var(--ink-2)}
.win aside .on{background:var(--press);color:var(--ink-1)}
.doc{padding:18px 22px}.doc h2{margin:0 0 12px;font-size:var(--fs-2xl);font-weight:var(--fw-title)}
.cells{display:grid;grid-template-columns:1.2fr 1fr;gap:12px}.cellm{border:1px solid var(--line);border-radius:var(--r-lg);background:var(--ground-card);padding:10px 12px;height:116px}
"""


def hero(tokens: dict[str, str], mode: str = "auto") -> str:
    """The nustack.dev landing's first screen, drawn from the tokens."""
    body = f"""
<header>{lockup(tokens, 26)}<nav><a>nuspace</a><a>docs</a><a>blog</a><a class="gh">GitHub</a>
<button class="btn primary sm">Get started</button></nav></header>
<main>
 <span class="eyebrow"><span class="badge info">new</span>nuspace 0.10: pages, blocks and jobs, live together</span>
 <h1>Computational space <span>for everything you work with.</span></h1>
 <p class="lede">Notes, data, tools and agents as connected cells: living programs that hold data, logic and look in one form.</p>
 <div class="actions"><button class="btn primary">Get started</button><button class="btn secondary cmd">pip install nuspace</button></div>
 <div class="win"><aside><div class="on">&#9670; Design</div><div>&#9671; Tokens</div><div>&#9671; Components</div><div>&#9671; Mocks</div><div>&#9671; Releases</div></aside>
 <div class="doc"><h2>Design</h2><div class="cells">
  <div class="cellm"><div class="k">checks</div><div style="margin-top:8px">{bars([7, 9, 8, 12, 11, 14, 15, 13], ["chart-1"], h=70)}</div></div>
  <div class="cellm"><div class="k">live</div><div class="live" style="margin-top:10px"><i class="dot"></i>3 proposals arrived</div>
   <div class="prog" style="margin-top:14px"><i style="width:72%"></i></div><div class="quiet" style="font-size:11px;margin-top:6px">exporting v1.5.0</div></div>
 </div></div></div>
</main>"""
    return page(tokens, body, mode=mode, css=KIT + HERO_CSS, pad=0, glyph=True)


APP_CSS = """
.app{display:grid;grid-template-columns:220px 1fr;height:470px;border:1px solid var(--line);border-radius:var(--r-xl);overflow:hidden}
.sb{background:var(--ground-deep);border-right:1px solid var(--line-subtle);padding:12px 8px;display:flex;flex-direction:column;gap:2px}
.brand{display:flex;align-items:center;gap:8px;font-weight:600;font-size:12px;letter-spacing:.08em;padding:4px 8px 12px}.brand b{color:var(--afterglow-text)}
.search{height:28px;border-radius:var(--r-md);background:var(--hover);display:flex;align-items:center;justify-content:space-between;padding:0 8px;color:var(--ink-3);font-size:12px;margin-bottom:8px}
.it{height:28px;border-radius:var(--r-md);display:flex;align-items:center;gap:8px;padding:0 8px;color:var(--ink-2);font-size:var(--fs-base)}
.it.on{background:var(--press);color:var(--ink-1);font-weight:500}.it.sub{padding-left:26px}
.it i{width:14px;height:14px;border-radius:4px;background:var(--line-strong);display:inline-block}.it.on i{background:var(--afterglow-text)}
.main{background:var(--ground-raised);display:flex;flex-direction:column}
.top{height:38px;border-bottom:1px solid var(--line-subtle);display:flex;align-items:center;justify-content:space-between;padding:0 16px;font-size:12px;color:var(--ink-3)}
.pagebody{padding:20px 28px;overflow:hidden}.pagebody h1{margin:0 0 4px;font-size:var(--fs-3xl);font-weight:var(--fw-title);letter-spacing:-.01em}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:16px 0}
.cellbox{border:1px solid var(--line);border-radius:var(--r-lg);background:var(--ground-card);padding:12px 14px}
.split{display:grid;grid-template-columns:1.3fr 1fr;gap:10px}
"""


def app(tokens: dict[str, str], mode: str = "auto") -> str:
    """A nuspace screen: sidebar on ground-deep, the page on ground-raised, blocks in the kit."""
    stats = "".join(
        f'<div class="cellbox stat"><div class="k">{k}</div><div class="v" style="font-size:var(--fs-2xl)">{v}</div><div class="d {c}">{d}</div></div>'
        for k, v, d, c in (
            ("runs", "128", "+12 today", "up"),
            ("best test", "99.1%", "run 37", "quiet"),
            ("models", "41", "2 training", "quiet"),
            ("failed", "3", "-2 this week", "up"),
        )
    )
    rows = "".join(
        f'<tr{" class=sel" if i == 0 else ""}><td>{n}</td><td><span class="badge {b}">{s}</span></td><td class="num">{a}</td></tr>'
        for i, (n, b, s, a) in enumerate(
            (
                ("adam-0.001", "info", "training", "98.7"),
                ("sweep-b", "ok", "done", "99.1"),
                ("sgd-wide", "ok", "done", "97.9"),
                ("tiny-8ch", "bad", "stopped", "91.2"),
            )
        )
    )
    body = f"""
<div class="app"><div class="sb"><div class="brand">{mark(tokens, "square", 18, small=True)}<span><b>NU</b>SPACE</span></div>
<div class="search">Search<span class="kb">Ctrl K</span></div>
<div class="it"><i></i>Home</div><div class="it on"><i></i>MNIST</div><div class="it sub"><i></i>Launch</div><div class="it sub"><i></i>Compare</div>
<div class="it"><i></i>Design</div><div class="it"><i></i>Movies</div><div class="it"><i></i>Agents</div></div>
<div class="main"><div class="top"><span>MNIST</span><span class="live"><i class="dot"></i>2 runs live</span></div>
<div class="pagebody"><h1>MNIST</h1><div class="quiet">A small CNN learns to read digits, every run tracked live.</div>
<div class="grid">{stats}</div>
<div class="split"><div class="cellbox" style="padding:4px 0"><table class="tbl"><tr><th>run</th><th>status</th><th class="num">test %</th></tr>{rows}</table></div>
<div class="cellbox"><div class="k" style="margin-bottom:8px">test accuracy</div>{lines([[60, 82, 90, 94, 96, 97.2, 98, 98.7], [55, 78, 88, 93, 95.5, 97.5, 98.6, 99.1], [40, 61, 74, 82, 87, 89, 90.4, 91.2]], ["chart-1", "chart-2", "chart-3"], h=118)}</div></div>
</div></div></div>"""
    return page(tokens, body, mode=mode, css=KIT + GALLERY_CSS + APP_CSS, pad=14, glyph=True)


SOCIAL_CSS = """
.og{width:1200px;height:630px;transform-origin:top left;position:relative;overflow:hidden;background:var(--ground);border-radius:16px;border:1px solid var(--line-subtle)}
.og .dots{position:absolute;inset:0;background-image:radial-gradient(var(--line) 1.4px,transparent 1.4px);background-size:28px 28px;opacity:.7;
  -webkit-mask-image:linear-gradient(115deg,transparent 30%,#000 75%)}
.og .in{position:absolute;left:84px;top:84px;right:84px;bottom:84px;display:flex;flex-direction:column;justify-content:space-between}
.og h2{font-size:76px;line-height:1.02;letter-spacing:-.025em;margin:0;font-weight:var(--fw-title);max-width:880px}.og h2 span{color:var(--ink-twilight)}
.og .foot{display:flex;justify-content:space-between;align-items:flex-end;font-size:24px;color:var(--ink-2)}
.og .url{font-family:var(--font-mono);font-size:22px;color:var(--ink-3)}
.og .tag{position:absolute;right:84px;top:84px}
.scale{zoom:.34}.pair{display:grid;grid-template-columns:repeat(2,max-content);gap:16px;justify-content:center}
"""


def social(tokens: dict[str, str], mode: str = "auto") -> str:
    """The 1200x630 card, Dusk and Dawn, shown at half size."""

    def card(name: str) -> str:
        inner = (
            f'<div class="og"><div class="dots"></div><div class="tag">{mark(tokens, "square", 120, uid="og" + name)}</div>'
            f'<div class="in"><div>{lockup(tokens, 44, uid="ogl" + name)}</div>'
            "<h2>A space that runs <span>everything you work with.</span></h2>"
            '<div class="foot"><span>Notes, data, tools and agents as live cells.</span><span class="url">nustack.dev</span></div></div></div>'
        )
        return f'<div class="scale">{scoped(tokens, name, inner, "og-wrap")}</div>'

    css = SOCIAL_CSS + ".og-wrap{background:transparent!important}"
    return page(
        tokens,
        f'<div class="pair">{card("dusk")}{card("dawn")}</div>',
        mode=mode,
        css=css,
        pad=16,
        glyph=True,
    )


README_CSS = """
.rm{border-radius:var(--r-xl);border:1px solid var(--line);overflow:hidden;margin-bottom:14px}
.rm .ban{height:150px;display:flex;align-items:center;justify-content:space-between;padding:0 40px;position:relative;
  background:linear-gradient(90deg,var(--ground) 40%,color-mix(in srgb,var(--afterglow) 16%,var(--ground)))}
.rm .tl{font-size:var(--fs-xl);color:var(--ink-2);margin-top:8px}
.rm .shields{display:flex;gap:6px;padding:12px 40px;border-top:1px solid var(--line-subtle);background:var(--ground-raised)}
.sh{display:inline-flex;font:500 11px/20px var(--font-sans);border-radius:var(--r-sm);overflow:hidden}.sh span{padding:0 7px;background:var(--line-strong);color:var(--ink-1)}
.sh b{padding:0 7px;font-weight:500;color:#fff}
"""


def readme(tokens: dict[str, str], mode: str = "auto") -> str:
    """The README header, both themes, as GitHub shows one or the other."""

    def ban(name: str) -> str:
        th = theme(tokens, name)
        shields = "".join(
            f'<span class="sh"><span>{a}</span><b style="background:{c}">{b}</b></span>'
            for a, b, c in (
                ("pypi", "v0.10.0", th["afterglow"]),
                ("python", "3.10+", th["starlight-soft"] if name == "dusk" else th["starlight"]),
                ("license", "Apache-2.0", th["aurora"] if name == "dawn" else "#1f613c"),
                ("discord", "join", th["chart-7"]),
            )
        )
        inner = (
            f'<div class="rm"><div class="ban"><div>{lockup(tokens, 46, uid="rm" + name)}<div class="tl">Computational space for everything you work with.</div></div>'
            f'{mark(tokens, "square", 92, uid="rq" + name)}</div><div class="shields">{shields}</div></div>'
        )
        return scoped(tokens, name, inner, "rmw")

    return page(
        tokens,
        ban("dusk") + ban("dawn"),
        mode=mode,
        css=README_CSS + ".rmw{padding:0;background:transparent!important}",
        pad=16,
        glyph=True,
    )
