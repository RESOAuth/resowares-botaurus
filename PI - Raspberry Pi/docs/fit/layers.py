"""Plot PI's four aligned copper layers from the packaged X2 and Excellon files.
KiCad 10, sexpdata, Pillow and Playwright with Chromium are required.
"""

from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import re, math
import json
from collections import Counter
import sexpdata as sx
from PIL import Image
from playwright.sync_api import sync_playwright

docs = Path(__file__).resolve().parents[1]
root = docs.parent
out = docs / "routing"
out.mkdir(exist_ok=True)
with ZipFile(next((root / "manufacturing/packages").glob("*_SMD.zip"))) as z:
    fab = ZipFile(BytesIO(z.read(next(n for n in z.namelist() if n.endswith(".zip")))))
board = sx.loads(next((root / "design").glob("*.kicad_pcb")).read_text())


def kids(o, k):
    return [p for p in o if isinstance(p, list) and p and str(p[0]) == k]


def field(o, k):
    return next(iter(kids(o, k)))


def data(suffix):
    (name,) = [s for s in fab.namelist() if s.endswith(suffix)]
    return fab.read(name).decode()


def mm(x):
    return round(x, 6)


ox, oy = field(field(board, "setup"), "aux_axis_origin")[1:3]


def loc(t, k):
    x, y = field(t, k)[1:3]
    return mm(x - ox), mm(56 + y - oy)


def outline():
    # Order the straight and circular edges into closed router paths.
    edges = []
    for tag in ["gr_line", "gr_arc"]:
        for t in kids(board, tag):
            if field(t, "layer")[1] != "Edge.Cuts":
                continue
            a = loc(t, "start")
            b = loc(t, "end")
            edges.append((a, b, loc(t, "mid") if tag == "gr_arc" else None))
    paths = []
    while edges:
        q = start = edges[0][0]
        line = f"M{q[0]},{q[1]}"
        while True:
            item = next(e for e in edges if q in e[:2])
            edges.remove(item)
            a, z, m = item
            e = z if a == q else a
            if m is not None:
                cross = (m[0] - q[0]) * (e[1] - q[1]) - (m[1] - q[1]) * (e[0] - q[0])
                r = round(math.dist(q, m) * math.dist(m, e) * math.dist(q, e) / (2 * abs(cross)), 4)
                line += f"A{r},{r} 0 0 {int(cross > 0)} {e[0]},{e[1]}"
            else:
                line += f"L{e[0]},{e[1]}"
            q = e
            if q == start:
                break
        paths.append(line + "Z")
    assert len(paths) == 3
    return "".join(paths)


outline_path = outline()
color = {
    "GND": "#426778",
    "3V3": "#24947c",
    "PI_5V": "#f56a55",
    "RF_5V": "#ff9cb8",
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
    "NC": "#96abb1",
}


def clean(n):
    return "NC" if n.startswith("unconnected-") else n


def circle(x, y, r, col):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'


holes = []
for suffix in ["-PTH.drl", "-NPTH.drl"]:
    raw = data(suffix)
    assert "METRIC" in raw
    tools = {n: float(w) for n, w in re.findall(r"^T(\d+)C([0-9.]+)", raw, re.M)}
    for row in raw.splitlines():
        if m := re.fullmatch(r"T(\d+)", row):
            diam = tools[m[1]]
        elif m := re.fullmatch(r"X([0-9.]+)Y([0-9.]+)", row):
            holes.append((float(m[1]), mm(56 - float(m[2])), diam))
assert Counter(d for x, y, d in holes) == Counter({0.3: 82, 1.05: 40, 2.75: 4})
holes_svg = "".join(circle(x, y, d / 2, "#fff" if d > 2 else "#0b1923") for x, y, d in holes)
header = {}
for f in kids(board, "footprint"):
    if not any(p[1:3] == ["Reference", "J1"] for p in kids(f, "property")):
        continue
    x, y = loc(f, "at")
    for p in kids(f, "pad"):
        px, py = field(p, "at")[1:3]
        header[(mm(x + px), mm(y + py))] = "J1." + p[1]
nets = {k: set() for k in color}


# The radio lands are present in the X2 plot, but the solid ground
# connections disappear against the same-colour pour. Annotate the flashes
# in the viewer only. Match the rotated footprint to the packaged Gerber.
radio, = [f for f in kids(board, "footprint")
          if any(p[1:3] == ["Reference", "U2"] for p in kids(f, "property"))]
