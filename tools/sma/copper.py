"""Plot the four saved KiCad copper layers in a common front projection."""

from pathlib import Path
from html import escape
import sys
import shutil
import sexpdata as sx
from PIL import Image, ImageOps
from boardio import kids, g, v, ref
from gallery import ROOT, SOURCES, DIMS

sys.path.insert(0, str(ROOT / "panel/sma"))
from audit import solid, pads, at

PALETTE = {
    "GND": "#426778",
    "3V3": "#24947c",
    "PI_5V": "#f56a55",
    "SW_IN": "#ffad5c",
    "VBUS": "#f56a55",
    "P4_5V": "#f56a55",
    "RF_5V": "#ff9cb8",
    "RF_VCC": "#ff9cb8",
    "SCK": "#ffdb50",
    "MOSI": "#ff945e",
    "MISO": "#59ccff",
    "NSS": "#e497ff",
    "BUSY": "#6df0bb",
    "IRQ": "#e2e977",
    "RESET": "#c7aaff",
    "RF_EN": "#f1f8ff",
    "SDA": "#68dcea",
    "SCL": "#a1baff",
    "ID_SD": "#ae93ff",
    "ID_SC": "#46e1d0",
    "WP": "#b6c1ca",
    "CE": "#81dc92",
    "P2": "#cf9b85",
    "P3": "#a3ceea",
    "NC": "#96abb1",
}
LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]


def points(q):
    return [p[1:3] for p in kids(g(q, "pts"), "xy")]


def path(xy):
    return "M" + " ".join(f"{x:.5f},{y:.5f}" for x, y in xy) + "Z"


def net(q):
    n = (v(q, "net") or "NC").lstrip("/")
    return "NC" if n.startswith("unconnected-") else n


def colour(q):
    return PALETTE.get(net(q), "#b7c8cc")


def marker(n):
    cls = "ground" if n == "GND" else "power" if n in ("3V3", "P4_5V", "VBUS", "PI_5V", "SW_IN", "RF_5V", "RF_VCC") else "signal"
    return f'class="{cls}" data-net="{escape(n)}"'


