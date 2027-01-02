"""Rebuild the v0.1 SMA documentation from the edited KiCad projects.
Use 'make sma-previews' from the root. Render cache lives outside the design projects.
"""

from pathlib import Path
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CACHE = ROOT / "build/sma-gallery"
SHEETS = CACHE / "sheets"
MODELS = ("XQ", "OL", "PI")
SOURCES = {k: next(ROOT.glob(k + " - */design/*.kicad_pcb")) for k in MODELS}
DIMS = {"XQ": (40, 88.50), "OL": (40, 154.62), "PI": (83.50, 56)}
LABELS = {"XQ": "XIAO ESP32S3", "OL": "Olimex ESP32-P4 w/PoE", "PI": "Raspberry Pi 5"}
SIZE = {"XQ": "40 × 88.50 mm", "OL": "40 × 154.62 mm", "PI": "83.50 × 56 mm"}
INK = "#152f3b"
TEAL = "#016f66"
SUB = "#485f68"
WHITE = "#ffffff"
PX = 24


def measure(z):
    return round(z * PX)


def typeface(size, bold):
    for f in (
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
        "DejaVuSans" + ("-Bold" if bold else "") + ".ttf",
    ):
        try:
            return ImageFont.truetype(f, measure(size))
        except OSError:
            pass
    raise OSError("Requires Arial or DejaVu Sans")


def picture(name):
    with Image.open(CACHE / (name + ".png")) as f:
        im = f.convert("RGBA")
    mask = im.getchannel("A").point(lambda a: 255 if a >= 235 else 0)
    bbox = mask.getbbox()
    assert min(bbox[0], bbox[1], im.width - bbox[2], im.height - bbox[3]) > 4
    im.putalpha(mask)
    return im.crop(bbox)


def scale(name, img):
    # Exclude the projecting Ethernet and USB sockets. The Pi stack has its
    # own reference exposure because the host overhangs in two dimensions.
    key = name[:2]
    if name == "PI-mounted":
        board = picture("PI-reference-bare")
    else:
        board = picture(key + "-bare")
    w, h = DIMS[key]
    assert abs(board.width / board.height - w / h) < 0.003
    return board.width / w


class Page:
    def __init__(self, w, h):
        self.art = Image.new("RGB", (measure(w), measure(h)), WHITE)
        self.draw = ImageDraw.Draw(self.art)

    def text(self, x, y, text, size, colour=INK, bold=False, anchor="mm"):
        f = typeface(size, bold)
        xy = measure(x), measure(y)
        bb = self.draw.textbbox(xy, text, font=f, anchor=anchor)
        assert min(bb[:2]) >= 0 and bb[2] < self.art.width and bb[3] < self.art.height, text
        self.draw.text(xy, text, fill=colour, font=f, anchor=anchor)

    def add(self, im, cx, cy, w, h):
        x, y = measure(cx - w / 2), measure(cy - h / 2)
        a, b = measure(w), measure(h)
        assert x >= 0 and y >= 0 and x + a <= self.art.width and y + b <= self.art.height
        res = im.resize((a, b), Image.Resampling.LANCZOS)
        self.art.paste(res, (x, y), res)

    def save(self, where, name):
        self.art.save(where / (name + ".png"))
        self.art.thumbnail((1560, 1300), Image.Resampling.LANCZOS)
        self.art.save(where / (name + "-preview.png"))


def family():
    # Host and carrier share one projection. All dimensions exclude overhangs.
    items = []
    for name in ("XQ", "OL", "PI-mounted"):
        art = picture(name)
        ratio = scale(name, art)
        items.append((name[:2], art, art.width / ratio, art.height / ratio))
    margin = 6
    gap = 15
    width = 2 * margin + 2 * gap + sum(o[2] for o in items)
    height = max(o[3] for o in items) + 31
    sheet = Page(width, height)
    left = margin
    for key, art, w, h in items:
        x = left + w / 2
        y = (height - 20) / 2
        sheet.add(art, x, y, w, h)
        foot = y + h / 2
        sheet.text(x, foot + 6.4, "Botaurus-" + key, 4.7, TEAL, True)
        sheet.text(x, foot + 12.5, LABELS[key], 3.6)
        sheet.text(x, foot + 18, SIZE[key], 3.28, SUB)
        left += w + gap
    sheet.save(HERE, "Family")


