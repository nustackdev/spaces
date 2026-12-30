"""Pictures: svg for cards and sliders, a canvas you can move in for the large views, png for diffraction."""

from __future__ import annotations

import base64
import json
import math
import struct
import zlib
from urllib.parse import quote

import numpy as np

from .patch import Patch, spread

# Glaze colours: lapis, saffron, turquoise, brick, ivory, aubergine, sage, rose, slate, ochre, sea, plum.
GLAZE = ["#3c6cb4", "#e5a83b", "#3fa79d", "#c9593f", "#eadfc8", "#7b5591", "#8fae6b", "#dc8f93", "#7f8ea0", "#b27a35", "#6fb7d6", "#a34a6b"]
GROUT = "#12151c"
WRONG = "#ff3b5c"


def glaze(i: int) -> str:
    return GLAZE[int(i) % len(GLAZE)]


def hue(turn: float) -> str:
    """A direction as a colour, even in lightness (OKLCH to sRGB)."""
    L, C, h = 0.72, 0.115, 2 * math.pi * turn
    a, b = C * math.cos(h), C * math.sin(h)
    l, m, s = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    f = lambda x: 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(255 * min(1, max(0, f(max(0, x))))):02x}" for x in rgb)


def uri(svg: str) -> str:
    return "data:image/svg+xml," + quote(svg, safe=" =:/,;()#'<>".replace("#", "").replace("<", "").replace(">", ""))


def _d(z) -> str:
    return "M" + "L".join(f"{p.real:.2f} {p.imag:.2f}" for p in z) + "Z"


def colours(patch: Patch, by: str) -> np.ndarray:
    """A colour for each tile."""
    if by == "direction":
        turn = np.round((np.angle(patch.u) / (2 * math.pi)) % 1, 5) % 1
        vals, at = np.unique(turn, return_inverse=True)
        return np.array([hue(v) for v in vals])[at]
    if by == "hand":
        return np.where(patch.f, GLAZE[3], GLAZE[0])
    if by == "piece" and patch.group is not None:
        return np.array([glaze(g) for g in patch.group])
    return np.array([glaze(patch.kinds[k].color) for k in patch.t])


def window(patch: Patch, zoom: float = 1.0, aspect: float = 1.0):
    """The box (x, y, w, h) to look through: the largest one the patch fills, or all of it when zoom is 0."""
    pts = np.concatenate([z.ravel() for _, _, z in patch.corners()])
    x0, x1, y0, y1 = pts.real.min(), pts.real.max(), pts.imag.min(), pts.imag.max()
    if not zoom:
        w, h = x1 - x0, y1 - y0
        w, h = max(w, h * aspect) * 1.04, max(h, w / aspect) * 1.04
        return (x0 + x1 - w) / 2, (y0 + y1 - h) / 2, w, h
    c, half = middle(patch)
    w = 2 * half / math.sqrt(1 + 1 / aspect**2) / zoom
    return c.real - w / 2, c.imag - w / aspect / 2, w, w / aspect


def middle(patch: Patch):
    """The centre and radius of a large disc inside the patch."""
    import shapely

    polys = []
    for _, _, z in patch.corners():
        polys += list(shapely.polygons(np.stack([z.real, z.imag], -1)))
    size = math.sqrt(sum(p.area for p in polys))
    whole = shapely.union_all(polys, grid_size=size * 1e-6).buffer(size * 1e-4)
    if whole.geom_type != "Polygon":
        whole = max(whole.geoms, key=lambda g: g.area)
    c = shapely.maximum_inscribed_circle(whole, tolerance=size * 0.01)
    (x, y), (a, b) = c.coords
    return complex(x, y), math.hypot(a - x, b - y)