def svg(b, key, i):
    layer = LAYERS[i]
    w, h = DIMS[key]
    x0, y1 = g(g(b, "setup"), "aux_axis_origin")[1:]
    y0 = y1 - h
    outline = solid(b, (x0 + w / 2, y0 + 1))
    assert abs(outline.bounds[0] - x0) < 0.001 and abs(outline.bounds[3] - y1) < 0.001
    d = "".join(path(ring.coords) for ring in (outline.exterior, *outline.interiors))
    art = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {w} {h}"><path fill="#0e202a" fill-rule="evenodd" d="{d}"/>'
    ]
    jumper_rail = {"XQ": "VBUS", "OL": "P4_5V", "PI": "PI_5V"}[key]
    hits = []
    for zone in kids(b, "zone"):
        for poly in kids(zone, "filled_polygon"):
            if v(poly, "layer") == layer:
                art.append(
                    f'<path {marker(net(zone))} fill="{colour(zone)}" fill-rule="evenodd" d="{path(points(poly))}"/>'
                )
    for line in kids(b, "segment"):
        if v(line, "layer") != layer:
            continue
        x, y = g(line, "start")[1:]
        u, z = g(line, "end")[1:]
        art.append(
            f'<path {marker(net(line))} d="M{x} {y}L{u} {z}" stroke="{colour(line)}" stroke-width="{v(line, "width")}" stroke-linecap="round"><title>{escape(net(line))}</title></path>'
        )
    for f in kids(b, "footprint"):
        x, y, a = at(f)
        if ref(f) == "U2" and layer == "F.Cu":
            mask, = [r for r in kids(f, "fp_rect") if v(r, "layer") == "F.Mask"]
            left, top = g(mask, "start")[1:3]
            right, bottom = g(mask, "end")[1:3]
            art.append(
                f'<rect class="label" transform="translate({x} {y}) rotate({-a})" '
                f'x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" '
                'fill="none" stroke="#b9e4ef" stroke-width=".09" stroke-dasharray=".5 .32">'
                '<title>Exposed ground opening, no paste</title></rect>'
            )
        for poly in kids(f, "fp_poly"):
            if v(poly, "layer") == layer:
                assert ref(f) == "JP1"
                art.append(
                    f'<path {marker(jumper_rail)} transform="translate({x} {y}) rotate({-a})" fill="{PALETTE[jumper_rail]}" d="{path(points(poly))}"/>'
                )
    for f, p, x, y, box in pads(b):
        hole = v(p, "drill")
        if hole:
            hits.append((x, y, hole, str(p[2]) == "np_thru_hole"))
        if str(p[2]) == "np_thru_hole" or not set(g(p, "layers")[1:]) & {layer, "*.Cu"}:
            continue
        name = ref(f)
        a = at(p)[2]
        u, t = g(p, "size")[1:]
        art.append(
            f'<g {marker(net(p))} transform="translate({x} {y}) rotate({-a})" fill="{colour(p)}"><title>{escape(name + "." + p[1] + "  " + net(p))}</title>'
        )
        if str(p[3]) == "roundrect":
            r = min(u, t) * v(p, "roundrect_rratio")
            art.append(f'<rect x="{-u / 2}" y="{-t / 2}" width="{u}" height="{t}" rx="{r}"/>')
        else:
            assert u == t and str(p[3]) in ["circle", "custom"]
            art.append(f'<circle r="{u / 2}"/>')
            for poly in kids(g(p, "primitives"), "gr_poly"):
                art.append(f'<path d="{path(points(poly))}"/>')
        art.append("</g>")
        if name == "U2" and i == 0:
            art.append(
                f'<rect class="label" x="{box.bounds[0]}" y="{box.bounds[1]}" width="{box.bounds[2] - box.bounds[0]}" height="{box.bounds[3] - box.bounds[1]}" rx=".18" fill="none" stroke="#f7fbff" stroke-width=".06"/><text class="label" x="{x}" y="{y + 0.22}" font-family="Arial,sans-serif" font-size=".65" text-anchor="middle" fill="{"white" if net(p) == "GND" else "#0e202a"}">{p[1]}</text>'
            )
    for via in kids(b, "via"):
        x, y = g(via, "at")[1:3]
        art.append(
            f'<circle {marker(net(via))} cx="{x}" cy="{y}" r="{v(via, "size") / 2}" fill="{colour(via)}"/>'
        )
        hits.append((x, y, v(via, "drill"), False))
    for x, y, d, bare in hits:
        art.append(f'<circle cx="{x}" cy="{y}" r="{d / 2}" fill="{"#fff" if bare else "#0e202a"}"/>')
    return "".join(art) + "</svg>"