def detail(key):
    where = SOURCES[key].parents[1] / "docs"
    views = {
        "XQ": ("XQ-bare", "XQ-bare-rear", "XQ", "XQ-qtpy"),
        "OL": ("OL-bare", "OL-bare-rear", "OL", "OL-bench"),
        "PI": ("PI-bare", "PI-bare-rear", "PI", "PI-mounted"),
    }[key]
    labels = [
        "Front",
        "Rear",
        {"XQ": "XIAO ESP32S3", "OL": "ESP32-P4", "PI": "Radio fitted"}[key],
        {"XQ": "QT Py ESP32-S3", "OL": "Breadboard", "PI": "Raspberry Pi 5"}[key],
    ]
    cols = 2 if key == "PI" else 4
    w, h = {"XQ": (192, 115), "OL": (226, 194), "PI": (230, 162)}[key]
    sheet = Page(w, h)
    sheet.text(4, 5.4, "Botaurus-" + key, 4.45, INK, True, "lm")
    sheet.text(w - 4, 5.4, "SMA breakaway    /    " + SIZE[key], 3.14, SUB, False, "rm")
    span = {"XQ": (47, 47, 47, 47), "OL": (47, 47, 47, 81), "PI": (100, 126)}[key]
    centres = [(w - sum(span)) / 2 + sum(span[:i]) + span[i] / 2 for i in range(cols)]
    for i, (name, label) in enumerate(zip(views, labels)):
        x = centres[i % cols]
        y = 14.0 + 75 * (i // cols)
        sheet.text(x, y, label, 3.40, TEAL, True)
        a = picture(name)
        fac = scale(name, a) if name != "OL-bench" else a.height / 167.87
        aw, ah = a.width / fac, a.height / fac
        assert aw < span[i % cols] - 3, (key, name, aw)
        sheet.add(a, x, {"PI": 49.5, "XQ": 65, "OL": 105}[key] + 75 * (i // cols), aw, ah)
    sheet.save(where, "SMA-Overview")
    # Full-resolution individual views for inspection and assembly.
    files = {
        "XQ": {
            "XQ": "renders/modules",
            "XQ-rear": "renders/headers",
            "XQ-qtpy": "renders/qtpy",
            "XQ-bare": "renders/bare-modules",
            "XQ-bare-rear": "renders/bare-headers",
        },
        "PI": {
            "PI": "front",
            "PI-rear": "rear",
            "PI-bare": "bare",
            "PI-bare-rear": "bare-rear",
            "PI-mounted": "mounted",
        },
        "OL": {
            "OL": "assembly",
            "OL-rear": "rear",
            "OL-bare": "bare",
            "OL-bare-rear": "bare-rear",
            "OL-bench": "clearance",
        },
    }
    for name, target in files[key].items():
        img = picture(name)
        art = Image.new("RGB", (img.width + 100, img.height + 100), WHITE)
        art.paste(img, (50, 50), img)
        art.save(where / (target + ".png"))
    a = picture(key + "-angle")
    p = Image.new("RGB", (a.width + 180, a.height + 180), WHITE)
    p.paste(a, (90, 90), a)
    p.save(where / "SMA-Assembly.png")


def closeups(key):
    """Use the same orthographic renders as the overview for assembly details."""
    base = SOURCES[key].parents[1] / "docs"
    def crop(view, bounds):
        im = picture(key + "-" + view)
        w, h = DIMS[key]
        return im.crop(tuple(round(a * scale) for a, scale in zip(bounds, (im.width/w, im.height/h)*2)))

    def strip(name, columns):
        height = 810
        images = [(label, crop(view, area)) for label, view, area in columns]
        widths = [round(im.width * height / im.height) for _, im in images]
        sheet = Image.new("RGB", (sum(widths)+40+28*len(images), height+146), WHITE)
        draw = ImageDraw.Draw(sheet)
        left = 34
        for (text, im), width in zip(images, widths):
            font = typeface(1.7, True)
            assert draw.textlength(text, font=font) < width
            draw.text((left, 57), text, font=font, anchor="lm", fill=INK)
            tile = im.resize((width,height), Image.Resampling.LANCZOS)
            sheet.paste(tile, (left,112), tile)
            left += width+28
        sheet.save(base / (name + ".png"))

    if key == "XQ":
        strip("renders/components", [
            ("Radio supply", "smt", (0,18.60,11.22,43.99)),
            ("GPIO expander", "smt", (10.96,20.04,26.0,28.70)),
        ])
        strip("renders/pullups", [
            ("NSS", "smt", (0,0,7.30,10.13)),
            ("TCA9537", "smt", (10.96,20.04,26.0,28.7)),
            ("P2", "smt", (7.2,16.65,11.26,21.75)),
            ("P3", "smt", (28.70,16.65,32.80,21.75)),
        ])
        strip("renders/detail", [
            ("Front", "bare", (0,0,40,33.61)),
            ("Rear", "bare-rear", (0,0,40,31.25)),
        ])
        strip("renders/rear-map", [
            ("MCU", "bare-rear", (0,0,40,21.22)),
            ("Radio", "bare-rear", (0,31.30,40,58.1)),
        ])
    elif key == "OL":
        strip("legends", [
            ("Front", "bare", (0,72,40,103.52)),
            ("Rear pin table", "bare-rear", (0,17.24,40,52.80)),
        ])
        strip("silkscreen", [
            ("Front", "bare", (0,72,40,101.48)),
            ("Rear", "bare-rear", (0,72,40,101.48)),
        ])


def placement():
    """Use actual U1/U3 pad centres and the packaged placement angles."""
    from zipfile import ZipFile
    import csv, io, math
    import sexpdata
    from boardio import g, kids, ref

    src = SOURCES["PI"]
    project = src.parents[1]
    with ZipFile(next((project / "manufacturing/packages").glob("*_SMD.zip"))) as archive:
        rows = list(csv.DictReader(io.StringIO(archive.read("Placement.csv").decode())))
    board = sexpdata.loads(src.read_text())
    im = picture("PI-bare")
    ratio = im.width / 83.5
    d = ImageDraw.Draw(im)
    for fp in kids(board, "footprint"):
        if ref(fp) not in ("U1", "U3"):
            continue
        cx, cy, angle = g(fp, "at")[1:]
        x, y = g(next(t for t in kids(fp, "pad") if t[1] == "1"), "at")[1:3]
        a = math.radians(angle)
        X = (cx + x * math.cos(a) + y * math.sin(a) - 86.5) * ratio
        Y = (cy - x * math.sin(a) + y * math.cos(a) - 70) * ratio
        d.ellipse((X - 12, Y - 12, X + 12, Y + 12), outline="#ff6144", width=5)
    sheet = Page(210, 120)
    sheet.text(5, 7, "Botaurus-PI    /    Front assembly", 4.4, INK, True, "lm")
    sheet.text(205, 7, "v0.1    /    13 SMT placements", 3.2, TEAL, True, "rm")
    sheet.add(im, 71, 61, 132, 132 * 56 / 83.5)
    for j, r in enumerate(rows):
        y = 20 + 6.1 * j
        for x, field, value in [
            (144, TEAL, r["Designator"]),
            (154, INK, r["Value"]),
            (205, SUB, str(int(float(r["Rotation (deg CCW)"]))) + "°"),
        ]:
            sheet.text(x, y, value, 3, field, x == 144, "rm" if x == 205 else "lm")
    sheet.text(
        5, 112, "Red rings mark pin 1. Leave C1 and C2 empty. Hand solder J1 and U2.", 3, SUB, False, "lm"
    )
    sheet.text(205, 112, "Angles from KiCad zero, CCW", 3, SUB, False, "rm")
    sheet.art.save(project / "docs/placement.png")


def main(cache=False):
    if not __debug__:
        raise RuntimeError("Checks require Python assertions")
    SHEETS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, R=str(ROOT), OUT=str(SHEETS))

    def hashes():
        return {k: hashlib.sha256(f.read_bytes()).hexdigest() for k, f in SOURCES.items()}

    before = hashes()
    meta = CACHE / "sources.txt"
    signature = "".join(k + " " + h + "\n" for k, h in before.items())
    if cache and (not meta.exists() or meta.read_text() != signature):
        raise RuntimeError("Rerender all views after a PCB change before using --reuse")

    def run(script):
        subprocess.run([sys.executable, str(HERE / script)], cwd=CACHE, env=env, check=True)

    if not cache:
        run("views.py")
        run("compose.py")
        run("split.py")
    family()
    placement()
    for k in MODELS:
        detail(k)
        if k in ("XQ", "OL"):
            closeups(k)
    for name in [
        "Top-down",
        "Top-down-bare",
        "Underside-upright-bare",
        "Breakaway-labels",
        "Strip-dimensions",
        "Breakaways",
        "XQ-tab-detail",
        "XQ-side-by-side",
    ]:
        shutil.copyfile(SHEETS / (name + ".png"), HERE / (name + ".png"))
    assert before == hashes()
    meta.write_text(signature)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--reuse", action="store_true", help="Only recompose a freshly rendered cache")
    main(cli.parse_args().reuse)