def svg(patch: Patch, by: str = "kind", px: int = 480, aspect: float = 1.0, zoom: float = 1.0, line: float = 1.0, box=None, over: str = "") -> str:
    """The patch through a window, as svg text. y points up."""
    if not len(patch):
        return blank(patch.note, px, aspect)
    x, y, w, h = box or window(patch, zoom, aspect)
    s = px / w
    col = colours(patch, by)
    fills: dict[str, list] = {}
    strokes = []
    for k, at, z in patch.corners():
        near = (z.real.max(1) > x) & (z.real.min(1) < x + w) & (z.imag.max(1) > y) & (z.imag.min(1) < y + h)
        at, z = at[near], z[near]
        q = (z.real - x) * s + 1j * (y + h - z.imag) * s
        kind = patch.kinds[k]
        if kind.parts:
            for pts, c in kind.parts:
                qq = spread(pts, patch.u[at], patch.f[at], patch.p[at])
                qq = (qq.real - x) * s + 1j * (y + h - qq.imag) * s
                fills.setdefault(glaze(c), []).extend(_d(r) for r in qq)
        else:
            for r, i in zip(q, at):
                fills.setdefault(col[i], []).append(_d(r))
        if kind.seams:
            n = z.shape[1]
            for r in q:
                strokes += [f"M{r[c].real:.2f} {r[c].imag:.2f}L{r[(c + 1) % n].real:.2f} {r[(c + 1) % n].imag:.2f}" for c in range(n) if c not in kind.seams]
        else:
            strokes += [_d(r) for r in q]
    typical = math.sqrt(patch.kinds[0].pts.size and abs(area(patch.kinds[0].pts))) * s
    lw = max(0.5, min(2.4, typical * 0.055)) * line
    body = "".join(f'<path fill="{c}" stroke="{c}" stroke-width=".6" d="{"".join(d)}"/>' for c, d in fills.items())
    body += f'<path fill="none" stroke="{GROUT}" stroke-width="{lw:.2f}" stroke-linejoin="round" stroke-linecap="round" d="{"".join(strokes)}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px / aspect:.0f}" viewBox="0 0 {px} {px / aspect:.1f}">{body}{over}</svg>'


def area(z) -> float:
    return float((np.conj(z) * np.roll(z, -1)).imag.sum() / 2)


def blank(said: str, px=480, aspect=1.0) -> str:
    from html import escape

    words, lines = (said or "Nothing to draw").split(), [""]
    for w in words:
        if len(lines[-1]) + len(w) > px / 9:
            lines.append("")
        lines[-1] += " " + w
    h = px / aspect
    text = "".join(f'<text x="{px / 2}" y="{h / 2 + 20 * (i - len(lines) / 2 + .5):.0f}">{escape(t.strip())}</text>' for i, t in enumerate(lines))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{h:.0f}" viewBox="0 0 {px} {h:.0f}"><g font-family="Inter,system-ui,sans-serif" font-size="14" text-anchor="middle" fill="#8b93a1">{text}</g></svg>'


# --- Rules and stars --------------------------------------------------------------------------------


def _label(z, text, px, size=None, dark="#12151c"):
    c = z.mean()
    return f'<text x="{c.real:.1f}" y="{c.imag:.1f}" font-size="{size or 13}" text-anchor="middle" dominant-baseline="central" font-family="Inter,system-ui,sans-serif" font-weight="600" fill="{dark}" stroke="#fff" stroke-opacity=".55" stroke-width="2.5" paint-order="stroke">{text}</text>'


