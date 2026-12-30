"""Draw official PoE+ HAT plan, Botaurus projection and socket test using Pillow.

The 65 x 56.5 mm size, 58 x 49 pattern and fan size are from Raspberry Pi's
PoE+ HAT product brief, p.4. Fan centre scaled from the undimensioned illustration.
The header and mount centres define the registration. No lower Z model is assumed.
"""

from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont
import sexpdata as sx

p = Path(__file__).resolve().parents[1]
b = sx.loads(next((p.parent / "design").glob("*.kicad_pcb")).read_text())


def kids(o, k):
    return [t for t in o if isinstance(t, list) and t and str(t[0]) == k]


def field(o, k):
    return next(iter(kids(o, k)))


def font(n, bold):
    for f in ("Arial Bold.ttf", "DejaVuSans-Bold.ttf") if bold else ("Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans")


ink = "#122f3a"
green = "#087464"
muted = "#48606b"
fine = "#ccd9dc"
metal = "#c19a54"
white = "#ffffff"
im = Image.new("RGB", (3080, 1750), white)
d = ImageDraw.Draw(im)


def text(x, y, msg, size=37, c=ink, b=False, anc="lm"):
    d.text((x, y), msg, font=font(size, b), fill=c, anchor=anc)


def line(x, y, x1, y1, c=ink, w=4):
    d.line((x, y, x1, y1), fill=c, width=w)


def dim(x, y, end, msg, v=False):
    col = muted
    if v:
        line(x, y, x, end, col, 3)
        for z in (y, end):
            line(x - 12, z, x + 12, z, col, 3)
        text(x + 22, (y + end) / 2, msg, 34, col, True)
    else:
        line(x, y, end, y, col, 3)
        for z in (x, end):
            line(z, y - 12, z, y + 12, col, 3)
        text((x + end) / 2, y - 32, msg, 34, col, True, "mm")


text(100, 105, "RESOWares Botaurus-PI", 71, ink, True)
text(2980, 112, "Raspberry Pi 4   /   Official PoE+ HAT", 48, green, True, "rm")
line(100, 191, 2980, 191, fine, 3)
text(100, 270, "Mounting pattern", 51, ink, True)
text(1620, 270, "Stack height", 51, ink, True)
u = 15


def at(x, y):
    return round(387 + x * u), round(472 + y * u)


def rect(x, y, w, h, rad, fill=None, col=None, t=3):
    d.rounded_rectangle([at(x, y), at(x + w, y + h)], radius=rad * u, fill=fill, outline=col, width=t)


def dot(x, y, r, fill, ol=None, t=3):
    d.ellipse([at(x - r, y - r), at(x + r, y + r)], fill=fill, outline=ol, width=t)


rect(0, -0.25, 65, 56.5, 3.5, "#daf1e9", green, 4)
# Scale the official illustration relative to its upper left hole.
fx, fy = 35.4, 32.1
rect(fx - 12.5, fy - 12.5, 25, 25, 2.1, "#aed9cd", green, 4)
dot(fx, fy, 11.6, "#eff8f5", green, 4)
for i in range(7):
    a = i * math.tau / 7
    pts = [
        (2, -0.1),
        (3, -0.5),
        (5.1, -1.1),
        (7, -1.2),
        (9, -0.7),
        (10.7, 0.3),
        (10.2, 2.4),
        (8.93, 4.4),
        (7.4, 4.9),
        (6.1, 3.7),
        (4.7, 2.45),
        (3.35, 1.8),
    ]
    d.polygon(
        [
            at(fx + x * math.cos(a) - y * math.sin(a), fy + x * math.sin(a) + y * math.cos(a))
            for x, y in pts
        ],
        fill="#58a896",
    )
dot(fx, fy, 4.7, green)
text(*at(fx, fy), "25 mm", 31, white, True, "mm")
text(*at(fx, 48), "Fan below solid PCB", 35, green, True, "mm")
# GPIO field and mounting axes taken from the KiCad design.
fps = {
    next(u[2] for u in kids(o, "property") if u[1] == "Reference"): o for o in kids(b, "footprint")
}
x0, y0 = field(fps["H1"], "at")[1:3]
x0 -= 3.5
y0 -= 3.5
x1, y1 = field(fps["J1"], "at")[1:3]
rect(7.1, 0.96, 50.8, 5.08, 0.4, ink)
for pad in kids(fps["J1"], "pad"):
    x, y = field(pad, "at")[1:3]
    dot(x1 - x0 + x, y1 - y0 - y, 0.53, "#edcd82")
