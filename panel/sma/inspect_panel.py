"""Single-file offline comparison. Uses actual KiCad top views and the separation list."""

import base64
import csv
import io
import json
import sys
from pathlib import Path

from PIL import Image

from build import dimensions, SIZE, plan


def inline(im):
    im.thumbnail((2400, 2300), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    im.save(out, "WEBP", quality=93, method=4)
    return "data:image/webp;base64," + base64.b64encode(out.getvalue()).decode()


def web(home):
    content = {}
    for n, style in [(3, "EdgeSnap"), (6, "EdgeSnap"), (7, "EdgeSnap"), (6, "Route"), (7, "Route"), (9, "Route"), (9, "Snap")]:
        label = f"{n}up-{style}"
        w, h = dimensions(n, style == "EdgeSnap")
        im = Image.open(home / ("Botaurus-" + label + ".png")).convert("RGB")
        boards = plan(n, style == "EdgeSnap")[0]
        tags = []
        if style == "EdgeSnap":
            rows = list(csv.reader((home / label / "Factory-rows.csv").open()))[1:]
            for _, _, a, b, *_ in rows:
                x, y = float(a), float(b)
                tags.append(
                    f'<path d="M{x - 2.65} {y} h5.3" stroke="#ff3f46" stroke-linecap="round" stroke-width=".97"/>'
                    + "".join(f'<circle cx="{x+i*0.9}" cy="{y}" r=".2" fill="white"/>' for i in range(-2,3))
                )
        for row in list(csv.reader((home / label / "Separation.csv").open()))[1:]:
            x, y = map(float, row[2:4])
            if row[0].startswith("FACTORY"):
                if style == "EdgeSnap":
                    continue
                a = float(row[4]) / 2 + 1.35
                tags.append(
                    f'<path d="M{x - a} {y} h{2 * a}" stroke="#ff8747" stroke-linecap="round" stroke-width="1.12"/>'
                )
            else:
                tags.append(
                    f'<circle cx="{x}" cy="{y}" r="3.06" stroke="#21e7ae" fill="none" stroke-width=".73"/>'
                )
        keep = sum(tag.startswith("<circle") for tag in tags)
        mask = ""
        for key, x, y in boards:
            bw, bh = SIZE[key[:2]]
            mask += f"M{x} {y}h{bw}v{bh}h-{bw}z"
        content[label] = dict(
            w=w,
            h=h,
            im=inline(im),
            tags="".join(tags),
            keep=keep,
            cut=len({r[0] for r in rows}) if style == "EdgeSnap" else len(tags) - keep,
            mask=f'<path fill="white" fill-rule="evenodd" d="M-1 -1H{w + 1}V{h + 1}H-1Z{mask}"/>',
            counts="  ·  ".join(
                f"{sum(k.startswith(key) for k, x, y in boards)} {key}" for key in ("XQ", "OL", "PI")
            ),
        )
    (home / "Botaurus-panel.html").write_text(
        """<!doctype html>
<html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RESOWares Botaurus - SMA panels</title>
<style>
*{box-sizing:border-box}body{font:16px/1.4 -apple-system,system-ui,sans-serif;margin:0 auto;padding:24px clamp(14px,4vw,50px);max-width:1450px;color:#182f39}
h1{font-size:clamp(21px,3.3vw,32px);letter-spacing:-.035em;line-height:1.15;margin:0}
header,nav,.between{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}
small{font-size:14px;color:#496372}button{font:inherit;line-height:1.2;border:1px solid #b9cbd0;border-radius:6px;color:#203844;background:white;padding:8px 12px;cursor:pointer}
button[aria-pressed=true]{background:#173943;color:white;border-color:#173943}button:focus-visible{outline:3px solid #00ab89}
nav{padding:18px 0 14px;border-bottom:1px solid #d2dde0}nav div{display:flex;gap:6px;flex-wrap:wrap}
.between{margin:13px 0;font-size:15px}b{font-variant-numeric:tabular-nums}
#art{display:block;margin:auto;width:100%;position:relative;cursor:zoom-in}
#art.large{max-width:unset!important;cursor:zoom-out;width:max(180%,1350px)}
img,svg{display:block;width:100%;height:100%;position:absolute;inset:0}section{overflow:auto}
footer{margin-top:12px;font-size:14px;color:#34535e}#desc{margin:0}#desc span{display:inline-block}#desc span:first-child{color:#aa3c0e}#desc span+span{margin-left:16px;color:#00715b}
@media(max-width:700px){button,.between{font-size:13px;padding:7px 8px}.between{padding-left:0;gap:6px}#desc span+span{margin-left:8px}}
</style>
<header><h1>RESOWares Botaurus</h1><small>v0.1 &nbsp; / &nbsp; PCBWay panel review</small></header>
<nav><div id="panels"><button value="3up-EdgeSnap">3 with edge snaps</button><button value="6up-EdgeSnap">6 with edge snaps</button><button value="7up-EdgeSnap">7 with edge snaps</button><button value="6up-Route">6 carriers</button><button value="7up-Route">7 routed</button><button value="9up-Route">9 carriers</button><button value="9up-Snap">9 with snaps</button></div>
<div id="views"><button value="bare">Bare PCB</button><button value="map">Factory cuts</button><button value="after">After trimming</button></div></nav>
<div class="between" aria-live="polite"><b id="info"></b><p id="desc"></p></div>
<section><div id="art" role="button" tabindex="0" aria-label="Toggle panel magnification"><img id="pic" alt="Rendered top of the Botaurus panel"><svg id="layer" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" aria-hidden="true"></svg></div></section>
<footer id="note"></footer>
<script>
const get=s=>document.getElementById(s), data="""
        + json.dumps(content, separators=(",", ":"))
        + """;
let cur='6up-EdgeSnap', view='map';
const art=get('art'), layer=get('layer');
function display(){
 const d=data[cur], alt=cur.includes('Snap'), edge=cur.endsWith('EdgeSnap');
 document.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.value===cur||b.value===view));
 get('info').textContent=d.counts+'     /     '+d.w+' × '+d.h+' mm';
 get('desc').innerHTML=view==='map'?'<span>Remove '+d.cut+' factory tabs</span><span>Keep '+d.keep+' SMA tabs</span>':view==='after'?'Waste frame removed · SMA links intact':'Four layers · 1.6 mm FR-4 · ENIG';
 get('desc').firstElementChild?.style.setProperty('color',edge?'#bf2230':'#aa3c0e');
 get('pic').src=d.im;
 art.style.aspectRatio=d.w+' / '+d.h;
 art.style.maxWidth='max(350px, calc((100vh - 246px) * '+(d.w/d.h)+'))';
 layer.setAttribute('viewBox','0 0 '+d.w+' '+d.h);
 layer.innerHTML=view==='bare'?'':view==='map'?d.tags:d.mask;
 get('note').textContent=(view==='after'? (edge?'Nominal separation at the drilled edges. Each carrier keeps its own strip.':'Ideal flush trim. Each carrier keeps its own strip.') :edge?'Separate the red five-hole rows. Support the carriers and leave the green SMA tabs intact.':alt?'Five holes mark each factory tab. Leave the four-hole tabs with white bars intact.':'Route only the solid tabs. Keep every perforated tab and ground on all four layers on each strip.')+' Click the board to zoom.';
}
for(const el of document.querySelectorAll('button'))el.onclick=()=>{if(el.parentElement.id==='panels')cur=el.value;else view=el.value;display()};
art.onclick=()=>{art.classList.toggle('large')};art.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();art.click()}};
display();
</script></html>"""
    )


if __name__ == "__main__":
    web(Path(sys.argv[1]))
