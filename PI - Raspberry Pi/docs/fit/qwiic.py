"""Plot the Qwiic routes from layers.py over the actual L3 polygons, viewed from above."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image
from playwright.sync_api import sync_playwright

docs = Path(__file__).resolve().parents[1]
out = docs / "routing"
source = (out / "Copper.html").read_text()
maps = [ET.fromstring(m) for m in re.findall(r'<svg viewBox="0 0 65 56">.*?</svg>', source, re.S)]
front, _, power, rear = maps
signals = {"SDA": "#78efff", "SCL": "#ffdf5b", "RESET": "#ddb0ff", "IRQ": "#ffffff"}
planes = {"PI_5V": "#ff826b", "3V3": "#266e68"}
# Draw the signals above the planes. The holes and exposed endpoints go on top.
holes = power.find('g')
power.remove(holes)
for node in power:
    net = node.get('data-n')
    if node.tag == 'rect':
        node.set('fill', signals.get(net, planes.get(net, '#719593')))
    elif node.get('class') == 'zone':
        node.set('fill', planes[net])
for side in [rear, front]:
    for node in side.findall('path'):
        name = node.get('data-n')
        if name not in signals or node.get('class') == 'zone':
            continue
        node.set('stroke', signals[name])
        if side is front:
            node.set('stroke-dasharray', '.68 .48')
        power.append(node)
for node in front.findall('rect'):
    name = node.get('data-n')
    if name in signals:
        node.set('fill', signals[name])
        power.append(node)
power.append(holes)
overlay = ET.tostring(power, encoding="unicode")
assert overlay.count('data-p="J2.3"') == 1 and overlay.count('data-p="J2.4"') == 1
im = Image.open(docs / 'front.png').convert('RGBA')
im = im.crop(im.getchannel('A').point(lambda k: 255 if k >= 178 else 0).getbbox())
buf = BytesIO()
im.save(buf,'PNG')
image = b64encode(buf.getvalue()).decode()
html = """<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;color:#102f3a;font:22px Arial,sans-serif}
main{width:1640px;padding:36px 46px 38px}
header,footer{display:flex;align-items:center;gap:32px}
header{justify-content:space-between;border-bottom:2px solid #b5cdcf;padding-bottom:20px}
h1{font-size:40px;margin:0;letter-spacing:-.8px}strong{color:#126a66;font-size:26px}
article{display:grid;grid-template-columns:1fr 1fr;gap:44px}h2{font-size:26px;margin:24px 0 15px}
img,svg{display:block;width:100%;aspect-ratio:65/56}
footer{margin-top:26px}i{display:inline-block;width:19px;height:19px;vertical-align:-2px;
border-radius:3px;border:1px solid #59818e;margin-right:9px}
</style><main><header><h1>RESOWares Botaurus-PI</h1><strong>Qwiic and radio control</strong></header>"""
html += f"""<article><div><h2>Front assembly</h2><img src="data:image/png;base64,{image}"></div>
<div><h2>L3 power planes with L4 and L1 traces</h2>{overlay}</div></article><footer>"""
for key, col in (planes | signals).items():
    name = {"PI_5V":"Pi 5 V", "3V3":"3.3 V"}.get(key,key)
    html += f'<span><i style="background:{col}"></i>{name}</span>'
html += '<span style="margin-left:auto">Solid traces on L4 &nbsp; · &nbsp; Dashed traces on L1</span></footer></main>'
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width":1640,"height":1080}, device_scale_factor=2)
    page.set_content(html)
    page.locator("main").screenshot(path=out / "Qwiic.png")
    browser.close()
