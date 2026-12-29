"""Rebuild the Botaurus bare-board panel fit study. Uses KiCad CLI 10, Pillow and sexpdata."""

import subprocess
import tempfile
from dataclasses import dataclass
from itertools import combinations
from math import hypot
from pathlib import Path

import sexpdata as sx
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
GAP, RAIL = 1.6, 5.0
EDGE = GAP + RAIL
SOURCE = {'XIAO': 'XQ - XIAO and QT Py', 'P4': 'OL - Olimex ESP32-P4', 'Pi': 'PI - Raspberry Pi'}


def kids(d, key):
    return [v for v in d if isinstance(v, list) and v and str(v[0]) == key]


def get(d, key):
    return next(iter(kids(d, key)), [None, None])


def board_data(key, suffix):
    (source,) = (ROOT / suffix / "design").glob("*.kicad_pcb")
    b = sx.loads(source.read_text())
    stack = get(get(b, "setup"), "stackup")
    cu = [
        (x[1], get(x, "thickness")[1])
        for x in kids(stack, "layer")
        if x[1].endswith(".Cu")
    ]
    print(key, cu, get(b[1:], "general")[1], get(stack, "copper_finish")[1], flush=True)
    # Axis-aligned extents. All external arcs are fillets ending on orthogonal tangents.
    edges = [x for x in b if isinstance(x, list) and get(x, "layer")[1] == "Edge.Cuts"]
    assert all(str(x[0]) in ("gr_line", "gr_arc") for x in edges)
    pts = [
        entry[1:]
        for x in edges
        for k in ("start", "mid", "end")
        for entry in kids(x, k)
    ]
    w, h = [round(max(axis) - min(axis), 5) for axis in zip(*pts)]
    print(f"{w:g} x {h:g} mm", flush=True)
    assert len(cu) == 4
    for fp in kids(b, "footprint"):
        for p in kids(fp, "pad"):
            layers = get(p, "layers")
            if "F.Paste" in layers:
                layers.remove("F.Paste")
        fp[:] = [x for x in fp if not isinstance(x, list) or str(x[0]) != "model"]
    with tempfile.TemporaryDirectory() as t:
        pcb = Path(t) / "bare.kicad_pcb"
        pcb.write_text(sx.dumps(b))
        img = Path(t) / "bare.png"
        # A moderate zoom out keeps projecting components and file cues outside the extents.
        cp = subprocess.run(
            [
                "kicad-cli",
                "pcb",
                "render",
                "--use-board-stackup-colors",
                "--side",
                "top",
                "--background",
                "transparent",
                "--zoom",
                "0.87",
                "-w",
                str(int(22 * w)),
                "-h",
                str(int(22 * h)),
                "-o",
                str(img),
                str(pcb),
            ],
            capture_output=True,
            text=True,
        )
        if cp.returncode:
            raise RuntimeError(cp.stderr)
        im = Image.open(img).convert("RGBA")
        im = im.crop(
            im.getchannel("A").point(lambda v: 255 if v > 180 else 0).getbbox()
        )
        print(key, im.size, round(im.width / im.height / (w / h), 4), flush=True)
        assert abs(im.width / im.height / (w / h) - 1) < 0.01
    return (w, h, cu, im)


data = {k: board_data(k, src) for k, src in SOURCE.items()}
assert data["Pi"][2] == data["XIAO"][2] == data["P4"][2]


@dataclass
class Placement:
    name: str
    x: float
    y: float
    rotated: bool = False

    def size(self):
        w, h = data[self.name][:2]
        return (h, w) if self.rotated else (w, h)

    @property
    def right(self):
        return self.x + self.size()[0]

    @property
    def bottom(self):
        return self.y + self.size()[1]

    def distance(self, b):
        return hypot(
            max(self.x - b.right, b.x - self.right, 0),
            max(self.y - b.bottom, b.y - self.bottom, 0),
        )


def verify(W, H, items):
    print(f"{W:g} x {H:g} mm")
    for a in items:
        print(
            f"  {a.name:5} x {a.x:5.1f} y {a.y:5.1f}  {90 if a.rotated else 0} degrees CW"
        )
        assert min(a.x, a.y, W - a.right, H - a.bottom) >= EDGE - 1e-6
    nearest = min(a.distance(b) for a, b in combinations(items, 2))
    assert nearest >= GAP - 1e-6
    print(f"  Minimum spacing {nearest:g} mm")
    return W, H, items


