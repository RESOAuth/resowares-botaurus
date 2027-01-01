"""Render print-sized comparison sheets and a separation drawing using Pillow."""

import csv
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from build import dimensions, HEIGHT, WIDTH

INK = "#162d39"
SUB = "#425965"
CUT = "#bd4917"
RED = "#ff3f46"
RED_INK = "#bf2230"
KEEP = "#00745f"
WHITE = "#ffffff"
S = 3


def q(z):
    return round(z * S)


@lru_cache(None)
def face(size, bold):
    for p in (
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
        "DejaVuSans" + ("-Bold" if bold else "") + ".ttf",
    ):
        try:
            return ImageFont.truetype(p, q(size))
        except OSError:
            pass
    raise OSError("Requires Arial or DejaVu Sans")


class Page:
    def __init__(self, w, h):
        self.im = Image.new("RGB", (q(w), q(h)), WHITE)
        self.d = ImageDraw.Draw(self.im)

    def text(self, x, y, s, size=18, col=INK, bold=False, anchor="lm"):
        font = face(size, bold)
        bounds = self.d.textbbox((q(x), q(y)), s, font=font, anchor=anchor)
        assert (
            bounds[0] >= 0
            and bounds[2] < self.im.width
            and bounds[1] >= 0
            and bounds[3] < self.im.height
        ), (s, bounds)
        self.d.text((q(x), q(y)), s, font=font, fill=col, anchor=anchor)

    def paste(self, art, x, y, w, h):
        self.im.paste(art.resize((q(w), q(h)), Image.Resampling.LANCZOS), (q(x), q(y)))

    def save(self, folder, name, preview=1240):
        self.im.save(folder / (name + ".png"))
        self.im.thumbnail((preview, 1200), Image.Resampling.LANCZOS)
        self.im.save(folder / (name + "-preview.png"))


def details(folder):
    f = Page(1260, 408)
    f.text(32, 37, "RESOWares Botaurus", 28, INK, True)
    f.text(1228, 37, "Tab detail   /   2 mm routed gap   /   Rear view", 17, SUB, False, "rm")
    for i, (category, title, caption) in enumerate(
        [
            ("Factory   /   Preferred", "Solid tab", "Route flush with the carrier edge"),
            ("Factory   /   Alternative", "Five holes", "Break here, then trim the edges"),
            ("User   /   Keep intact", "Four holes, GND on all layers", "Leave both tabs on each SMA strip"),
        ]
    ):
        x = 32 + 406 * i
        y = 227
        f.text(x, 92, category, 18, CUT if i < 2 else KEEP, True)
        # All three details have the same scale. Mask and copper around the
        # retained fracture line are shown from the rear. No annotation on PCB.
        px = 46

        def boxxy(a, b, c, d):
            return (q(x + 192 + a * px), q(y + b * px), q(x + 192 + c * px), q(y + d * px))

        def dot(a, b, r, col):
            f.d.ellipse(boxxy(a - r, b - r, a + r, b + r), fill=col)

        f.d.rectangle(boxxy(-4.16, -1.75, 4.16, 1.75), fill="#35454d")
        reach = 2.50 if i == 0 else 3.25
        for s in [-1, 1]:
            dot(s * reach, 0, 1, WHITE)
            f.d.rectangle(boxxy(min(4.16 * s, reach * s), -1, max(4.16 * s, reach * s), 1), fill=WHITE)
        if i == 0:
            for j in range(-4, 5):
                f.d.rectangle(boxxy(0.62 * j - 0.20, -0.049, 0.62 * j + 0.20, 0.049), fill="#ff8951")
        if i:
            for off in [-1.8, -0.9, 0, 0.9, 1.8] if i == 1 else [-1.6, -0.7, 0.7, 1.6]:
                dot(off, 0, 0.275, WHITE)
        if i == 2:
            f.d.rectangle(boxxy(-0.115, -1.75, 0.115, 1.75), fill="#54726f")
            for b in [-0.86, 0.86]:
                f.d.rounded_rectangle(
                    boxxy(-1.875, b - 0.25, 1.875, b + 0.25), radius=q(0.25 * px), fill=WHITE
                )
        f.text(x, 327, title, 21, INK, True)
        f.text(x, 360, caption, 17, SUB)
    f.save(folder, "Tab-detail")


def gallery(folder):
    p = Page(1376, 563)
    p.text(28, 38, "RESOWares Botaurus", 30, INK, True)
    p.text(1348, 38, "SMA panels   /   Same scale", 18, SUB, False, "rm")
    unit = 1.65
    for x, n, label in [
        (28, 6, "2 XQ   /   2 OL   /   2 PI"),
        (390, 7, "2 XQ   /   2 OL   /   3 PI"),
        (894, 9, "3 XQ   /   3 OL   /   3 PI"),
    ]:
        w = WIDTH[n] * unit
        h = HEIGHT[n] * unit
        p.text(x, 96, f"{n} carriers", 23, INK, True)
        p.text(x, 125, label, 17, SUB)
        art = Image.open(folder / f"Botaurus-{n}up-Route.png")
        p.paste(art, x, 148 + (218 * unit - h) / 2, w, h)
        p.text(x, 535, f"{WIDTH[n]} × {HEIGHT[n]} mm", 19, INK, True)
    p.save(folder, "Layout-options", 1376)