def rule(d, tile: str, chosen: int = 0, px: int = 420, aspect: float = 1.35, numbers: bool = True, kids=None) -> str:
    """One rule: the pieces numbered inside the inflated outline, what is wrong with it in red."""
    from .dissect import fault, image
    from .lang import _unit

    kids = d.rules.get(tile, []) if kids is None else kids
    goal = complex(d.inflate) * d.tiles[tile].pts
    names = list(d.tiles)
    foot = [image(d.tiles[k.tile].pts, _unit(k.turn), k.flip, k.at) for k in kids]
    allp = np.concatenate([goal, *foot])
    x0, x1, y0, y1 = allp.real.min(), allp.real.max(), allp.imag.min(), allp.imag.max()
    pad = 16
    h = px / aspect
    s = min((px - 2 * pad) / max(x1 - x0, 1e-9), (h - 2 * pad) / max(y1 - y0, 1e-9))
    ox, oy = (px - s * (x1 - x0)) / 2, (h - s * (y1 - y0)) / 2
    to = lambda z: (np.asarray(z).real - x0) * s + ox + 1j * (h - oy - (np.asarray(z).imag - y0) * s)
    body = []
    for i, (k, z) in enumerate(zip(kids, foot), 1):
        q = to(z)
        body.append(f'<path d="{_d(q)}" fill="{glaze(names.index(k.tile))}" fill-opacity="{1 if i != chosen else .72}" stroke="{GROUT}" stroke-width="1.2" stroke-linejoin="round"/>')
    body.append(f'<path d="{_d(to(goal))}" fill="none" stroke="#8b93a1" stroke-width="2.2" stroke-linejoin="round"/>')
    if 0 < chosen <= len(foot):
        body.append(f'<path d="{_d(to(foot[chosen - 1]))}" fill="none" stroke="#fff" stroke-width="3" stroke-linejoin="round"/>')
    if kids is d.rules.get(tile):
        for shapes, op in zip(fault(d, tile), (0.35, 0.75, 0.55)):
            for g in shapes:
                z = np.array([complex(*c) for c in g.exterior.coords])
                body.append(f'<path d="{_d(to(z))}" fill="{WRONG}" fill-opacity="{op}" stroke="{WRONG}" stroke-width="1.5"/>')
    if numbers and len(kids) <= 60:
        size = max(8, min(15, s * math.sqrt(min(abs(area(z)) for z in foot)) * 0.32)) if foot else 12
        for i, (k, z) in enumerate(zip(kids, foot), 1):
            # A mark shows how the tile sits: from its middle towards its first corner.
            first = k.at + _unit(k.turn) * (d.tiles[k.tile].pts[0].conjugate() if k.flip else d.tiles[k.tile].pts[0])
            c = z.mean()
            tip = to(np.array([first + 0.28 * (c - first)]))[0]
            body.append(f'<circle cx="{tip.real:.1f}" cy="{tip.imag:.1f}" r="{size * .2:.1f}" fill="{"#fff" if k.flip else GROUT}" stroke="{GROUT}" stroke-width="1"/>')
            body.append(_label(to(_inner(z)), str(i), px, size))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{h:.0f}" viewBox="0 0 {px} {h:.0f}">{"".join(body)}</svg>'


def _inner(z):
    """A point well inside, for a label: the centroid when it is inside."""
    from shapely.geometry import Polygon

    p = Polygon([(w.real, w.imag) for w in z])
    c = p.centroid if p.contains(p.centroid) else p.representative_point()
    return np.array([complex(c.x, c.y)])


