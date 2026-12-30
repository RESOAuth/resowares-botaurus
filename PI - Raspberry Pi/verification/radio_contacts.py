"""Show nominal and extended NiceRF contact projections over the packaged PI Gerbers.
Rebuild docs/fit/layers.py first. The 2.00 mm allowance is specific to Botaurus.
"""
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

board = Path(__file__).resolve().parents[1]
source = (board / 'docs/routing/Copper.html').read_text()
front = re.findall(r'<svg viewBox="0 0 65 56">.*?</svg>', source, re.S)[0]
gold = '#ffe279'


def panel(number):
    svg = ET.fromstring(front)
    top = number == 7
    for obj in list(svg):
        if obj.tag == 'text':
            svg.remove(obj)
        if obj.tag == 'rect' and obj.get('data-p', '').startswith('U2.'):
            obj.set('stroke', '#f1fcff')
            obj.set('stroke-width', '.019')
    pad = svg.find(f"rect[@data-p='U2.{number}']")
    assert float(pad.get('height')) == 3.3 and float(pad.get('width')) == 1.6
    x = float(pad.get('x')) + .8
    y = float(pad.get('y')) + 1.65
    assert (round(x, 4), round(y, 3)) == {7:(18.1422, 22.15), 15:(29.9289, 42.85)}[number]
    svg.set('viewBox', f'{x-2.60} {20.10 if top else 39.46} 5.20 5.40')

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
    edge = 22 if top else 43
    tip = edge + (2 if top else -2)
    outline = ET.SubElement(svg, 'rect', x=str(x-.8), y=str(min(edge,tip)),
                            width='1.6', height='2', fill=gold, stroke=gold)
    outline.set('stroke-width', '.023')
    outline.set('fill-opacity', '.12')
    outline.set('stroke-dasharray', '.08 .035')
    ink = '#ffffff' if top else '#0b2330'
    centre_y = (edge + tip) / 2
    label(x, centre_y-.18, f'U2.{number}', ink)
    label(x, centre_y+.15, 'GND' if top else 'MOSI', ink)
    if top:
        # Find the flat SCK run just under the ground contact.
        traces = []
        for t in svg.findall('path'):
            if t.get('data-n') != 'SCK':
                continue
            match = re.fullmatch(r'M([.\d]+),([.\d]+) L([.\d]+),([.\d]+)', t.get('d'))
            if match:
                ax, ay, bx, by = map(float, match.groups())
                if ay == by and min(ax,bx) < x < max(ax,bx) and ay > tip:
                    traces.append((ay,float(t.get('stroke-width'))))
        centre, width = min(traces)
        boundary = centre - width/2
        anchor = x
        label(x, centre, 'SCK', '#112a36', .16)
    else:
        # Show the ground annulus even where it merges into the ground pour.
        vias = []
        for t in svg.findall('rect'):
            if t.get('data-p') == 'Via' and t.get('data-n') == 'GND':
                r = float(t.get('width'))/2
                vx, vy = float(t.get('x')) + r, float(t.get('y')) + r
                if abs(vx-x) < .8 and vy < tip:
                    vias.append((vy+r, vx, vy, r))
        boundary, anchor, vy, r = max(vias)
        assert any(abs(float(c.get('cx'))-anchor)<1e-6 and abs(float(c.get('cy'))-vy)<1e-6
                   and float(c.get('r')) == .15 for c in svg.iter('circle'))
        ring = ET.SubElement(svg, 'circle', cx=str(anchor), cy=str(vy), r=str(r),
                             fill='none', stroke='#f1fcff')
        ring.set('stroke-width', '.014')
    gap = abs(tip-boundary)
    assert abs(gap-(.525 if top else .555)) < 1e-6
    line(anchor-.25, boundary, anchor+.25, boundary)
    line(anchor-.25, tip, anchor+.25, tip)
    line(anchor, boundary, anchor, tip)
    label(anchor, (tip+boundary)/2, f'{gap:.3f}', 'white', .17).set(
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
<section><article><h2>Ground pad 7 and SCK</h2>'''+panel(7)+'''
<p>0.525 mm from the limit to the clock trace.</p></article>
<article><h2>MOSI pad 15 and ground via</h2>'''+panel(15)+'''
<p>0.555 mm to the via ring and 0.730 mm to the drill.</p></article></section>
<footer>Front copper &nbsp;·&nbsp; All 18 lands extend 1.80 mm beneath the radio and 1.50 mm outside. The dashed outline allows an extra 0.20 mm.</footer></main>'''
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width':1060, 'height':820}, device_scale_factor=2)
    page.set_content(content)
    page.locator('main').screenshot(path=board/'verification/radio-contacts.png')
    browser.close()