def map_view(folder, n, flavour):
    path = folder / f"{n}up-{flavour}"
    name = "Botaurus-" + path.name
    im = Image.open(folder / (name + ".png")).convert("RGB")
    w, h = dimensions(n, flavour == "EdgeSnap")
    u = min(1220 / w, 910 / h)
    x = 30
    y = 112
    p = Page(w * u + 60, h * u + 156)
    p.text(30, 34, f"RESOWares Botaurus    /    {n} carriers", 27, INK, True)
    p.text(w * u + 30, 34, f"{w} × {h} mm", 20, SUB, True, "rm")
    p.paste(im, x, y, w * u, h * u)
    rec = list(csv.reader((path / "Separation.csv").open()))[1:]
    fab = sum(a[0].startswith("FACTORY") for a in rec)
    edge = flavour == "EdgeSnap"
    if edge:
        rows = list(csv.reader((path / "Factory-rows.csv").open()))[1:]
        for _, _, a, b, *_ in rows:
            cx, cy = x + u * float(a), y + u * float(b)
            length = u * 3.1
            p.d.rounded_rectangle(
                (q(cx - length), q(cy - 2.1), q(cx + length), q(cy + 2.1)), radius=q(2), fill=RED
            )
            for dx in (-1.8, -0.9, 0, 0.9, 1.8):
                xx = cx + u * dx
                p.d.ellipse((q(xx-0.83), q(cy-0.83), q(xx+0.83), q(cy+0.83)), fill=WHITE)
    for action, board, a, b, waist, count in rec:
        cx = x + u * float(a)
        cy = y + u * float(b)
        if action.startswith("FACTORY"):
            if edge:
                continue
            length = u * (float(waist) + 2.6) / 2
            p.d.rounded_rectangle(
                (q(cx - length), q(cy - 2.25), q(cx + length), q(cy + 2.25)), radius=q(2), fill="#ff9154"
            )
        else:
            rad = u * 3.02
            p.d.ellipse(
                (q(cx - rad), q(cy - rad), q(cx + rad), q(cy + rad)), outline="#27e5b3", width=q(3)
            )
    p.d.rounded_rectangle((q(30), q(75), q(55), q(80)), radius=q(2), fill=RED if edge else "#f77836")
    verb = "Snap" if edge else "Route" if flavour == "Route" else "Remove"
    p.text(66, 77, f"{verb} {fab} factory tabs", 18, RED_INK if edge else CUT, True)
    p.d.ellipse((q(328), q(69), q(344), q(85)), outline=KEEP, width=q(3))
    p.text(355, 77, f"Keep {n * 2} SMA tabs and GND links", 18, KEEP, True)
    p.text(w * u + 30, 77, ({3: "1 XQ   /   1 OL   /   1 PI", 6: "2 XQ   /   2 OL   /   2 PI", 7: "2 XQ   /   2 OL   /   3 PI"}.get(n, "Top view") if edge else "Top view"), 17, SUB, False, "rm")
    p.text(
        x,
        y + h * u + 23,
        "Separate the five-hole rows at the carrier edges. Support each board and its SMA strip. Colours are for this drawing only."
        if edge and n == 3 else "Separate along both rows on shared tabs. Support each carrier and SMA strip. Colours are for this drawing only."
        if edge else "Cut marks are drawing annotations only. Support each carrier and its strip during separation.",
        15,
        SUB,
    )
    p.save(folder, name + "-map")


def edge_details(folder):
    from draw import render

    name = "Botaurus-7up-EdgeSnap"
    path = folder / "7up-EdgeSnap"
    pcb = path / (name + ".kicad_pcb")
    rec = list(csv.reader((path / "Separation.csv").open()))[1:]
    f = Page(1260, 466)
    f.text(30, 38, "RESOWares Botaurus", 27, INK, True)
    f.text(1230, 38, "Seven-carrier panel   /   Top view", 18, SUB, False, "rm")
    for i, (drills, title, caption, note) in enumerate([
        (5, "Rail to carrier", "22 tabs with one row", "Separate at the carrier edge."),
        (10, "Carrier to carrier", "5 tabs with two rows", "Separate both edges and remove the bridge."),
        (4, "SMA breakaway", "14 tabs with white bars", "Keep both tabs and ground links intact."),
    ]):
        row = next(t for t in rec if int(t[5]) == drills)
        x = 30 + 407 * i
        f.text(x, 91, title, 21, RED_INK if i < 2 else KEEP, True)
        art = render(pcb, folder, tuple(map(float, row[2:4])))
        f.paste(art, x, 117, 386, 270.2)
        f.text(x, 410, caption, 19, INK, True)
        f.text(x, 440, note, 17, SUB)
    f.save(folder, name + "-detail")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if (folder / "6up-EdgeSnap").is_dir():
        map_view(folder, 6, "EdgeSnap")
        if not any((folder / name).is_dir() for name in ("6up-Route", "7up-EdgeSnap", "3up-EdgeSnap")):
            sys.exit(0)
    if (folder / "3up-EdgeSnap").is_dir():
        map_view(folder, 3, "EdgeSnap")
        if not any((folder / name).is_dir() for name in ("6up-Route", "7up-EdgeSnap")):
            sys.exit(0)
    if (folder / "7up-EdgeSnap").is_dir():
        map_view(folder, 7, "EdgeSnap")
        edge_details(folder)
        if not (folder / "6up-Route").is_dir():
            sys.exit(0)
    details(folder)
    gallery(folder)
    for n, flavour in [(6, "Route"), (7, "Route"), (9, "Route"), (9, "Snap")]:
        map_view(folder, n, flavour)