def star_sheet(patch: Patch, found: list[dict], columns: int = 6, cell: int = 110) -> str:
    """The vertex stars, commonest first, each with its share."""
    if not found:
        return blank("No corner is surrounded yet. Grow one more step.", 640, 4)
    rows = math.ceil(len(found) / columns)
    w, h, out = columns * cell, rows * (cell + 18), []
    size = max(math.sqrt(abs(area(k.pts))) for k in patch.kinds)
    for i, s in enumerate(found):
        cx, cy = (i % columns + 0.5) * cell, (i // columns) * (cell + 18) + cell / 2
        r = cell * 0.43
        inner = []
        polys = []
        for j in s["tiles"]:
            k = patch.kinds[patch.t[j]]
            polys.append((patch.t[j], spread(k.pts, patch.u[j : j + 1], patch.f[j : j + 1], patch.p[j : j + 1])[0] - s["at"]))
        reach = min(max(np.abs(z).max() for _, z in polys), size * 1.7)
        for t, z in polys:
            q = z * r / reach
            inner.append(f'<path d="{_d(cx + q.real + 1j * (cy - q.imag))}" fill="{glaze(patch.kinds[t].color)}" stroke="{GROUT}" stroke-width="1.1" stroke-linejoin="round"/>')
        share = f'{100 * s["share"]:.1f}%' if s["share"] >= 0.0095 else f'{s["count"]}×'
        out.append(f'<clipPath id="c{i}"><circle cx="{cx}" cy="{cy}" r="{r:.1f}"/></clipPath><g clip-path="url(#c{i})">{"".join(inner)}</g>'
                   f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="#fff" stroke="{GROUT}" stroke-width="1"/>'
                   f'<text x="{cx}" y="{cy + cell / 2 + 9:.0f}" font-size="11.5" text-anchor="middle" fill="#8b93a1" font-family="Inter,system-ui,sans-serif">{share}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{"".join(out)}</svg>'


# --- Diffraction ---------------------------------------------------------------------------------------

_HEAT = np.array([[14, 16, 23], [33, 36, 74], [74, 58, 134], [160, 78, 128], [229, 128, 84], [246, 201, 120], [255, 250, 232]], float)


def png(rgb: np.ndarray) -> str:
    h, w, _ = rgb.shape
    raw = b"".join(b"\0" + rgb[y].tobytes() for y in range(h))
    chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(data).decode()


def spectrum(a: np.ndarray | None, px: int = 560) -> str:
    """Intensity on a log scale from 1 down to a ten-thousandth, peaks spread so they can be seen."""
    if a is None:
        return uri(blank("Too few corners to diffract.", px))
    from scipy.ndimage import maximum_filter, zoom

    b = maximum_filter(a, 3)
    b = np.clip((np.log10(b + 1e-9) + 4) / 4, 0, 1) ** 0.85
    b = zoom(b, px / len(b), order=1)[::-1]
    x = np.clip(b, 0, 1) * (len(_HEAT) - 1)
    i = np.minimum(x.astype(int), len(_HEAT) - 2)
    f = (x - i)[..., None]
    return png((_HEAT[i] * (1 - f) + _HEAT[i + 1] * f).round().astype(np.uint8))


# --- The canvas ------------------------------------------------------------------------------------------


def _b64(a, kind) -> str:
    return base64.b64encode(np.asarray(a).astype(kind).tobytes()).decode()


def message(said: str) -> str:
    """A document that says why there is nothing to draw."""
    return _DOC.replace("/*DATA*/", json.dumps({"none": said}))


def viewer(patch: Patch, by: str = "kind", intro: bool = False, bare: bool = False, zoom: float = 0, aspect: float = 1.6) -> str:
    """A document that draws the patch and lets you move in it. Everything it draws came from the engine."""
    if not len(patch):
        return message(patch.note or "Nothing to draw")
    x, y, w, h = window(patch, zoom, aspect)
    data = {
        "kinds": [{"name": k.name, "pts": [[p.real, p.imag] for p in k.pts], "c": glaze(k.color), "seams": list(k.seams),
                   "parts": [[[[p.real, p.imag] for p in pts], glaze(c)] for pts, c in k.parts]} for k in patch.kinds],
        "t": _b64(patch.t, "u1"), "f": _b64(patch.f, "u1"), "a": _b64(np.angle(patch.u), "<f4"),
        "x": _b64(patch.p.real, "<f4"), "y": _b64(patch.p.imag, "<f4"),
        "g": _b64((patch.group if patch.group is not None else patch.t) % 251, "u1"),
        "box": [x, y, w, h], "by": by, "intro": intro, "bare": bare, "glaze": GLAZE, "grout": GROUT,
        "levels": [], "has": {"piece": patch.group is not None, "hand": bool(patch.f.any() and not patch.f.all())},
        "size": math.sqrt(abs(area(patch.kinds[0].pts))),
    }
    for k, t, u, f, p, scale in patch.levels[:4]:
        lines = []
        for i, kind in enumerate(patch.kinds):
            at = np.flatnonzero(t == i)
            z = spread(kind.pts * scale, u[at] * np.where(f[at], scale / np.conj(scale), 1), f[at], scale * p[at])
            lines.append({"n": z.shape[1], "z": _b64(np.stack([z.real, z.imag], -1).ravel(), "<f4")})
        data["levels"].append({"k": k, "tiles": lines})
    return _DOC.replace("/*DATA*/", json.dumps(data, separators=(",", ":")))


_DOC = """<!doctype html><html><head><meta charset="utf-8"><meta name="color-scheme" content="dark"><style>
:root{color-scheme:dark;--ink:#bcc1cc;--bg:#1a1d25d9;--line:#2d323d;--on:#eceef4}
html,body{margin:0;height:100%;overflow:hidden;background:#171a22;font:12px/1.4 Inter,system-ui,sans-serif;color:var(--ink)}
canvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:pan-y}canvas:active{cursor:grabbing}
.bar{position:absolute;left:10px;bottom:10px;display:flex;gap:6px;flex-wrap:wrap}
.set{display:flex;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:2px;backdrop-filter:blur(8px)}
.set b{font-weight:500;padding:4px 6px 4px 8px;opacity:.7}
button{all:unset;cursor:pointer;padding:4px 8px;border-radius:6px}button:hover{color:var(--on)}button:focus-visible{outline:2px solid #8946db}
button[aria-pressed=true]{background:color-mix(in srgb,var(--on) 13%,transparent);color:var(--on)}
#tip{position:absolute;top:10px;left:10px;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:5px 9px;opacity:0;transition:opacity .15s;pointer-events:none}
#none{position:absolute;inset:0;display:grid;place-items:center;padding:30px;text-align:center;font-size:14px}
</style></head><body><canvas id="c"></canvas><div id="tip"></div><div class="bar" id="bar"></div><script>
const D=/*DATA*/;
if(D.none){document.body.innerHTML='<div id="none"></div>';document.getElementById('none').textContent=D.none}else(()=>{
const raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),f32=s=>new Float32Array(raw(s).buffer);
const T=raw(D.t),F=raw(D.f),A=f32(D.a),X=f32(D.x),Y=f32(D.y),G=raw(D.g),N=T.length;
const c=document.getElementById('c'),g=c.getContext('2d'),tip=document.getElementById('tip');
let by=D.by,level=0,W,H,s,ox,oy,d=1,hot=-1,shown=D.intro?0:N;
const at=(i,p)=>{const u=Math.cos(A[i]),v=Math.sin(A[i]),y=F[i]?-p[1]:p[1];return[X[i]+u*p[0]-v*y,Y[i]+v*p[0]+u*y]};
const dir=i=>{let t=Math.round(A[i]/Math.PI*18000)/36000;t=((t%1)+1)%1;return`oklch(.72 .115 ${(t*360).toFixed(1)})`};
const col=i=>by=='direction'?dir(i):by=='hand'?D.glaze[F[i]?3:0]:by=='piece'?D.glaze[G[i]%D.glaze.length]:D.kinds[T[i]].c;
const mid=D.box[0]+D.box[2]/2,mjd=D.box[1]+D.box[3]/2;
const cx=new Float32Array(N),cy=new Float32Array(N);
for(let i=0;i<N;i++){const k=D.kinds[T[i]].pts;let a=0,b=0;for(const p of k){const q=at(i,p);a+=q[0];b+=q[1]}cx[i]=a/k.length;cy[i]=b/k.length}
const order=[...Array(N).keys()].sort((a,b)=>Math.hypot(cx[a]-mid,cy[a]-mjd)-Math.hypot(cx[b]-mid,cy[b]-mjd));
let fills=new Map(),edge=new Path2D();
const trace=(P,q)=>{q.forEach((p,j)=>j?P.lineTo(p[0],p[1]):P.moveTo(p[0],p[1]));P.closePath()};
function build(){fills=new Map();edge=new Path2D();const into=k=>fills.get(k)||(fills.set(k,new Path2D()),fills.get(k));
 for(let n=0;n<shown;n++){const i=order[n],K=D.kinds[T[i]],q=K.pts.map(p=>at(i,p));
  if(K.parts.length&&by=='kind')for(const[z,k]of K.parts)trace(into(k),z.map(p=>at(i,p)));else trace(into(col(i)),q);
  if(K.seams.length){q.forEach((p,j)=>{if(!K.seams.includes(j)){const r=q[(j+1)%q.length];edge.moveTo(p[0],p[1]);edge.lineTo(r[0],r[1])}})}else trace(edge,q)}}
const over=D.levels.map(l=>{const P=new Path2D();for(const t of l.tiles){const z=f32(t.z);for(let i=0;i<z.length;i+=2*t.n){for(let j=0;j<t.n;j++){const x=z[i+2*j],y=z[i+2*j+1];j?P.lineTo(x,y):P.moveTo(x,y)}P.closePath()}}return P});
function fit(){const r=c.getBoundingClientRect();if(!r.width)return;W=r.width;H=r.height;d=devicePixelRatio||1;c.width=Math.round(W*d);c.height=Math.round(H*d);
 const h=D.bare?H:H-54;s=D.bare?Math.max(W/D.box[2],H/D.box[3]):Math.min(W/D.box[2],h/D.box[3]);ox=W/2-mid*s;oy=h/2+mjd*s;draw()}
function draw(){if(!W)return;if(d!=(devicePixelRatio||1))return fit();g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,W,H);g.setTransform(d*s,0,0,-d*s,d*ox,d*oy);g.lineJoin=g.lineCap='round';
 for(const[k,P]of fills){g.fillStyle=g.strokeStyle=k;g.lineWidth=.6/s;g.fill(P);g.stroke(P)}
 const w=Math.max(.35,Math.min(3,D.size*s*.055));g.strokeStyle=D.grout;g.lineWidth=w/s;g.stroke(edge);
 if(level){g.strokeStyle='#fff';g.lineWidth=(w*1.6+1.6)/s;g.stroke(over[level-1]);g.strokeStyle=D.grout;g.lineWidth=(w*.5)/s;g.stroke(over[level-1])}
 if(hot>=0){const P=new Path2D();trace(P,D.kinds[T[hot]].pts.map(p=>at(hot,p)));g.strokeStyle='#fff';g.lineWidth=(w+2)/s;g.stroke(P)}}
const zoom=(f,x=W/2,y=H/2)=>{ox=x-(x-ox)*f;oy=y-(y-oy)*f;s*=f;draw()};
let from=null;
c.onpointerdown=e=>{from=[e.clientX-ox,e.clientY-oy];c.setPointerCapture(e.pointerId)};c.onpointerup=()=>from=null;
c.onpointermove=e=>{if(from){ox=e.clientX-from[0];oy=e.clientY-from[1];return draw()}
 const x=(e.clientX-ox)/s,y=(oy-e.clientY)/s;let b=-1,m=9e9;const near=[];
 for(let i=0;i<N;i++){const r=(cx[i]-x)**2+(cy[i]-y)**2;if(r<D.size*D.size*9)near.push([r,i])}
 near.sort((a,b)=>a[0]-b[0]);for(const[,i]of near.slice(0,40)){const q=D.kinds[T[i]].pts.map(p=>at(i,p));let inn=false;
  for(let j=0,k=q.length-1;j<q.length;k=j++)if((q[j][1]>y)!=(q[k][1]>y)&&x<(q[k][0]-q[j][0])*(y-q[j][1])/(q[k][1]-q[j][1])+q[j][0])inn=!inn;if(inn){b=i;break}}
 if(b!=hot){hot=b;draw();if(!D.bare){tip.style.opacity=b<0?0:1;if(b>=0)tip.textContent=`${D.kinds[T[b]].name}, turned ${(((A[b]*180/Math.PI)%360+360)%360).toFixed(2).replace(/\\.?0+$/,'')}°${F[b]?', mirrored':''}`}}};
c.onpointerleave=()=>{hot=-1;tip.style.opacity=0;draw()};
c.addEventListener('wheel',e=>{if(!(e.ctrlKey||e.metaKey))return;e.preventDefault();zoom(Math.exp(-e.deltaY*.006),e.offsetX,e.offsetY)},{passive:false});
c.ondblclick=e=>zoom(1.8,e.offsetX,e.offsetY);
const bar=document.getElementById('bar'),set=(name,opts,get,put)=>{const el=document.createElement('div');el.className='set';el.setAttribute('role','group');el.setAttribute('aria-label',name);if(name){const b=document.createElement('b');b.textContent=name;el.append(b)}
 for(const[k,l]of opts){const b=document.createElement('button');b.textContent=l;b.onclick=()=>{put(k);for(const o of el.querySelectorAll('button'))o.setAttribute('aria-pressed',o==b&&get()===k)};b.setAttribute('aria-pressed',get()===k);el.append(b)}bar.append(el)};
if(!D.bare){const o=[['kind','tile'],['direction','direction']];if(D.has.hand)o.push(['hand','hand']);if(D.has.piece)o.push(['piece','piece']);
 set('Colour',o,()=>by,k=>{by=k;build();draw()});
 if(D.levels.length)set('Supertiles',[[0,'off'],...D.levels.map((l,i)=>[i+1,String(l.k)])],()=>level,k=>{level=k;draw()});
 set('',[[1,'−'],[2,'+'],[3,'fit']],()=>0,k=>k==1?zoom(.7):k==2?zoom(1.4):fit())}
build();new ResizeObserver(fit).observe(c);
if(D.intro&&!matchMedia('(prefers-reduced-motion: reduce)').matches){const t0=performance.now(),step=t=>{const q=Math.min(1,(t-t0)/1500);shown=Math.ceil(N*q*q*(3-2*q));build();draw();q<1&&requestAnimationFrame(step)};requestAnimationFrame(step)}else if(shown<N){shown=N;build()}
})()</script></body></html>"""


# --- Wallpaper ----------------------------------------------------------------------------------------------

LEAF = [[0.30, 0.18], [0.34, 0.45], [0.46, 0.68], [0.66, 0.80], [0.62, 0.58], [0.74, 0.50], [0.56, 0.42], [0.60, 0.30], [0.42, 0.32]]


def wallpaper(name: str, at=(0.21, 0.13), stretch=0.62, lean=72.0, strokes=None, px=640, aspect=1.5, cells=2.6, show=True, tiles=True, motif=True) -> str:
    """A pattern of the group: the Voronoi tiles of a point's orbit, a motif in each, the symmetry elements over them."""
    from . import wallpaper as W

    got = W.dirichlet(name, at, stretch, lean)
    A = W.basis(name, stretch, lean)
    a, b = complex(*A[:, 0]), complex(*A[:, 1])
    if got is None:
        return blank("This point sits on a symmetry of the group, so its copies meet. Move it off.", px, aspect)
    z, maps, _ = got
    x = complex(*(A @ np.array(at)))
    w = cells * math.sqrt(abs(np.linalg.det(A)))
    h = w / aspect
    s = px / w
    centre = (a + b) / 2
    to = lambda q: (np.asarray(q) - centre).real * s + px / 2 + 1j * (px / aspect / 2 - (np.asarray(q) - centre).imag * s)
    r = np.abs(z - x).max()
    inn = min(abs(((q2 - q1).conjugate() * (x - q1)).imag) / abs(q2 - q1) for q1, q2 in zip(z, np.roll(z, -1)))
    lines = strokes or [{"points": LEAF, "fill": True}]
    out, ink = [], []
    many = [(i, j) for i in range(-6, 7) for j in range(-6, 7)]
    for n, (u, f, p) in enumerate(maps):
        put = lambda q: p + u * (np.conj(q) if f else q)
        tile, home = put(z), put(x)
        marks = []
        for line in lines:
            q = np.array([complex(c[0] - 0.5, 0.5 - c[1]) for c in line["points"]]) * inn * 1.75
            marks.append((put(x + q), line.get("fill", False), line.get("width", 0.05)))
        ds, ms, ls = [], [], []
        for i, j in many:
            v = i * a + j * b
            c = to(home + v)
            if not (-r * s < c.real < px + r * s and -r * s < c.imag < px / aspect + r * s):
                continue
            ds.append(_d(to(tile + v)))
            for q, fill, wide in marks:
                t = "M" + "L".join(f"{k.real:.1f} {k.imag:.1f}" for k in to(q + v))
                (ms if fill else ls).append(t + ("Z" if fill else ""))
        colour = glaze([0, 2, 6, 10, 5, 8, 0, 2, 6, 10, 5, 8][n // 2 % 12] if not f else [3, 1, 7, 9, 11, 4, 3, 1, 7, 9, 11, 4][n // 2 % 12])
        if tiles:
            out.append(f'<path d="{"".join(ds)}" fill="{colour}" stroke="{GROUT}" stroke-width="1.6" stroke-linejoin="round"/>')
        if motif:
            c = "#f6efdf" if tiles else colour
            ink.append(f'<path d="{"".join(ms)}" fill="{c}"/>' if ms else "")
            ink.append(f'<path d="{"".join(ls)}" fill="none" stroke="{c}" stroke-width="{max(1.4, inn * s * .09):.1f}" stroke-linecap="round" stroke-linejoin="round"/>' if ls else "")
    marks = []
    if show:
        for e in W.elements(name):
            if e.along is None:
                continue
            p0 = e.at[0] * a.real + e.at[1] * b.real + 1j * (e.at[0] * a.imag + e.at[1] * b.imag)
            p0, d = complex(p0), complex(e.along[0] * a + e.along[1] * b)
            for i, j in {(i, j) for i in range(-3, 4) for j in range(-3, 4)}:
                q = p0 + i * a + j * b
                if abs(((q - centre).conjugate() * d).real) > abs(d) ** 2 * 0.51 + 1e-9:
                    continue  # the same line, met further along
                e1, e2 = to(q - 20 * d), to(q + 20 * d)
                marks.append(f'<path d="M{e1.real:.1f} {e1.imag:.1f}L{e2.real:.1f} {e2.imag:.1f}" stroke="#fff" stroke-width="{2.2 if e.kind == "mirror" else 1.5}"' + (' stroke-dasharray="7 6"' if e.kind == "glide" else "") + "/>")
        for e in W.elements(name):
            if e.order:
                for i, j in many:
                    q = to(complex((e.at[0] + i) * a + (e.at[1] + j) * b))
                    if -12 < q.real < px + 12 and -12 < q.imag < px / aspect + 12:
                        marks.append(_centre(e.order, q))
    v = [to(complex(q)) for q in (0, a, a + b, b)]
    cell = f'<path d="{_d(np.array(v))}" fill="none" stroke="#ffe08a" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round"/>' if show else ""
    H = px / aspect
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{H:.0f}" viewBox="0 0 {px} {H:.1f}">{"".join(out)}{"".join(ink)}{cell}{"".join(marks)}</svg>'


def _centre(n, q, r=6.5):
    x, y = q.real, q.imag
    if n == 2:
        d = f"M{x - r:.1f} {y:.1f}Q{x:.1f} {y - r:.1f} {x + r:.1f} {y:.1f}Q{x:.1f} {y + r:.1f} {x - r:.1f} {y:.1f}Z"
    else:
        a = {3: math.pi / 2, 4: math.pi / 4, 6: 0}[n]
        d = "M" + "L".join(f"{x + r * math.cos(a + 2 * math.pi * k / n):.1f} {y - r * math.sin(a + 2 * math.pi * k / n):.1f}" for k in range(n)) + "Z"
    return f'<path d="{d}" fill="{GROUT}" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/>'
