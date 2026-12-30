"""Pair the KiCad bare board with the RF_EN route from the four packaged copper plots."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import math
import re
import xml.etree.ElementTree as ET

from PIL import Image
from playwright.sync_api import sync_playwright

docs = Path(__file__).resolve().parents[1]
out = docs / "routing"
source = (out / "Copper.html").read_text()
front, _, power, rear = [ET.fromstring(m) for m in re.findall(
    r'<svg viewBox="0 0 65 56">.*?</svg>', source, re.S
)]
# All four Gerbers use the front viewpoint. Use the L3 plot as a reference
# for the GPIO5 launch, retaining the original track widths and drill sizes.
window = (30.0, 0, 25.9, 26.1)
x, y, w, h = window
power.set("viewBox", " ".join(map(str, window)))
holes = power.find("g")
power.remove(holes)
fills = {"PI_5V": "#a44837", "3V3": "#145e5b"}
for el in power:
    if el.get("class") == "zone":
        el.set("fill", fills[el.get("data-n")])
    elif el.get("data-n") != "RF_EN":
        el.set("opacity", ".56")
front_col, rear_col = "#f7fbff", "#ffda62"
# Include both L1 power nets, including the input fill, exposed radio land and its bypass.
# This makes it possible to inspect the whole path around U2.1.
for el in front:
    net = el.get("data-n")
    pin = el.get("data-p", "")
    if net in ("PI_5V", "RF_5V") and el.tag in ("path", "rect"):
        el.set("stroke" if "stroke" in el.attrib else "fill",
               "#ff976d" if net == "PI_5V" else "#ff94b3")
    elif net == "3V3" and el.tag == "path":
        el.set("stroke", "#82cdb7")
    elif el.tag == "rect" and pin.startswith(("R2.", "R3.", "R6.", "U3.", "C", "U2.")):
        el.set("fill", "#82cdb7" if net == "3V3" else "#458183")
    else:
        continue
    power.append(el)

def trace(board, colour):
    length = 0
    for el in board.findall("path"):
        if el.get("data-n") != "RF_EN":
            continue
        assert el.get("stroke-width") == "0.25"
        a, b = (tuple(map(float, pair.split(","))) for pair in el.get("d")[1:].split(" L"))
        length += math.dist(a, b)
        el.set("stroke", colour)
        power.append(el)
    return length

lf = trace(front, front_col)
lr = trace(rear, rear_col)
pads = [el for el in front.findall("rect") if el.get("data-n") == "RF_EN"]
assert sorted(el.get("data-p") for el in pads) == ["J1.29", "R2.2", "R3.1", "U3.3", "Via"]
for el in pads:
    el.set("fill", front_col)
    power.append(el)
# Identify the ground stitch between the module's GND and VCC lands.
def centre(el):
    return float(el.get("x")) + float(el.get("width")) / 2, float(el.get("y")) + float(el.get("height")) / 2

vcc, gnd = [centre(front.find(f'rect[@data-p="U2.{pin}"]')) for pin in (1, 2)]
mid = ((vcc[0] + gnd[0]) / 2, gnd[1])
stitch, = [el for el in front.findall('rect[@data-p="Via"]')
           if el.get("data-n") == "GND" and math.dist(centre(el), mid) < .001]
stitch.set("fill", "#8ce2d4")
power.append(stitch)
power.append(holes)
ET.SubElement(power, "text", x=str(gnd[0]), y=str(gnd[1]), fill="white",
              style="font:bold .64px Arial;text-anchor:middle;dominant-baseline:central").text = "2"
for px, py, label in [(45.14, 6.92, "J1.29   GPIO5"), (49.05, 15.98, "R2"),
                      (46.75, 15.98, "R3"), (31.65, 20.09, "U3.3   ON"), (43.0, 22.55, "VCC")]:
    ET.SubElement(power, "text", x=str(px), y=str(py), fill="white",
                  style="font: bold 0.84px Arial;paint-order:stroke;stroke:#102c38;stroke-width:.09").text = label
overlay = ET.tostring(power, encoding="unicode")
board = Image.open(docs / "bare.png").convert("RGBA")
board = board.crop(board.getchannel("A").point(lambda v: 255 if v >= 178 else 0).getbbox())
buf = BytesIO()
board.crop(tuple(round(v) for v in (x*board.width/65, y*board.height/56,
           (x+w)*board.width/65, (y+h)*board.height/56))).save(buf, "PNG")
data = b64encode(buf.getvalue()).decode()
html = f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;color:#102f3a;font:22px Arial,sans-serif}}
main{{width:1520px;padding:34px 40px 32px}}
header,footer{{display:flex;align-items:baseline;justify-content:space-between}}
header{{border-bottom:2px solid #b5cdcf;padding-bottom:20px;margin-bottom:24px}}
h1{{font-size:40px;margin:0;letter-spacing:-.8px}}
strong{{color:#126a66;font-size:27px}}
article{{display:grid;grid-template-columns:1fr 1fr;gap:32px}}
h2{{font-size:25px;margin:0 0 15px}}
svg,img{{display:block;width:100%;aspect-ratio:{w}/{h}}}
footer{{gap:28px;justify-content:flex-start;margin-top:25px}}
i{{display:inline-block;width:19px;height:19px;margin-right:9px;vertical-align:-3px;border-radius:3px;border:1px solid #8ca6b0}}
</style><main><header><h1>RESOWares Botaurus-PI</h1><strong>RF EN &nbsp; / &nbsp; GPIO5</strong></header>
<article><div><h2>Bare PCB</h2><img src="data:image/png;base64,{data}"></div>
<div><h2>Enable and supply routing</h2>{overlay}</div></article>
<footer><span><i style="background:{front_col}"></i>L1 &nbsp; {lf:.2f} mm</span>
<span><i style="background:{rear_col}"></i>L4 &nbsp; {lr:.2f} mm</span>
<span><i style="background:{fills['PI_5V']}"></i>Pi 5 V · L3</span>
<span><i style="background:#ff976d"></i>Pi 5 V · L1</span>
<span><i style="background:#ff94b3"></i>Radio 5 V · L1</span>
<span><i style="background:{fills['3V3']}"></i>3.3 V · L3</span>
<span style="margin-left:auto">0.25 mm trace &nbsp; · &nbsp; 1 via</span></footer></main>"""
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width":1600, "height":900}, device_scale_factor=2)
    page.set_content(html)
    page.locator("main").screenshot(path=out / "RF-EN.png")
    browser.close()
print(f'RF_EN L1 {lf:.2f} mm, L4 {lr:.2f} mm. Total planar length {lf+lr:.2f} mm.')
