"""Repeatable top-down views of native, saved KiCad panels. No generative imagery.
Run python draw.py <directory containing generated panel folders>.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from build import HEIGHT, WIDTH

Image.MAX_IMAGE_PIXELS = 180_000_000


def render(path, out):
    n = int(path.stem.split("-")[1][0])
    w, h = WIDTH[n], HEIGHT[n]
    with tempfile.TemporaryDirectory() as td:
        scene = Path(td) / "scene.kicad_pcb"
        scene.write_text(
            path.read_text()
            .replace('(color "Black")', '(color "#092229F9")')
            .replace('"F.Cu" "F.Paste" "F.Mask"', '"F.Cu" "F.Mask"')
            .replace('"F.Cu" "F.Mask" "F.Paste"', '"F.Cu" "F.Mask"')
        )
        pic = Path(td) / "scene.png"
        cmd = [
            "kicad-cli",
            "pcb",
            "render",
            "--side",
            "top",
            "--background",
            "transparent",
            "--quality",
            "basic",
            "--use-board-stackup-colors",
            "--zoom",
            ".92",
            "-w",
            str(round(19 * w)),
            "-h",
            str(round(19 * h)),
            "--light-camera",
            ".11",
            "--light-top",
            ".40",
            "--light-bottom",
            ".4",
            "--light-side",
            ".28",
            "-o",
            str(pic),
            str(scene),
        ]
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode:
            raise RuntimeError(str(proc.stderr)[-900:])
        im = Image.open(pic).convert("RGBA")
        a = im.getchannel("A").point(lambda v: 255 if v >= 235 else 0)
        bb = a.getbbox()
        print(path.stem, im.size, bb, flush=True)
        assert min(bb[0], bb[1], im.width - bb[2], im.height - bb[3]) > 4
        im.putalpha(a)
        im = im.crop(bb)
        assert abs(im.width / im.height - w / h) < 0.003
        base = Image.new("RGB", im.size, "white")
        base.paste(im, (0, 0), im)
        base.save(out / (path.stem + ".png"))
        base.thumbnail((1170, 960), Image.Resampling.LANCZOS)
        base.save(out / (path.stem + "-preview.png"))


if __name__ == "__main__":
    home = Path(sys.argv[1])
    for path in sorted(home.glob("*up-*/*.kicad_pcb"), reverse=True):
        if not (home / (path.stem + ".png")).exists() and (path.parent / "DRC.rpt").exists():
            render(path, home)