ux, uy = loc(radio, "at")
assert field(radio, "at")[3] == -90
expected_radio = {}
for pad in kids(radio, "pad"):
    dx, dy = field(pad, "at")[1:3]
    length, width = field(pad, "size")[1:]
    expected_radio["U2." + pad[1]] = (mm(ux - dy), mm(uy + dx), width, length,
                                     clean(field(pad, "net")[1].lstrip("/")))
assert set(expected_radio) == {f"U2.{n}" for n in range(1, 19)}


def exposed_ground():
    # The additional exposed ground is defined by the 13 mm mask window.
    mask, = [r for r in kids(radio, "fp_rect") if field(r, "layer")[1] == "F.Mask"]
    x0, y0 = field(mask, "start")[1:]
    x1, y1 = field(mask, "end")[1:]
    x, y = mm(ux - y1), mm(uy + x0)
    assert mm(x1 - x0) == mm(y1 - y0) == 13
    corners = {(mm(x + dx), mm(y + dy)) for dx in (0, 13) for dy in (0, 13)}
    windows = [{(mm(int(a) / 1e6), mm(56 - int(b) / 1e6))
                for a, b in re.findall(r"X(-?\d+)Y(-?\d+)D0[12]\*", region)}
               for region in re.findall(r"G36\*(.*?)G37\*", data(".gts"), re.S)]
    # KiCad can insert collinear vertices on a straight mask edge.
    window, = [points for points in windows if corners <= points]
    assert all((a in (x, x + 13) and y <= b <= y + 13) or
               (b in (y, y + 13) and x <= a <= x + 13) for a, b in window)
    return (f'<g data-n="GND" data-p="U2 thermal window">'
            f'<rect x="{x}" y="{y}" width="13" height="13" fill="{color["GND"]}" '
            'stroke="#bcdae5" stroke-width=".115" stroke-dasharray=".5 .32"/>'
            f'<text x="{x+6.5}" y="{y+6.5}" text-anchor="middle" dominant-baseline="central" '
            'style="font:bold 1px Arial" fill="#e0eff4">GND</text></g>')


def layer(ext, side):
    raw = data(ext)
    assert "%FSLAX46Y46*%" in raw and "%MOMM*%" in raw and "%LPC*%" not in raw
    aps = {}
    for code, kind, param in re.findall(r"%ADD(\d+)(C|RoundRect),([\d.X-]+)\*%", raw):
        values = list(map(float, param.split("X")))
        if kind == "C":
            aps[code] = (values[0], values[0], values[0] / 2)
        else:
            r, *corners, angle = values
            assert angle == 0
            aps[code] = (
                mm(2 * (r + max(map(abs, corners[::2])))),
                mm(2 * (r + max(map(abs, corners[1::2])))),
                r,
            )
    radio_flashes = {}
    regions = []
    traces = []
    pads = []
    flashes = []
    strokes = Counter()
    net = pin = poly = prev = None
    for row in raw.split("G04 APERTURE END LIST*")[1].splitlines():
        if row.startswith("%TO.N,"):
            net = clean(row[6:-2].lstrip("/"))
        elif row.startswith("%TO.P,"):
            pin = ".".join(row[6:-2].split(",")[:2])
        elif row == "%TD*%":
            net = pin = None
        elif row == "G36*":
            poly = []
        elif row == "G37*":
            assert net in ("GND", "3V3", "PI_5V", "RF_5V")
            coords = " ".join(f"{a},{b}" for a, b in poly)
            regions.append(
                f'<path class="zone" data-n="{net}" fill="{color[net]}" fill-rule="evenodd" d="M{coords}Z"/>'
            )
            poly = None
        elif m := re.fullmatch(r"D(\d+)\*", row):
            w, h, r = aps[m[1]]
        elif m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([123])\*", row):
            x, y = int(m[1]) / 1e6, mm(56 - int(m[2]) / 1e6)
            if poly is not None:
                assert m[3] in "12"
                poly.append((x, y))
            elif m[3] == "3":
                pin = pin or header.get((x, y))
                if pin:
                    nets[net].add(pin)
                else:
                    assert w == h == 0.65
                    flashes.append((round(x, 3), round(y, 3)))
                name = pin or "Via"
                border = ""
                if name.startswith("U2."):
                    assert side == "F.Cu" and name not in radio_flashes
                    radio_flashes[name] = (mm(x), y, w, h, net)
                    if net == "GND":
                        border = ' stroke="#d4eaf0" stroke-width=".14"'
                pads.append(
                    f'<rect x="{mm(x - w / 2)}" y="{mm(y - h / 2)}" width="{w}" height="{h}" rx="{r}" fill="{color[net]}" data-n="{net}" data-p="{name}"{border}/>'
                )
                if name.startswith("U2."):
                    ink = "#ffffff" if net == "GND" else "#102830"
                    pads.append(
                        f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central" '
                        f'style="font:bold 1.08px Arial" fill="{ink}" data-n="{net}" '
                        f'pointer-events="none">{name.split(".")[1]}</text>'
                    )
                pin = None
            elif m[3] == "1":
                assert prev and w == h
                strokes[net, prev, (x, y), w] += 1
                traces.append(
                    f'<path data-n="{net}" d="M{prev[0]},{prev[1]} L{x},{y}" stroke="{color[net]}" stroke-width="{w}" stroke-linecap="round"/>'
                )
            prev = (x, y)
        else:
            assert row in ("", "G01*", "M02*") or row.startswith(("%TO.C,", "%TA.", "%TD.")), row
    assert sorted(flashes) == sorted((x, y) for x, y, d in holes if d == 0.3)
    expected = Counter(
        (field(t, "net")[1].lstrip("/"), loc(t, "start"), loc(t, "end"), field(t, "width")[1])
        for t in kids(board, "segment")
        if field(t, "layer")[1] == side
    )
    assert radio_flashes == (expected_radio if side == "F.Cu" else {})
    if radio_flashes:
        print("U2 L1 pads verified", Counter(a[-1] for a in radio_flashes.values()))
    assert expected == strokes, (side, expected - strokes, strokes - expected)
    print(
        side,
        len(traces),
        "verified tracks,",
        len(regions),
        "regions,",
        len(pads) - len(flashes) - len(radio_flashes),
        "pads",
    )
    return (
        f'<svg viewBox="0 0 65 56"><path d="{outline_path}" fill="#0e202a" fill-rule="evenodd"/>'
        + "".join(regions)
        + (exposed_ground() if radio_flashes else "")
        + "".join(traces + pads)
        + '<g pointer-events="none">'
        + holes_svg
        + "</g></svg>"
    )


