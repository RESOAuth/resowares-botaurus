"""Build a PI front view with registered detail from the copper viewer after layers.py."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import re

from PIL import Image
from playwright.sync_api import sync_playwright

docs = Path(__file__).resolve().parents[1]
plots = docs / "routing"
layers = re.findall(r'<svg viewBox="0 0 65 56">.*?</svg>', (plots / "Copper.html").read_text(), re.S)
assert len(layers) == 4
front = Image.open(docs / "front.png").convert("RGBA")
front = front.crop(front.getchannel("A").point(lambda p: 255 if p >= 178 else 0).getbbox())
buf = BytesIO()
front.save(buf, "PNG")
data = b64encode(buf.getvalue()).decode()
l1 = layers[0].replace("0 0 65 56", "28 6.5 37 17.4")
l3 = layers[2].replace("0 0 65 56", "5 0 39.5 17.25")
assert l3.count('data-n="PI_5V" data-p="Via"') == 4
# Both copper views use the front viewpoint. Only the front ground pour is hidden.
page = """<!doctype html><html lang="en"><style>
*{box-sizing:border-box}body{font-family:Arial,sans-serif;margin:0;color:#102f3a}
main{width:1640px;padding:40px 48px 34px}
header,footer{display:flex;align-items:baseline;justify-content:space-between}
header{border-bottom:2px solid #b5cdcf;padding-bottom:22px;margin-bottom:28px}
h1{font-size:41px;margin:0;letter-spacing:-.8px}strong{font-size:24px;color:#126a66}
article{display:grid;grid-template-columns:1.13fr 1fr;gap:44px}
h2{font-size:25px;margin:0 0 14px}
svg,img{display:block;width:100%}section+section{margin-top:23px}
section:first-child svg .zone[data-n="GND"]{display:none}svg{background:#0e202a}
svg [data-n=PI_5V]{fill:#ff775d}svg [data-n=RF_5V]{fill:#ffb5cf}
svg [data-n="3V3"]{fill:#32ae95}
svg path:not(.zone)[data-n=PI_5V]{stroke:#ff775d}
svg path:not(.zone)[data-n=RF_5V]{stroke:#ffb5cf}
svg path:not(.zone)[data-n="3V3"]{stroke:#32ae95}
footer{margin-top:28px;font-size:22px;gap:30px;justify-content:flex-start}
i{display:inline-block;width:19px;height:19px;vertical-align:-2px;margin-right:9px;border-radius:3px}
p{font-size:22px;margin:20px 0 0;line-height:1.45;color:#315466}
</style><main><header><h1>RESOWares Botaurus-PI</h1><strong>v0.1 &nbsp; / &nbsp; 65 × 56 mm</strong></header>"""
page += f"""<article><div><h2>Front assembly</h2><img src="data:image/png;base64,{data}">
<p>C2 is fitted with 100 µF. C5 and C6 are empty.<br>
C1 sits beside C2 on a short branch from the straight VCC feed.</p></div><div>
<section><h2>L1 &nbsp; Switch, radio supply and ID EEPROM</h2>{l1}</section>
<section><h2>L3 &nbsp; Pi supply and four feed vias</h2>{l3}</section>
</div></article><footer>"""
for label, color in [("Pi 5 V","#ff775d"), ("Switched 5 V","#ffb5cf"), ("3.3 V","#32ae95"),
                     ("Ground","#426778"), ("ID_SD","#ae93ff"), ("ID_SC","#46e1d0")]:
    page += f'<span><i style="background:{color}"></i>{label}</span>'
page += "</footer></main></html>"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    pg = browser.new_page(viewport={"width":1640,"height":1180}, device_scale_factor=2)
    pg.set_content(page)
    pg.locator("main").screenshot(path=plots / "Power.png")

    # Show the same area of the bare board and the front Gerber at equal scale.
    bare = Image.open(docs / "bare.png").convert("RGBA")
    bare = bare.crop(bare.getchannel("A").point(lambda p: 255 if p >= 178 else 0).getbbox())
    def detail(image):
        w, h = image.size
        buf = BytesIO()
        image.crop(tuple(round(a) for a in (27.0*w/65, 6*h/56, 57.55*w/65, 24.8*h/56))).save(buf, "PNG")
        return b64encode(buf.getvalue()).decode()

    png = detail(bare)
    copper = layers[0].replace("0 0 65 56","27 6 30.55 18.8")
    html = page[:page.index("<main>")] + """<style>
    main{width:1240px;padding:32px 38px 28px}
    article{display:grid;grid-template-columns:1fr 1fr;gap:26px}
    section+section{margin-top:0}
    img,svg{width:100%;aspect-ratio:30.55/18.8} .zone[data-n="GND"]{display:none}
    h1{font-size:33px}strong{font-size:21px}h2{font-size:22px}
    footer{font-size:20px}
    </style><main><header><h1>RESOWares Botaurus-PI</h1><strong>Radio supply</strong></header>"""
    html += f"""<article><section><h2>Front pads</h2><img src="data:image/png;base64,{png}"></section>
    <section><h2>Front copper</h2>{copper}</section></article>
    <footer><span><i style="background:#ff775d"></i>Pi 5 V</span>
    <span><i style="background:#ffb5cf"></i>Switched 5 V</span>
    <span><i style="background:#32ae95"></i>3.3 V</span>
    <span><i style="background:#426778"></i>Ground pads</span>
    <span style="margin-left:auto">C2 fitted &nbsp; · &nbsp; C5 and C6 empty</span></footer></main></html>"""
    pg.set_content(html)
    pg.locator("main").screenshot(path=plots / "VCC.png")
    pg.set_content(html.replace("Front pads", "Front assembly").replace(png, detail(front)))
    pg.locator("main").screenshot(path=plots / "VCC-fitted.png")
    # Same field of view as the orthographic KiCad detail in render.py.
    # Retain the ground fill on the copper side so the clearance is visible.
    assert l1.count('data-n="PI_5V" data-p="Via"') == 4
    assert 'class="zone" data-n="PI_5V"' in l1
    front_detail = b64encode((plots / 'Switch-bare.png').read_bytes()).decode()
    local = layers[0].replace("0 0 65 56", "23.14 11.47 13.06 13.06")
    pair = html.replace(png, front_detail).replace(copper, local)
    pair = pair.replace("30.55/18.8", "1").replace("Radio supply", "5 V switch input")
    pair = pair.replace("Front pads", "Bare PCB").replace("Front copper", "L1 &nbsp; Front copper")
    pair = pair[:pair.index("<footer>")] + """
    <footer><span><i style="background:#f56a55"></i>Pi 5 V</span>
    <span><i style="background:#ff9cb8"></i>Switched 5 V</span>
    <span><i style="background:#81dc92"></i>CE</span>
    <span><i style="background:#426778"></i>Ground</span>
    <span style="margin-left:auto">Four 0.30 mm vias &nbsp; · &nbsp; L pattern</span>
    </footer></main></html>"""
    pg.set_content(pair.replace('display:none', 'display:block')
                   .replace('#ff775d', '#f56a55').replace('#ffb5cf', '#ff9cb8'))
    pg.locator("main").screenshot(path=plots / "Switch.png")
    # Match the right-hand KiCad views and L1 plot at the same physical scale.
    # Both mounting holes are visible in each view.
    strip = bare.crop((round(47.74 * bare.width / 65), 0, bare.width, bare.height))
    buf = BytesIO()
    strip.save(buf, 'PNG')
    bare_right = b64encode(buf.getvalue()).decode()
    copper_right = layers[0].replace("0 0 65 56", "47.74 0 17.26 56")
    pg.set_content(f"""<!doctype html><meta charset="utf-8"><style>
    body{{margin:0;font:22px Arial,sans-serif;color:#102f3a}}
    main{{width:1520px;padding:32px 38px 38px}}
    header{{display:flex;align-items:baseline;justify-content:space-between;
            padding-bottom:20px;margin-bottom:25px;border-bottom:2px solid #b5cdcf}}
    strong{{color:#126a66;font-size:26px}}
    h1{{font-size:40px;letter-spacing:-.8px;margin:0}} h2{{font-size:24px;margin:0 0 16px}}
    article{{display:grid;grid-template-columns:65fr 17.26fr 17.26fr;gap:30px}}
    img,svg{{width:100%;display:block}}
    </style><main><header><h1>RESOWares Botaurus-PI</h1><strong>ID EEPROM and Qwiic</strong></header>
    <article><div><h2>Front assembly</h2><img src="data:image/png;base64,{data}"></div>
    <div><h2>Bare PCB</h2><img src="data:image/png;base64,{bare_right}"></div>
    <div><h2>Front copper</h2>{copper_right}</div></article></main>""")
    pg.locator("main").screenshot(path=plots / "ID.png")
    # The ID macro views use the KiCad camera in render.py. Register the
    # Gerber to the same field, cropping just below the mounting-hole rim.
    field = '49.4 7.59 15.34 16.96'
    def macro(side):
        enc = b64encode((plots / f'EEPROM-{side}.png').read_bytes()).decode()
        return (f'<svg viewBox="{field}"><image x="48.96" y="5.85" width="16.08" height="18.8" '
                f'href="data:image/png;base64,{enc}"/></svg>')

    detail_l1 = layers[0].replace("0 0 65 56", field)
    pg.set_content(f"""<!doctype html><meta charset="utf-8"><style>
    body{{margin:0;color:#102f3a;font:22px Arial,sans-serif}}
    main{{width:1460px;padding:34px 38px 32px}}
    header{{display:flex;align-items:baseline;justify-content:space-between;
            border-bottom:2px solid #b5cdcf;padding-bottom:20px;margin-bottom:24px}}
    h1{{font-size:39px;letter-spacing:-.7px;margin:0}}
    strong{{color:#126a66;font-size:26px}}
    article{{display:grid;grid-template-columns:repeat(3,1fr);gap:26px}}
    h2{{font-size:24px;margin:0 0 14px}}svg{{width:100%;display:block}}
    footer{{margin-top:25px;display:flex;gap:36px;align-items:center}}
    i{{width:18px;height:18px;border-radius:3px;display:inline-block;margin-right:9px;vertical-align:-1px}}
    </style><main><header><h1>RESOWares Botaurus-PI</h1><strong>ID EEPROM</strong></header>
    <article><div><h2>Bare PCB</h2>{macro("bare")}</div>
    <div><h2>Front copper</h2>{detail_l1}</div>
    <div><h2>Front assembly</h2>{macro("front")}</div></article>
    <footer><span><i style="background:#24947c"></i>3.3 V</span>
    <span><i style="background:#ae93ff"></i>ID_SD</span>
    <span><i style="background:#46e1d0"></i>ID_SC</span>
    <span><i style="background:#b6c1ca"></i>WP</span>
    <span><i style="background:#426778"></i>Ground</span></footer></main>""")
    pg.locator("main").screenshot(path=plots / "EEPROM.png")
    browser.close()
