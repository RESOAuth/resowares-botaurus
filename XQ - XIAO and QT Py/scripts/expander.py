"""Measure U3 on the XQ Gerbers and draw a close-up from the copper viewer data."""

import hashlib
import json
import re
from itertools import combinations
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/sma'))
from copper import geometry
BUILD = ROOT
OUT = BUILD / "docs/routing"
FAB = BUILD / "manufacturing/native"
SIX_MIL = 6 * .0254


def measure(geo):
    """Coordinates in mm from the top left, with USB up. Mask openings are regions."""
    top = geo["layers"][0]
    pins = {p: (x, y, w, h) for n, p, x, y, w, h, r in top["pads"] if p.startswith("U3.")}
    mask = next(FAB.glob("*.gts")).read_text()
    openings = [
        Polygon([(int(x)/1e6, 88.5-int(y)/1e6)
                 for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", region)])
        for region in re.findall(r"G36\*(.*?)G37\*", mask, re.S)
    ]
    assert len(pins) == 10
    holes = {}
    for p, (x, y, w, h) in pins.items():
        holes[p], = [o for o in openings if o.contains(Point(x, y))]
        assert w == .27 and h == 1.45
        assert [round(a, 6) for a in holes[p].bounds] == [
            round(value, 6) for value in (x-.186, y-.776, x+.186, y+.776)
        ]
    web = min(a.distance(b) for a, b in combinations(holes.values(), 2))
    pitch = min(abs(x-u) for (x,y,*_), (u,v,*_) in combinations(pins.values(), 2) if y == v)
    pad_gap = pitch - pins["U3.1"][2]
    assert pad_gap >= .22 and web >= 4.5 * .0254
    # Check the ten actual stencil flashes, including aperture dimensions and count.
    paste = next(FAB.glob("*.gtp")).read_text()
    tool, = re.findall(r"D(\d+)\*\n%TO.C,U3\*%", paste)
    data, = re.findall(r"%ADD"+tool+r"RoundRect,([\d.X-]+)\*%", paste)
    r, *a = map(float, data.split("X"))
    assert round(max(map(abs, a[:-1:2])) + r, 6) == .135
    assert round(max(map(abs, a[1:-1:2])) + r, 6) == .725
    flashes = re.findall(r"X(\d+)Y(\d+)D03\*", paste.split("%TO.C,U3*%")[1].split("%TD*%")[0])
    assert sorted((int(x)/1e6, round(88.5-int(y)/1e6, 6)) for x,y in flashes) == sorted(
        (x,y) for x,y,*_ in pins.values()
    )
    # Compare actual flash and stroke edges. Check the L1 ground fill in the expander area.
    area = box(10.6, 19.8, 26.5, 30.4)
    features = []
    for n,p,x,y,w,h,r in top["pads"]:
        if area.intersects(Point(x,y)):
            core = box(x-w/2+r, y-h/2+r, x+w/2-r, y+h/2-r)
            features.append((n, core, r, p))
    for n,x,y,d in geo["via"]:
        if area.intersects(Point(x,y)):
            features.append((n, Point(x,y), d/2, "via"))
    for n,x,y,u,v,w in top["lines"]:
        line = LineString([(x,y),(u,v)]).intersection(area)
        if not line.is_empty:
            features.append((n,line,w/2,"track"))
    gap = min(a.distance(b)-r-s for (n,a,r,_),(m,b,s,_) in combinations(features,2) if n != m)
    zone = [Polygon([tuple(map(float, pair.split(","))) for pair in contour.split()]).buffer(0)
            for contour in re.findall("M(.*?)Z",top["zones"]["GND"])]
    pour_gap = min(a.distance(b)-r for n,a,r,_ in features if n != "GND" for b in zone)
    width = min(r*2 for n, a, r, kind in features if kind == "track")
    minimum = min(t[-1] for layer in geo["layers"] for t in layer["lines"])
    assert min(gap, pour_gap, width, minimum) >= SIX_MIL
    # Check U3 separately and require the same clearance throughout the view.
    u3_gap = min(a.distance(b)-r-s for (n,a,r,p),(m,b,s,q) in combinations(features,2)
                 if n != m and (p.startswith("U3.") or q.startswith("U3.")))
    assert min(gap, pour_gap, u3_gap) >= pad_gap - 1e-6
    return {k: round(v, 6) for k,v in dict(
        land_width=pins["U3.1"][2], pitch=pitch, copper_gap=pad_gap, mask_web=web,
        min_trace_in_view=width, min_global_trace=minimum, min_gap_excluding_pour=gap,
        min_gap_to_pour=pour_gap, min_gap_at_U3=u3_gap).items()}


def main():
    board, = (ROOT / "design").glob("*.kicad_pcb")
    checks = json.loads((BUILD / "verification/checks.json").read_text())
    assert hashlib.sha256(board.read_bytes()).hexdigest() == checks["pcb_sha256"]
    data = geometry("XQ")
    dims = measure(data)
    print("U3 Gerber checks (mm)", dims)
    (BUILD / "verification/U3-mm.json").write_text(json.dumps(dims, indent=2) + "\n")
    draw(data, dims)


def draw(data, dims):
    """No model, generated artwork or perspective transformation of the traces."""
    ink, muted, paper, green = "#102c38", "#446370", "#ffffff", "#006c64"
    colour = {"GND":"#79caba", "3V3":"#c699ff", "SCL":"#8acbff", "SDA":"#b7ed80",
              "CE":"#ffcb57", "RESET":"#ff8fb6", "P2":"#eeb0fe", "P3":"#4aedda",
              "EXP_RST":"#ff9f65", "MISO":"#50849f", "MOSI":"#548bbe"}
    a = ['<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="1020" '
         'viewBox="0 0 1640 1020" font-family="Arial, sans-serif">',
         '<rect width="1640" height="1020" fill="white"/>']
    put = a.append

    def text(x,y,label,sz=22,fill=ink,bold=False,align="start",rotate=0):
        put(f'<text transform="translate({x} {y}) rotate({rotate})" fill="{fill}" '
            f'font-size="{sz}" font-weight="{700 if bold else 400}" '
            f'text-anchor="{align}">{label}</text>')

    def line(x,y,u,v,c,w=1,dash=""):
        put(f'<path d="M{x},{y}L{u},{v}" stroke="{c}" stroke-width="{w}" '
            f'stroke-dasharray="{dash or "none"}" />')

    text(44,66,"RESOWares Botaurus-XQ",42,ink,True)
    text(1596,65,"v0.1    /    U3    /    TCA9537DGSR    /    0x49",26,muted,False,"end")
    line(44,94,1596,94,"#b5cbcc",2)
    text(44,143,"Front copper",27,green,True)
    text(1145,143,"USB up     /     Dashed traces on the rear",22,muted,False,"end")
    text(1196,143,"U3 pad spacing",27,green,True)
    scale, left, top = 1101.6/15.9, 10.6, 19.8
    X = lambda x: 44+(x-left)*scale
    Y = lambda y: 170+(y-top)*scale
    put('<svg x="44" y="170" width="1101.6" height="734.4" viewBox="10.6 19.8 15.9 10.6" overflow="hidden">')
    put('<rect x="10.6" y="19.8" width="15.9" height="10.6" fill="#111d2b"/>')
    front = data["layers"][0]
    put(f'<path d="{front["zones"]["GND"]}" fill="#22464b" fill-rule="evenodd"/>')
    for n,x,y,u,v,w in front["lines"]:
        put(f'<path d="M{x},{y}L{u},{v}" stroke="{colour.get(n,"#688796")}" '
            f'stroke-width="{w}" stroke-linecap="round"/>')
    for n,x,y,u,v,w in data["layers"][-1]["lines"]:
        if n in ("P3", "RESET"):
            line(x,y,u,v,"#0e1b29",w+.04)
            line(x,y,u,v,colour[n],w,".36 .16")
    for n,p,x,y,w,h,r in front["pads"]:
        put(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{colour.get(n,"#a4b2c3")}" stroke="#f1ffff" stroke-width=".009"/>')
    # Continue P3 over the R4 shadow, leaving the front pad and its label legible.
    _, _, px, py, pw, ph, pr = next(pad for pad in front["pads"] if pad[1] == "R4.2")
    put(f'<clipPath id="r4"><rect x="{px-pw/2}" y="{py-ph/2}" width="{pw}" height="{ph}" rx="{pr}"/></clipPath>')
    put('<g clip-path="url(#r4)">')
    for n,x,y,u,v,w in data["layers"][-1]["lines"]:
        if n == "P3":
            line(x,y,u,v,"#0e1b29",w+.04)
            line(x,y,u,v,colour[n],w,".36 .16")
    put("</g>")
    for n,x,y,d in data["via"]:
        put(f'<circle cx="{x}" cy="{y}" r="{d/2}" fill="{colour.get(n,"#456175")}" '
            'stroke="white" stroke-width=".014"/>')
        put(f'<circle cx="{x}" cy="{y}" r=".15" fill="#0c1720"/>')
    put('</svg>')
    # Labels are a transparent overlay. The triangle matches the F.SilkS plot.
    put(f'<path d="M{X(17.63)},{Y(26.6225)} L{X(17.63)},{Y(27.3775)} '
        f'L{X(18.33)},{Y(27)} Z" fill="#ffffff"/>')
    for n,p,x,y,w,h,r in front["pads"]:
        if p.startswith("U3."):
            pin = p[3:]
            function = {"3V3":"VCC","EXP_RST":"EXP RST"}.get(n, "INT · NC" if pin=="7" else n)
            text(X(x)+5,Y(y),pin+"  "+function,15,"#0a1b26",True,"middle",-90)
        elif p.split(".")[0] in ("R2","R3","R4","R5","C5"):
            if n == "EXP_RST":
                text(X(x),Y(y-.055),"EXP RST",13,"#0a1b26",True,"middle")
            else:
                text(X(x),Y(y)+5,n,15,"#0a1b26",True,"middle")
    for x,y,name,value in [(12.05,22.225,"R2","4K7"),(14.15,22.225,"R3","4K7"),
                           (16.6,22.10,"C5","100 nF"),(22.6,22.05,"R4","4K7"),
                           (22.6,27.4625,"R5","100K")]:
        ty = {"R4":21.05, "R5":28.87}.get(name,26.49)
        text(X(x),Y(ty),name+"  "+value,19,paper,True,"middle")
    text(X(19.825),Y(21.26),"U3",24,paper,True,"middle")
    text(X(11.43),Y(27.76),"P2 to J1.8",21,colour["P2"],True)
    text(X(21.57),Y(20.50),"P3 to J2.8",19,colour["P3"],True,"middle")
    text(X(18.02),Y(29.94),"CE",20,colour["CE"],True)
    text(X(21.6),Y(29.99),"Radio RESET",19,colour["RESET"],True,"middle")
    for x,n in [(24.45,"MOSI"), (25.95,"MISO")]:
        text(X(x)+5,Y(26.75),n,15,"#091924",True,"middle",-90)
    line(X(12.20),Y(29.5),X(14.20),Y(29.5),paper,3)
    for x in (12.2,13.2,14.2):
        line(X(x),Y(29.40),X(x),Y(29.60),paper,3)
    text(X(13.2),Y(29.22),"2 mm",18,paper,False,"middle")

    # Cross-section across three straight portions of the lower U3 pads, in plan.
    pitch, web, gap = (dims[k] for k in ("pitch","mask_web","copper_gap"))
    S = 265
    put('<rect x="1196" y="170" width="400" height="277" fill="#111d2b"/>')
    for i in (-1,0,1):
        x = 1396 + i*pitch*S
        for width,c in ((pitch-web,"#a7b4bc"),(pitch-gap,"#ffcf73")):
            put(f'<rect x="{x-width*S/2}" y="224" width="{width*S}" height="169" fill="{c}"/>')
        text(x,315,str(i+2),23,ink,True,"middle")
    for x,y,d,legend in [(1396-pitch*S/2,244,gap,f"{gap:.3f} mm copper gap"),
                          (1396+pitch*S/2,374,web,f"{web:.3f} mm mask web")]:
        for xx in (x-d*S/2,x+d*S/2):
            line(xx,y-10,xx,y+10,ink if d==gap else paper,2.5)
        line(x-d*S/2,y,x+d*S/2,y,paper,2)
        line(x,y,x,y+(-23 if d==gap else 23),paper,1.5)
        text(1396,206 if d==gap else 430,legend,21,paper,True,"middle")
    text(1196,480,"Gold shows copper. Grey shows the",20,muted)
    text(1196,507,"mask opening beyond the pad.",20,muted)
    text(1196,571,"Gerber measurements",26,green,True)
    rows = [("Pitch",pitch),("Pad width",dims["land_width"]),("Minimum trace",dims["min_trace_in_view"]),
            ("Minimum gap",min(dims["min_gap_excluding_pour"],dims["min_gap_to_pour"])),
            ("6 mil reference",SIX_MIL)]
    for i,(k,val) in enumerate(rows):
        y=616+i*48
        line(1196,y-29,1596,y-29,"#d2dfdf")
        text(1196,y,k,21,muted)
        text(1596,y,f"{val:.4f} mm" if i==4 else f"{val:.3f} mm",21,ink,True,"end")
    line(1196,827,1596,827,"#d2dfdf")
    text(1196,868,"P0 controls CE. P1 controls RESET.",21,ink,True)
    text(1196,900,"P2 and P3 remain available.",21,muted)
    line(44,938,1596,938,"#b5cbcc",2)
    text(44,981,"R4 holds the expander reset high. R5 pulls radio RESET up to 3.3 V.",21,muted)
    text(1596,981,"L2 ground    /    L3 power",21,muted,False,"end")
    put("</svg>")
    (OUT / "U3.svg").write_text("\n".join(a)+"\n")


if __name__ == "__main__":
    main()
