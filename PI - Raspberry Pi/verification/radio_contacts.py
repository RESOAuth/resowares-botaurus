"""Measure the two limiting PI radio clearances on the saved front copper."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

board = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(board.parent / 'tools/sma'))
from copper import SOURCES, svg as copper_svg, pads, sx, g, kids, ref, v, net

pcb = sx.loads(SOURCES['PI'].read_text())
front = copper_svg(pcb, 'PI', 0).replace(' xmlns="http://www.w3.org/2000/svg"', '')
gold = '#ffe279'


def panel(number):
    svg = ET.fromstring(front)
    trace = number == 16
    for obj in list(svg):
        if obj.tag == 'text':
            svg.remove(obj)
    (x, y, bounds), = [(a, b, shape.bounds) for f,p,a,b,shape in pads(pcb)
                       if ref(f) == 'U2' and int(p[1]) == number]
    assert round(bounds[2]-bounds[0], 4) == 1.6 and round(bounds[3]-bounds[1], 4) == 3.3
    svg.set('viewBox', f'{x-2.60} {y-3.39} 5.20 5.40')

    def line(x0, y0, x1, y1):
        el = ET.SubElement(svg, 'path', d=f'M{x0},{y0} L{x1},{y1}', stroke='white')
        el.set('stroke-width', '.014')

    def label(cx, cy, msg, colour, size=.20):
        style = f'font:600 {size}px Arial;text-anchor:middle;dominant-baseline:central'
        el = ET.SubElement(svg, 'text', x=str(cx), y=str(cy), style=style, fill=colour)
        el.text = msg
        return el

    # The contacts start at the module edge. Carrier copper projects
    # 1.50 mm beyond the edge and 1.80 mm inside it. Check to 2.00 mm.
    edge = y + .15
    tip = edge - 2
    outline = ET.SubElement(svg, 'rect', x=str(x-.8), y=str(min(edge,tip)),
                            width='1.6', height='2', fill=gold, stroke=gold)
    outline.set('stroke-width', '.023')
    outline.set('fill-opacity', '.12')
    outline.set('stroke-dasharray', '.08 .035')
    ink = '#0b2330'
    centre_y = (edge + tip) / 2
    label(x, centre_y-.18, f'U2.{number}', ink)
    label(x, centre_y+.15, 'MISO' if trace else 'SCK', ink)
    # Both limiting gaps run from the right edge of the contact.
    start = x + .8
    if trace:
        segment, = [t for t in kids(pcb,'segment') if net(t) == 'NSS'
                    and v(t,'layer') == 'F.Cu' and g(t,'start')[1] == g(t,'end')[1]
                    and min(g(t,'start')[2],g(t,'end')[2]) < centre_y < max(g(t,'start')[2],g(t,'end')[2])]
        boundary = g(segment,'start')[1] - v(segment,'width')/2
        anchor = centre_y
        label(g(segment,'start')[1], y-2.39, 'NSS', 'white', .17)
        stop = '0.597'
    else:
        via = min((t for t in kids(pcb,'via') if net(t)=='GND'
                   and tip <= g(t,'at')[2] <= edge and g(t,'at')[1] > start),
                  key=lambda t:g(t,'at')[1])
        vx, anchor = g(via,'at')[1:3]
        r = v(via,'size') / 2
        boundary = vx - r
        ring = ET.SubElement(svg, 'circle', cx=str(vx), cy=str(anchor), r=str(r),
                             fill='none', stroke='#f1fcff')
        ring.set('stroke-width', '.014')
        label(vx, anchor+.56, 'GND', 'white', .17)
        stop = '0.583'
    gap = boundary - start
    assert f'{gap:.3f}' == stop and gap >= .50
    line(start, anchor-.19, start, anchor+.19)
    line(boundary, anchor-.19, boundary, anchor+.19)
    line(start, anchor, boundary, anchor)
    label((start+boundary)/2, anchor-.18, f'{gap:.3f}', 'white', .17).set(
        'style', 'font:bold .17px Arial;text-anchor:middle;dominant-baseline:central;'
                 'paint-order:stroke;stroke:#102a38;stroke-width:.063')
    return ET.tostring(svg, encoding='unicode')


content = '''<!doctype html><meta charset="utf-8"><style>
body{margin:0;font:18px Arial,sans-serif;color:#123241;background:white}
main{width:1000px;padding:28px 30px}
header,section,span{display:flex;gap:20px;align-items:center}
header{margin-bottom:24px}h1{font-size:24px;letter-spacing:-.4px;margin:0 auto 0 0}
span{font-size:16px;gap:8px}i{width:21px;height:14px;border-radius:2px;display:inline-block}
article{flex:1;min-width:0}svg{width:100%;border-radius:6px;display:block}
h2{font-size:20px;margin:0 0 10px}p{margin:10px 0 0;font-size:17px}
footer{border-top:1px solid #c9d7db;padding-top:14px;margin-top:20px;font-size:16px;color:#415d66}
</style><main><header><h1>Botaurus-PI &nbsp;·&nbsp; Radio clearance</h1>
<span><i style="background:#426778;border:2px solid #c5e1ef"></i>Carrier land</span>
<span><i style="background:#636e60;border:2px dashed #ffcf4c"></i>2.00 mm inboard limit</span></header>
<section><article><h2>MISO pad 16 and NSS</h2>'''+panel(16)+'''
<p>0.597 mm to NSS. Pad 17 has the same gap to SCK.</p></article>
<article><h2>SCK pad 12 and ground via</h2>'''+panel(12)+'''
<p>0.583 mm to the via ring and 0.758 mm to the drill.</p></article></section>
<footer>Front copper &nbsp;·&nbsp; All 18 lands extend 1.80 mm beneath the radio and 1.50 mm outside. The dashed outline allows an extra 0.20 mm.</footer></main>'''
with sync_playwright() as pw:
    chrome = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    browser = pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None)
    page = browser.new_page(viewport={'width':1060, 'height':820}, device_scale_factor=2)
    page.set_content(content)
    page.locator('main').screenshot(path=board/'verification/radio-contacts.png')
    browser.close()