xw, xh = data["XIAO"][:2]
pw, ph = data["P4"][:2]
rh, rw = data["Pi"][:2]  # rotate Pi a quarter turn
# Draw a fit study only. Rails show the minimum reserved space, without tab design or tooling.
S = 10
ink, gray, rail, rule = "#15232E", "#465965", "#A3B3BC", "#CBD4D9"


def px(v):
    return int(round(v * S))


def font(size, bold):
    fn = "Arial Bold.ttf" if bold else "Arial.ttf"
    files = [
        Path("/System/Library/Fonts/Supplemental") / fn,
        Path("/usr/share/fonts/truetype/dejavu")
        / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ]
    return ImageFont.truetype(str(next(f for f in files if f.exists())), px(size))


def txt(x, y, content, size=4.3, bold=False, color=ink, anchor="lm"):
    pen.text((px(x), px(y)), content, font=font(size, bold), fill=color, anchor=anchor)


def rect(x, y, w, h, fill):
    pen.rectangle((px(x), px(y), px(x + w) - 1, px(y + h) - 1), fill)


def panel(x, y, p):
    w, h, items = p
    rect(x, y, w, h, rail)
    rect(x + RAIL, y + RAIL, w - 2 * RAIL, h - 2 * RAIL, "white")
    for it in items:
        im = data[it.name][3]
        if it.rotated:
            im = im.transpose(Image.Transpose.ROTATE_270)
        im = im.resize(tuple(map(px, it.size())), Image.Resampling.LANCZOS)
        page.paste(im, (px(x + it.x), px(y + it.y)), im)


def dims(p):
    return f"{p[0]:g} × {p[1]:g} mm"


def canvas(w, h, title):
    global page, pen
    page = Image.new("RGB", (px(w), px(h)), "white")
    pen = ImageDraw.Draw(page)
    txt(10, 11, "RESOWares Botaurus", 6.7, True)
    txt(w - 10, 11, title, 4.6, False, gray, "rm")
    rect(10, 19, w - 20, 0.25, rule)


def save(name):
    page.resize(
        (1650, round(page.height * 1650 / page.width)), Image.Resampling.LANCZOS
    ).save(OUT / (name + ".png"))


def line(x, y, w, left, right, bold=False):
    txt(x, y, left, 4.55, bold)
    txt(x + w, y, right, 4.55, bold, ink if bold else gray, "rm")


# Pack P4 and XIAO end to end, turn the Pi boards 90 degrees and centre the column.
assert pw == xw
h = max(ph + GAP + xh, 3 * rh + 2 * GAP)
dy = (h - 3 * rh - 2 * GAP) / 2
items = []
for i in range(3):
    x = EDGE + i * (pw + GAP)
    y = EDGE + (h - ph - GAP - xh) / 2
    items.extend(
        [
            Placement("P4", x, y),
            Placement("XIAO", x, y + ph + GAP),
            Placement("Pi", EDGE + 3 * (pw + GAP), EDGE + dy + i * (rh + GAP), True),
        ]
    )
packed = verify(2 * EDGE + 3 * (pw + GAP) + rw, 2 * EDGE + h, items)

w, h, items = packed
assert w <= 194.00001 and h <= 221.80001
canvas(w + 20, h + 59, "Compact nine-board panel")
line(
    10,
    27,
    w,
    "3 × Botaurus-OL     /     3 × Botaurus-XQ     /     3 × Botaurus-PI",
    dims(packed),
    True,
)
panel(10, 35, packed)
for start, stop in [(RAIL, items[2].y - GAP), (items[-1].bottom + GAP, h - RAIL)]:
    rect(10 + items[2].x, 35 + start, rw + GAP, stop - start, rail)
line(10, 43.5 + h, w, "Four layers    /    v0.1", "5 mm rails   /   1.6 mm gaps")
txt(
    10,
    h + 51,
    "Fit study only. Grey shows frame and waste. Tabs and tooling omitted.",
    4.1,
    False,
    gray,
)
save("compact")

# All three boards at the same scale, with USB and the Pi GPIO edge at the top.
page = Image.new("RGB", (px(306), px(160)), "white")
pen = ImageDraw.Draw(page)
for key, label, centre in [
    ("XIAO", "Botaurus-XQ", 51),
    ("P4", "Botaurus-OL", 153),
    ("Pi", "Botaurus-PI", 255),
]:
    w, h, _, img = data[key]
    im = img.resize((px(w), px(h)), Image.Resampling.LANCZOS)
    page.paste(im, (px(centre - w / 2), px(73 - h / 2)), im)
    txt(centre, 151, label, 6.4, True, ink, "mm")
save("family")
