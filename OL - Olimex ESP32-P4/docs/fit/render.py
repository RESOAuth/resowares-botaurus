"""Render the fitted breadboard using KiCad 10 and sexpdata."""

from pathlib import Path
from PIL import Image
import subprocess, sys, tempfile
import sexpdata as sp

folder = Path(__file__).resolve().parent
design = folder.parents[1] / "design"
board = sp.loads(
    next(design.glob("*.kicad_pcb")).read_text().replace('(color "Black")', '(color "#092229F9")')
)


def children(d, key):
    return [t for t in d if isinstance(t, list) and str(t[0]) == key]


q = "--quick" in sys.argv
for fp in children(board, "footprint"):
    for pad in children(fp, "pad"):
        layers = children(pad, "layers")[0]
        if "F.Paste" in layers:
            layers.remove("F.Paste")
    if any(sp.Symbol("dnp") in a for a in children(fp, "attr")):
        for m in children(fp, "model"):
            fp.remove(m)
    if any(prop[1:3] == ["Reference", "U1"] for prop in children(fp, "property")):
        for name in ["bench.wrl", "plug.step"]:
            fp.append(
                [
                    sp.Symbol("model"),
                    (folder / name).as_posix(),
                    sp.loads("(offset(xyz -2.54 0 0))" if name == "bench.wrl" else "(offset(xyz 0 0 0))"),
                    sp.loads("(scale(xyz 1 1 1))"),
                    sp.loads("(rotate(xyz 0 0 0))"),
                ]
            )
    for model in children(fp, "model"):
        model[1] = model[1].replace("${KIPRJMOD}", design.as_posix())
with tempfile.TemporaryDirectory() as tmp:
    mock = Path(tmp) / "fit.kicad_pcb"
    mock.write_text(sp.dumps(board))
    target = folder.parent / "breadboard.png"
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "render",
            "-w",
            "2600",
            "-h",
            "3000",
            "--rotate",
            "-15,2,-8",
            "--zoom",
            ".62",
            "--use-board-stackup-colors",
            "--quality",
            "basic",
            "--light-camera",
            ".11",
            "--light-top",
            ".40",
            "--light-bottom",
            ".40",
            "--light-side",
            ".28",
            "--side",
            "top",
            "-o",
            str(target),
            str(mock),
        ],
        check=True,
    )
    with Image.open(target) as art:
        im = art.convert("RGBA")
    mask = im.getchannel("A").point(lambda a: 255 if a > 230 else 0)
    x, y, u, v = mask.getbbox()
    assert x > 5 and y > 5 and u < im.width - 5 and v < im.height - 5
    art = Image.new("RGB", (u - x + 140, v - y + 140), "white")
    art.paste(im, (70 - x, 70 - y), mask)
    art.save(target)
