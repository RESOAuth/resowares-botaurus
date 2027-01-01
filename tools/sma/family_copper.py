"""Draw the three saved boards at one scale, looking through the front face."""
from html import escape
from pathlib import Path
import re
import shutil
from xml.etree import ElementTree

from PIL import Image
from playwright.sync_api import sync_playwright

from copper import DIMS, LAYERS, PALETTE, SOURCES, g, svg, sx

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 370, 292
COLUMNS = {"XQ": 24, "OL": 119, "PI": 280.5}
ROWS = ("Front", "Inner", "Inner", "Rear")
KEY = [
    ("GND", "GND"), ("3V3", "3.3 V"), ("PI_5V", "5 V in"), ("RF_VCC", "Radio VCC"), ("SW_IN", "SW in"),
    ("SCK", "SCK"), ("MOSI", "MOSI"), ("MISO", "MISO"), ("NSS", "NSS"),
    ("BUSY", "BUSY"), ("IRQ", "IRQ"), ("RESET", "RESET"), ("CE", "CE"),
    ("RF_EN", "RF EN"), ("SDA", "SDA"), ("SCL", "SCL"), ("ID_SD", "ID SD"),
    ("ID_SC", "ID SC"), ("WP", "WP"), ("P2", "P2"), ("P3", "P3"),
]


def label(x, y, value, size, weight=400, anchor="start", colour="#163540"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{colour}">{escape(value)}</text>')


def board_art(board, key, index, top):
    w, h = DIMS[key]
    x0, y1 = g(g(board, "setup"), "aux_axis_origin")[1:]
    source = svg(board, key, index)
    art = source[source.index(">") + 1:-6]
    left = COLUMNS[key]
    if key == "PI":
        transform = f"translate({left} {top})"
    else:
        # Turn both long carriers clockwise. Keep the L1 pad numbers upright.
        transform = f"translate({left+h} {top+(56-w)/2}) rotate(90)"
        art = re.sub(r'<text class="label" x="([^"]+)" y="([^"]+)"',
                     lambda m: m[0] + f' transform="rotate(-90 {m[1]} {float(m[2])-.22})"', art)
    return (f'<g id="{key}-L{index+1}" transform="{transform} translate({-x0} {h-y1})">'
            f'<title>Botaurus-{key}  {LAYERS[index]}</title>{art}</g>')


def sheet():
    boards = {k: sx.loads(SOURCES[k].read_text()) for k in COLUMNS}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        'font-family="Arial,DejaVu Sans,sans-serif">',
        '<title>RESOWares Botaurus v0.1 - four copper layers</title>',
        '<rect width="100%" height="100%" fill="white"/>',
        label(6, 10.5, "RESOWares Botaurus", 6.6, 700),
        label(77, 10.5, "v0.1", 4.1, 400, colour="#476673"),
        label(364, 10.3, "All four layers viewed from the front at the same scale", 3.9, 400, "end"),
        '<path d="M6,15H364" stroke="#a8bcc3" stroke-width=".32"/>',
    ]
    for key, x in COLUMNS.items():
        w, h = DIMS[key]
        if key != "PI":
            w, h = h, w
        parts.append(label(x, 23.5, "Botaurus-" + key, 4.6, 700))
        parts.append(label(x+w, 23.5, ("L3 GND" if key == "PI" else "L2 GND") + f"   /   {w:g} × {h:g} mm", 3.4, 400, "end", "#476673"))
    for i, name in enumerate(ROWS):
        top = 28 + 62*i
        parts.append(label(6, top+27.7, f"L{i+1}", 5.5, 700))
        parts.append(label(6, top+33, name, 3.65, colour="#476673"))
        parts.extend(board_art(boards[k], k, i, top) for k in COLUMNS)
        if i < 3:
            parts.append(f'<path d="M6,{top+59}H364" stroke="#d8e2e5" stroke-width=".22"/>')
    parts.append('<rect x="6" y="276" width="358" height="11" rx="1.7" fill="#102733"/>')
    x = 9.5
    for (net, desc), step in zip(KEY, (17,17,17,24,16,16,18,18,16,18,14,20,14,20,16,15,18,18,13,13,13), strict=True):
        parts.append(f'<rect x="{x}" y="280" width="4" height="3" rx=".65" fill="{PALETTE[net]}"/>')
        parts.append(label(x+5.2, 282.65, desc, 3.15, 700, colour="white"))
        x += step
    parts.append("</svg>")
    source = "".join(parts)
    ElementTree.fromstring(source)
    return source


def export():
    source = sheet()
    (HERE / "Copper-family.svg").write_text(source, encoding="utf-8")
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(mac) if mac.exists() else shutil.which("chromium"))
        for scale, density, suffix in [(5, 1, "-preview"), (7, 4, "")]:
            page = browser.new_page(viewport={"width": WIDTH*scale, "height": HEIGHT*scale},
                                    device_scale_factor=density)
            page.set_content('<style>body{margin:0}svg{display:block;width:100vw;height:100vh}</style>'+source)
            assert page.locator("svg > g").count() == 12
            assert page.locator("text.label").count() == 3 * 18
            target = HERE / f"Copper-family{suffix}.png"
            page.screenshot(path=str(target), timeout=120000)
            with Image.open(target) as png:
                assert png.size == (WIDTH*scale*density, HEIGHT*scale*density)
                print(target.name, png.size, flush=True)
            page.close()
        browser.close()


if __name__ == "__main__":
    export()
