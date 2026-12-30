"""Rebuild the placement and aligned track drawings from KiCad and bare.png."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import csv
import math
import sexpdata as sx

root = Path(__file__).resolve().parents[2]
out = root / "docs"
pcb = sx.loads(next((root / "design").glob("*.kicad_pcb")).read_text())


def items(ob, k):
    return [x for x in ob if isinstance(x, list) and x and str(x[0]) == k]


def get(ob, k):
    return next(iter(items(ob, k)), [None, ""])


def net(item):
    return get(item, "net")[1].lstrip("/")


def pt(f, p, key="at"):
    x, y, *angle = get(f, "at")[1:]
    u, v = get(p, key)[1:3]
    a = math.radians(-(angle or [0])[0])
    return x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)


def font(size, bold=True):
    for family in (
        ("Arial Bold.ttf", "DejaVuSans-Bold.ttf") if bold else ("Arial.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans")


def dot(d, c, r, col):
    x, y = c
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)


fp = {
    next(t[2] for t in items(f, "property") if t[1] == "Reference"): f
    for f in items(pcb, "footprint")
}
bare = Image.open(out / "bare.png").convert("RGBA")
bare = bare.crop(bare.getchannel("A").point(lambda v: 255 if v >= 165 else 0).getbbox())
w, h = bare.size
assert abs(w / h - 65 / 56) < 0.002
scale = w / 65
ink = "#112f39"
teal = "#086960"


def xy(p):
    return round((p[0] - 105) * scale), round((p[1] - 70) * scale)


def board():
    return Image.new("RGB", bare.size, "#162830")


def place(page, board, x, y):
    page.paste(board, (x, y), bare.getchannel("A"))


page = Image.new("RGB", (w + 1000, h + 340), "white")
d = ImageDraw.Draw(page)
d.text((80, 62), "RESOWares Botaurus-PI    /    Front assembly", fill=ink, font=font(65))
d.text(
    (82, 156),
    "v0.1     •     13 SMT placements     •     GPIO edge at top     •     Red marks show pin 1",
    fill=teal,
    font=font(38, False),
)
part = bare.convert("RGB")
p = ImageDraw.Draw(part)
with (root / "assembly/front-pos.csv").open() as src:
    rows = {r["Ref"]: r for r in csv.DictReader(src) if r["Ref"] != "U2"}
for index, key in enumerate(sorted(rows, key=lambda r: (r[0], int(r[1:])))):
    x, y = xy(get(fp[key], "at")[1:])
    p.rounded_rectangle((x - 30, y - 22, x + 30, y + 22), 7, fill="#e0fbfa", outline=ink, width=2)
    p.text((x, y), key, anchor="mm", font=font(29), fill=ink)
    if key in ("U1", "U3", "J2"):
        pad = next(t for t in items(fp[key], "pad") if t[1] == "1")
        dot(p, xy(pt(fp[key], pad)), 7, "#f62d41")
    tx = w + 153
    ty = 262 + 76 * index
    d.text((tx, ty), key, fill=teal, font=font(39))
    d.text((tx + 118, ty), rows[key]["Val"], fill=ink, font=font(39))
    d.text(
        (tx + 745, ty),
        str(int(float(rows[key]["Rot"]))) + "°",
        fill=ink,
        font=font(36, False),
        anchor="ra",
    )
place(page, part, 80, 240)
for i, line in enumerate(
    (
        "Assembly notes",
        "Leave J1 and U2 for hand soldering.",
        "Pre-tin all 18 edge pads of U2.",
        "No paste on the 13 mm ground square.",
        "Leave C5 and C6 empty.",
        "J2 opens to the right.",
        "Angles are CCW from KiCad zero.",
    )
):
    d.text((w + 153, 1295 + 60 * i), line, fill=teal if i == 0 else ink, font=font(36, i == 0))
page.save(out / "placement.png")
colors = dict(
    SCK="#ffce45",
    NSS="#ea98ff",
    MOSI="#fe9064",
    MISO="#5ec9ff",
    BUSY="#6fe5bf",
    IRQ="#ccdd85",
    RESET="#ceabff",
    RF_EN="#eff6fb",
    PI_5V="#ff626c",
    RF_5V="#ff93b1",
    SDA="#70d9ed",
    SCL="#a1b9ff",
    ID_SD="#a88afa",
    ID_SC="#50c7ac",
    WP="#b2bcca",
    CE="#79d593",
)
page = Image.new("RGB", (2 * w + 272, h + 686), "white")
d = ImageDraw.Draw(page)
d.text((90, 60), "RESOWares Botaurus-PI    /    Routed tracks", fill=ink, font=font(80))
d.text(
    (92, 171),
    "Both layers viewed from above. U2 lands are numbered. Ground fills and inner power planes are hidden.",
    fill=teal,
    font=font(50, False),
)
for i, (layer, title) in enumerate(
    (("F.Cu", "L1    Front"), ("B.Cu", "L4    Rear, aligned to front"))
):
    a = board()
    q = ImageDraw.Draw(a)
    x = 90 + i * (w + 92)
    d.text((x, 285), title, fill=ink, font=font(51))
    if i == 0:
        mask, = [r for r in items(fp["U2"], "fp_rect") if get(r, "layer")[1] == "F.Mask"]
        x0, y0 = pt(fp["U2"], mask, "start")
        x1, y1 = pt(fp["U2"], mask, "end")
        q.rectangle(
            (*xy((min(x0,x1), min(y0,y1))), *xy((max(x0,x1), max(y0,y1)))),
            fill="#375a5c", outline="#89bbb2", width=3
        )
        q.text(xy(((x0+x1)/2, (y0+y1)/2)), "GND", anchor="mm", fill="#c4e2d8", font=font(45))
    for zone in items(pcb, "zone"):
        if get(zone, "layer")[1] == layer and net(zone) in ("PI_5V", "RF_5V"):
            for filled in items(zone, "filled_polygon"):
                points = [xy(p[1:]) for p in items(get(filled, "pts"), "xy")]
                q.polygon(points, fill=colors[net(zone)])
    for t in items(pcb, "segment"):
        if get(t, "layer")[1] != layer:
            continue
        col = colors.get(net(t), "#839fa5")
        width = round(get(t, "width")[1] * scale)
        v = [xy(get(t, k)[1:]) for k in ("start", "end")]
        q.line(v, fill=col, width=width)
        for c in v:
            dot(q, c, width / 2, col)
    for f in fp.values():
        for pad in items(f, "pad"):
            if str(pad[2]) == "smd" and i:
                continue
            c = xy(pt(f, pad))
            col = colors.get(net(pad), "#667f89")
            if f is fp["U2"]:
                assert abs(get(pad, "at")[3]) % 180 == 90
                height, width = [v * scale for v in get(pad, "size")[1:3]]
                radius = min(width, height) * get(pad, "roundrect_rratio")[1]
                ground = net(pad) == "GND"
                if ground:
                    col = "#426778"
                elif net(pad).startswith("unconnected-"):
                    col = "#96abb1"
                q.rounded_rectangle(
                    (c[0]-width/2, c[1]-height/2, c[0]+width/2, c[1]+height/2),
                    radius, fill=col, outline="#d4eaf0" if ground else None, width=3,
                )
                q.text(c, pad[1], font=font(round(scale*1.06)), anchor="mm",
                       fill="white" if ground else ink)
                continue
            size = min(get(pad, "size")[1:3]) * scale * 0.47
            dot(q, c, size, col)
            if str(pad[2]) == "thru_hole":
                dot(q, c, size * 0.55, ink)
    for t in items(pcb, "via"):
        c = xy(get(t, "at")[1:])
        dot(q, c, 9 if net(t) == "GND" else 12, colors.get(net(t), "#58737c"))
        dot(q, c, 4, ink)
    place(page, a, x, 373)
for i, (name, col) in enumerate(colors.items()):
    x, y = 93 + (i % 8) * 459, h + 457 + 90 * (i // 8)
    d.rounded_rectangle((x, y, x + 58, y + 42), 5, fill=col, outline="#6e8285", width=1)
    d.text((x + 77, y + 20), name, fill=ink, font=font(42), anchor="lm")
page.save(out / "tracks.png")
page.thumbnail((1510, 970), Image.Resampling.LANCZOS)
page.save(out / "tracks-preview.png")