rows = []
for i, (ext, name, title) in enumerate(
    [
        (".gtl", "F.Cu", "Front"),
        (".g1", "In1.Cu", "Ground plane"),
        (".g2", "In2.Cu", "Power plane"),
        (".gbl", "B.Cu", "Rear · aligned to front"),
    ]
):
    rows.append(f"<section><h2>L{i + 1} &nbsp; {title}</h2>" + layer(ext, name) + "</section>")
legend = "".join(
    f'<button data-n="{n}"><i style="background:{c}"></i>{n}</button>' for n, c in color.items()
)
template = (docs / "fit/layers.html").read_text()
html = (
    template.replace("@@rows@@", "".join(rows))
    .replace("@@legend@@", legend)
    .replace("@@pins@@", json.dumps({k: sorted(v) for k, v in nets.items()}))
)
dest = out / "Copper.html"
dest.write_text(html)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    pg = browser.new_page(viewport={"width": 1460, "height": 1650}, device_scale_factor=2.5)
    pg.goto(dest.as_uri())
    pg.locator("#sheet").screenshot(path=out / "Copper.png")
    pg.locator("#single").select_option("0")
    assert pg.locator('rect[data-p^="U2."]:visible').count() == 18
    for net, count in [("GND", 7), ("NC", 2)]:
        assert pg.locator(f'rect[data-p^="U2."][data-n="{net}"]:visible').count() == count
    pg.locator("#sheet").screenshot(path=out / "L1.png")
    pg.locator("#reset").click()
    pg.locator("#planes").uncheck()
    assert pg.locator(".zone:visible").count() == 0
    pg.locator("#planes").check()
    pg.locator("#invert").check()
    pg.locator("#sheet").screenshot(path=out / "Copper-Inverted.png")
    pg.locator("#invert").uncheck()
    pg.locator('button[data-n="SCK"]').click()
    assert (
        "J1.23" in pg.locator("#readout").inner_text()
        and "U2.12" in pg.locator("#readout").inner_text()
    )
    pg.locator("#single").select_option("3")
    assert pg.locator("section:visible").count() == 1
    pg.locator("#reset").click()
    assert pg.locator("section:visible").count() == 4
    browser.close()
image = Image.open(out / "Copper.png")
image.thumbnail((1480, 1550), Image.Resampling.LANCZOS)
image.save(out / "Copper-preview.png")
