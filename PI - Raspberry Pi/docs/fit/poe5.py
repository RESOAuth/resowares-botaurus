"""Make the Pi 5 study using KiCad 10, Pillow, sexpdata, and both supplier STEP files.
Run with paths to G and H, respectively, after updating the two clearance reports.
"""

import sys, tempfile, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sexpdata as sx

docs = Path(__file__).resolve().parents[1]
root = docs.parent
design = root / "design"


def ks(o, k):
    return [p for p in o if isinstance(p, list) and p and str(p[0]) == k]


def render(target, model, path):
    path = path.resolve(strict=True)
    b = sx.loads(
        next(design.glob("*.kicad_pcb")).read_text().replace('(color "Black")', '(color "#092229F9")')
    )
    off = 62.5 if model == "h" else 61.49
    for f in ks(b, "footprint"):
        for pad in ks(f, "pad"):
            layers = ks(pad, "layers")[0]
            if "F.Paste" in layers:
                layers.remove("F.Paste")
        for m in ks(f, "model"):
            m[1] = m[1].replace("${KIPRJMOD}", design.as_posix())
        if any(p[1:3] == ["Reference", "H1"] for p in ks(f, "property")):
            f.append(
                sx.loads(
                    f'(model "{path.as_posix()}" (offset(xyz {off} 4 -17.6))(scale(xyz 1 1 1))(rotate(xyz 0 0 180)))'
                )
            )
    board = target / "view.kicad_pcb"
    board.write_text(sx.dumps(b))
    for v, angle in [("iso", "-62,0,-27"), ("gpio", "-72,0,153")]:
        subprocess.run(
            [
                "kicad-cli",
                "pcb",
                "render",
                "--side",
                "top",
                "-w",
                "2080",
                "-h",
                "1512",
                "--rotate",
                angle,
                "--zoom",
                ".65",
                "--use-board-stackup-colors",
                "--quality",
                "basic",
                "--light-camera",
                ".16",
                "--light-top",
                ".5",
                "--light-bottom",
                ".5",
                "--light-side",
                ".37",
                "--background",
                "transparent",
                "-o",
                str(target / (model + v + ".png")),
                str(board),
            ],
            check=True,
        )


def font(n, b):
    for f in ("Arial Bold.ttf", "DejaVuSans-Bold.ttf") if b else ("Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans")


def sheet(target):
    ink = "#122f3a"
    teal = "#087464"
    grey = "#48606b"
    line = "#ccd9dc"
    p = Image.new("RGB", (3040, 1660), "white")
    d = ImageDraw.Draw(p)

    def text(x, y, msg, n=38, col=ink, b=False, anc="lm"):
        d.text((x, y), msg, font=font(n, b), fill=col, anchor=anc)

    def put(path, x, y, w, h):
        im = Image.open(path).convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda x: 255 if x >= 150 else 0).getbbox())
        im.thumbnail((w, h), Image.Resampling.LANCZOS)
        p.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2), im)

    text(100, 108, "RESOWares Botaurus-PI", 71, ink, True)
    text(2940, 112, "Raspberry Pi 5   /   Waveshare PoE", 48, teal, True, "rm")
    d.line((100, 190, 2940, 190), fill=line, width=3)
    for r, model in enumerate(["g", "h"]):
        y = 238 + r * 640
        report = (root / "verification" / ("poe-" + model.upper() + ".txt")).read_text().splitlines()
        rows = [
            s.split()
            for s in report
            if len(s.split()) == 4 and s.split()[0] in ["16.00", "17.00", "17.50"]
        ]
        assert len(rows) == 3
        put(target / (model + "iso.png"), 103, y, 883, 562)
        put(target / (model + "gpio.png"), 1070, y, 850, 562)
        x = 2040
        text(x, y + 66, "PoE HAT (" + model.upper() + ")", 56, ink, True)
        text(
            x,
            y + 150,
            ["Three shared mounting holes", "Four shared mounting holes"][r],
            39,
            teal,
            True,
        )
        for i, t in enumerate(["PCB gap", "J1 clearance", "Pin reach¹"]):
            text(x + [0, 340, 682][i], y + 255, t, 36, grey, True)
        for n, values in enumerate(rows):
            for i, v in enumerate((values[0], values[2], values[3])):
                text(x + [0, 340, 682][i], y + 320 + 60 * n, v + " mm", 37, ink, n == 0)
        text(
            x,
            y + 546,
            [
                "Support the fourth corner independently.",
                "Allow for connector and assembly tolerances.",
            ][r],
            36,
            grey,
        )
        d.line((100, y + 600, 2940, y + 600), fill=line, width=3)
    text(
        100,
        1540,
        "Both views show a 16 mm gap. The Pi, mounting hardware and male header extensions are omitted.",
        36,
        grey,
    )
    text(
        100,
        1603,
        "¹ Distance to the socket entrance. Pins must extend farther by the socket’s required insertion depth.",
        36,
        grey,
    )
    p.save(docs / "poe-pi5.png")
    p.resize((1520, 830), Image.Resampling.LANCZOS).save(docs / "poe-pi5-preview.png")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        for model, path in zip(["g", "h"], sys.argv[1:], strict=True):
            render(target, model, Path(path))
        sheet(target)