def geometry(key):
    """Top-left coordinates in mm for the XQ expander and DC analyses."""
    b = sx.loads(SOURCES[key].read_text())
    ox, oy = g(g(b, "setup"), "aux_axis_origin")[1:]
    oy -= DIMS[key][1]

    def pos(x, y):
        return round(x - ox, 6), round(y - oy, 6)

    def transform(point, x, y, a):
        # Only the rear JP1 bridge is a footprint polygon.
        assert a % 360 == 0
        return pos(x + point[0], y + point[1])

    result = {"layers": [], "via": [], "holes": []}
    # Copper and dielectric thicknesses in mm, in physical stack order.
    stack = kids(g(g(b, "setup"), "stackup"), "layer")
    result["section_mm"] = [v(s, "thickness") for s in stack
                            if s[1].endswith(".Cu") or s[1].startswith("dielectric")]
    for t in kids(b, "via"):
        result["via"].append([net(t), *pos(*g(t, "at")[1:3]), v(t, "size")])
    for layer in LAYERS:
        zone = {}
        for z in kids(b, "zone"):
            for p in kids(z, "filled_polygon"):
                if v(p, "layer") == layer:
                    zone[net(z)] = zone.get(net(z), "") + path(pos(*pt) for pt in points(p))
        for f in kids(b, "footprint"):
            for poly in kids(f, "fp_poly"):
                if v(poly, "layer") == layer:
                    zone[ref(f)] = path(transform(pt, *at(f)) for pt in points(poly))
        tracks = [
            [net(t), *pos(*g(t, "start")[1:]), *pos(*g(t, "end")[1:]), v(t, "width")]
            for t in kids(b, "segment")
            if v(t, "layer") == layer
        ]
        lands = []
        for f, p, x, y, box in pads(b):
            if str(p[2]) == "np_thru_hole" or not {layer, "*.Cu"} & set(g(p, "layers")[1:]):
                continue
            if v(p, "drill") and layer == "F.Cu":
                result["holes"].append([*pos(x, y), v(p, "drill")])
            if str(p[3]) == "custom":
                # Copper extensions on the four pairs of ground contacts.
                for poly in kids(g(p, "primitives"), "gr_poly"):
                    from math import cos, sin, radians

                    angle = radians(at(p)[2])
                    zone["GND"] += path(
                        pos(x + u * cos(angle) + w * sin(angle), y - u * sin(angle) + w * cos(angle))
                        for u, w in points(poly)
                    )
            w, h = round(box.bounds[2] - box.bounds[0], 6), round(box.bounds[3] - box.bounds[1], 6)
            r = min(w, h) * (v(p, "roundrect_rratio") or 0.5)
            lands.append([net(p), ref(f) + "." + p[1], *pos(x, y), w, h, r])
        result["layers"].append({"zones": zone, "lines": tracks, "pads": lands})
    return result