for key in ["H1", "H2", "H3", "H4"]:
    x, y = field(fps[key], "at")[1:3]
    dot(x - x0, y - y0, 1.375, white, green, 4)
    dot(x - x0, y - y0, 2.45, None, muted, 3)
# Use the actual outline and routed slots, including the radius at each end.
for k in ("gr_line", "gr_arc"):
    for o in kids(b, k):
        if field(o, "layer")[1] != "Edge.Cuts":
            continue

        def loc(t):
            x, y = field(o, t)[1:3]
            return x - x0, y - y0

        a, e = loc("start"), loc("end")
        pts = [a, e]
        if k == "gr_arc":
            m = loc("mid")
            x, y = a
            u1, v = m
            z, w = e
            dd = 2 * (x * (v - w) + u1 * (w - y) + z * (y - v))
            cx = (
                (x * x + y * y) * (v - w) + (u1 * u1 + v * v) * (w - y) + (z * z + w * w) * (y - v)
            ) / dd
            cy = (
                (x * x + y * y) * (z - u1) + (u1 * u1 + v * v) * (x - z) + (z * z + w * w) * (u1 - x)
            ) / dd
            q, r, t = [math.atan2(yy - cy, xx - cx) for xx, yy in [a, m, e]]
            dt = (t - q) % math.tau
            if (r - q) % math.tau > dt:
                dt -= math.tau
            rr = math.hypot(x - cx, y - cy)
            pts = [
                (cx + rr * math.cos(q + i * dt / 32), cy + rr * math.sin(q + i * dt / 32))
                for i in range(33)
            ]
        d.line([at(*pt) for pt in pts], fill=ink, width=7, joint="curve")
dim(at(3.5, 0)[0], 380, at(61.5, 0)[0], "58 mm")
dim(1391, at(0, 3.5)[1], at(0, 52.5)[1], "49 mm", True)
text(*at(32.5, 12), "40-pin GPIO", 37, ink, True, "mm")
text(*at(32.5, 15.65), "Four shared M2.5 mounting points", 33, muted, False, "mm")
line(132, 1578, 202, 1578, ink, 8)
text(225, 1578, "Botaurus outline", 38, ink, True)
d.rectangle((680, 1558, 750, 1598), fill="#daf1e9", outline=green, width=3)
text(779, 1578, "PoE+ HAT below", 38, green, True)
dot(-10.25, 28, 1.375, white, ink)
# Side elevation. No assumption about the upper components or pin length.
x = 1630
u = 19
top = 493
poe = top + 16 * u
d.rectangle((x, top - 31, x + 65 * u, top), fill=ink)
# The cross-section shows the common mounting area of the two PCBs.
d.rectangle((x, poe, x + 65 * u, poe + 31), fill=green)
for xx in [x + 3.5 * u, x + 61.5 * u]:
    d.rectangle((xx - 38, top, xx + 38, poe), fill="#d2b079")
    d.rectangle((xx - 48, top - 52, xx + 48, top - 31), fill=muted)
d.rectangle((x + 7.1 * u, top, x + 57.9 * u, top + 13.46 * u), fill="#3a535f")
text(x + 32.5 * u, 409, "Botaurus-PI", 41, ink, True, "mm")
text(x + 32.5 * u, top + 114, "J1 socket", 39, white, True, "mm")
text(x + 32.5 * u, top + 173, "13.46 mm model", 36, white, False, "mm")
text(x + 32.5 * u, poe + 88, "Official PoE+ HAT", 41, green, True, "mm")
dim(x + 65 * u + 14, top, poe, "16 mm", True)
text(1620, 1002, "16 mm is a trial gap between the two PCBs.", 43, ink, True)
text(1620, 1089, "J1 starts 2.54 mm above the PoE+ board. Subtract", 39)
text(1620, 1150, "that distance from the exposed GPIO pin length", 39)
text(1620, 1211, "to check insertion against the actual socket spec.", 39)
text(1620, 1336, "Check before fastening", 43, green, True)
text(1620, 1410, "Use a PoE+ stacking kit. Check fan intake, transformer", 38)
text(1620, 1470, "height and header engagement with the parts fitted.", 38)
text(1620, 1577, "The standard Pi-to-HAT spacers alone are insufficient.", 36, muted)
line(100, 1645, 2980, 1645, fine, 3)
text(
    100,
    1695,
    "Plan based on Raspberry Pi’s PoE+ HAT drawing. Fan position estimated. Lower components and pins omitted in the side view.",
    34,
    muted,
)
im.save(p / "poe-pi4.png")
im.resize((1540, 875), Image.Resampling.LANCZOS).save(p / "poe-pi4-preview.png")