def render(key, page):
    f = SOURCES[key]
    out = f.parents[1] / "docs/routing"
    out.mkdir(parents=True, exist_ok=True)
    b = sx.loads(f.read_text())
    titles = ["Front copper", "Ground plane", "Power plane", "Rear · aligned to front"]
    css = """*{box-sizing:border-box}body{margin:0;font:16px Arial,sans-serif;color:#17323c}main{padding:22px;display:grid;gap:20px;grid-template-columns:repeat(4,1fr)}svg{width:100%;display:block}h2{font-size:19px;margin:0 0 10px}header{font-size:22px;font-weight:bold;padding:20px 22px 0}footer{padding:0 22px 20px;display:flex;flex-wrap:wrap;gap:8px 14px}b{padding:5px 9px;border-radius:4px;font-size:13px}button{border:1px solid #b1c4c5;background:white;color:#17323c;border-radius:4px;float:right;padding:5px 12px;cursor:pointer}body.focus main{grid-template-columns:1fr}body.focus section:not(.active){display:none}section{cursor:zoom-in}body.focus section{cursor:zoom-out;max-width:1100px;margin:auto;width:100%}@media(max-width:1050px){main{grid-template-columns:repeat(2,1fr)}}@media(max-width:550px){main{grid-template-columns:1fr}header{font-size:18px}}"""
    if key == "PI":
        titles[1:3] = ["Power and ground", "Ground plane"]
        css += "@media(min-width:1051px){main{grid-template-columns:repeat(2,1fr)}}"
    content = "".join(
        f"<section><h2>L{i + 1}　{t}</h2>{svg(b, key, i)}</section>" for i, t in enumerate(titles)
    )
    legend = "".join(
        f'<b tabindex="0" data-colour="{n}" style="background:{c};color:{"white" if n in ("GND", "3V3") else "#0e202a"}">{n}</b>'
        for n, c in PALETTE.items()
        if n in {"NC", "GND"} | ({net(t) for t in kids(b, "segment")} | {net(z) for z in kids(b, "zone")})
    )
    html = f'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Botaurus-{key} v0.1 copper</title><style>{css}</style><header><button onclick="reset()">All layers</button>Botaurus-{key} v0.1</header><main>{content}</main><footer>{legend}</footer>'
    html += """<script>function reset(){document.body.classList.remove('focus','flip');document.querySelectorAll('section').forEach(s=>s.classList.remove('active'))}document.querySelectorAll('section').forEach(s=>s.onclick=()=>{if(s.classList.contains('active'))return reset();s.classList.add('active');document.body.classList.add('focus');scrollTo(0,0)});document.onkeydown=e=>{if(e.key==='Escape')reset()}</script>"""
    html = html.replace(
        "</style>",
        """footer b{cursor:pointer}.muted{opacity:.1}b.selected{outline:3px solid #162b33;outline-offset:2px}.flip section:last-child svg{transform:scaleX(-1)}button{margin-left:6px}@media(max-width:600px){button{display:block;float:none;margin:5px 0}}</style>""",
    ).replace(
        '<button onclick="reset()">All layers',
        '<button onclick="document.body.classList.toggle(&quot;flip&quot;)">Flip rear</button><button onclick="reset();pick(null)">Reset',
    )
    html += """<script>
let current=null;
function pick(n){
  current=current===n?null:n;
  document.querySelectorAll('[data-net]').forEach(e=>e.classList.toggle('muted',!!current&&e.dataset.net!==current));
  document.querySelectorAll('[data-colour]').forEach(e=>e.classList.toggle('selected',e.dataset.colour===current));
  document.querySelectorAll('.label').forEach(e=>e.style.visibility=current?'hidden':'visible');
}
document.querySelectorAll('[data-colour]').forEach(e=>{
  e.onclick=()=>pick(e.dataset.colour);
  e.onkeydown=ev=>{if(ev.key==='Enter'||ev.key===' ')e.click()};
});
document.addEventListener('keydown',e=>{if(e.key==='Escape')pick(null)});
</script>"""
    target = out / "Copper.html"
    target.write_text(html)
    page.goto(target.as_uri())
    page.add_style_tag(content="button{display:none}")
    page.screenshot(path=str(out / "Copper.png"), full_page=True)
    with Image.open(out / "Copper.png") as img:
        preview = img.convert("RGB")
        ImageOps.invert(preview).save(out / "Copper-Inverted.png")
        preview.thumbnail((1600, 1480), Image.Resampling.LANCZOS)
        preview.save(out / "Copper-preview.png")
    # Exercise the standalone controls, then build the compact inspection matrix.
    page.locator('[data-colour="GND"]').click()
    assert page.locator(".muted").count()
    page.keyboard.press("Escape")
    page.locator("section").first.click()
    assert page.locator("section:visible").count() == 1
    page.keyboard.press("Escape")
    assert page.locator("section:visible").count() == 4
    names = ["All copper", "Ground", "Power", "Signals"]
    grid = "".join(
        f'<section class="{kind}"><h2>L{i + 1}   {title}</h2>{svg(b, key, i)}</section>'
        for i in range(4)
        for kind, title in zip(["full", "gnd", "pwr", "sig"], names)
    )
    page.set_content(
        f"<style>{css}main{{grid-template-columns:repeat(4,1fr)}}.gnd .power,.gnd .signal,.sig .ground,.sig .power,.pwr .ground,.pwr .signal,section:not(.full) .label{{display:none}}</style><main>{grid}</main>"
    )
    # Smaller scale for tall boards keeps the complete image within browser limits.
    page.add_style_tag(content="main{width:1080px;grid-template-columns:repeat(4,1fr)}h2{font-size:15px}")
    page.locator("main").screenshot(path=str(out / "4x4.png"))
    with Image.open(out / "4x4.png") as img:
        ImageOps.invert(img.convert("RGB")).save(out / "4x4-Inverted.png")
    print(key, flush=True)


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        browser = pw.chromium.launch(executable_path=str(mac) if mac.exists() else shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1440, "height": 720}, device_scale_factor=3)
        for k in sys.argv[1:] or SOURCES:
            render(k, page)
        browser.close()
