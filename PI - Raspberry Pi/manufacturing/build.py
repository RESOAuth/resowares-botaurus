"""Build the PI prototype review package. Requires KiCad 10 and Python 3.10+."""

from collections import Counter
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

here = Path(__file__).resolve().parent
root = here.parent
(pcb,) = (root / "design").glob("*.kicad_pcb")
name = "RESOWares_Botaurus_PI_0.1"
# Shared sourcing candidates are keyed by actual designator on each board.
with (root.parent / "panel/parts.csv").open() as f:
    parts = {ref: row for row in csv.DictReader(f) for ref in row["PI"].split()}
assert len(parts) == 13


def run(*args):
    subprocess.run(["kicad-cli", *args], cwd=pcb.parent, check=True)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_paste(path, mask):
    paste = path.read_text()
    groups = dict(re.findall(r"%TO.C,(\w+)\*%(.*?)%TD\*%", paste, re.S))
    expected = dict.fromkeys(parts, 2)
    expected.update(U3=6, U1=8, J2=6, U2=18)
    check({k: v.count("D03*") for k, v in groups.items()} == expected, "Paste grouping")
    check(paste.count("D03*") == 58 and "G36*" not in paste and "D01*" not in paste, "Stencil")
    centers = [(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D03", groups["U3"])]
    expected = [(x, y) for x in (39662500, 41337500) for y in (43650000, 44300000, 44950000)]
    check(sorted(centers) == expected, "U3 centre coordinates")
    outlines = []
    for poly in re.findall(r"G36\*(.*?)G37\*", mask.read_text(), re.S):
        coords = [(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]", poly)]
        if not coords:
            continue
        xx, yy = zip(*coords)
        if any(min(xx) < x < max(xx) and min(yy) < y < max(yy) for x, y in centers):
            outlines.append((min(yy), max(yy)))
    check(
        len(outlines) == 6 and all(abs(b - a - 452000) < 1000 for a, b in outlines),
        "U3 needs six separate mask openings, nominal web 0.198 mm",
    )


def build(d):
    check(
        hashlib.sha256(pcb.read_bytes()).hexdigest()
        in (root / "verification/geometry.txt").read_text(),
        "Refresh PI pin and geometry checks",
    )
    run("sch", "erc", "--exit-code-violations", "-o", d / "erc.txt", pcb.with_suffix(".kicad_sch"))
    run(
        "pcb",
        "drc",
        "--exit-code-violations",
        "--schematic-parity",
        "--refill-zones",
        "--all-track-errors",
        "-o",
        d / "drc.txt",
        pcb,
    )
    run("sch", "export", "pdf", "-o", d / "Schematic.pdf", pcb.with_suffix(".kicad_sch"))
    fab = d / "plots"
    fab.mkdir()
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"
    run(
        "pcb",
        "export",
        "gerbers",
        "--use-drill-file-origin",
        "--layers",
        layers,
        "-o",
        str(fab) + "/",
        pcb,
    )
    run(
        "pcb",
        "export",
        "drill",
        "--drill-origin",
        "plot",
        "--excellon-separate-th",
        "--generate-tenting",
        "--excellon-units",
        "mm",
        "-o",
        str(fab) + "/",
        pcb,
    )
    run(
        "pcb",
        "export",
        "pos",
        "--format",
        "csv",
        "--units",
        "mm",
        "--side",
        "front",
        "--exclude-dnp",
        "--smd-only",
        "--use-drill-file-origin",
        "-o",
        d / "pos.csv",
        pcb,
    )
    (paste,) = fab.glob("*.gtp")
    (mask,) = fab.glob("*.gts")
    check_paste(paste, mask)
    with (d / "pos.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    check(Counter(r["Ref"] for r in rows) == Counter([*parts, "U2"]), "SMD references")
    check(
        (d / "pos.csv").read_text() == (root / "assembly/front-pos.csv").read_text(),
        "Update front-pos.csv",
    )
    with (
        (d / "BOM.csv").open("w", newline="") as bom,
        (d / "Placement.csv").open("w", newline="") as pos,
    ):
        b, p = csv.writer(bom), csv.writer(pos)
        b.writerow(
            [
                "Designator",
                "Quantity",
                "Value",
                "Package",
                "Process",
                "Specification",
                "Manufacturer",
                "MPN",
                "LCSC",
            ]
        )
        p.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation (deg CCW)", "Value"])
        for r in rows:
            ref = r["Ref"]
            if ref == "U2":
                continue
            item = parts[ref]
            val = r["Val"]
            check(r["Side"] == "top", ref)
            if ref in {"U1", "U3", "J2"}:
                check(float(r["Rot"]) == {"U1": 180, "U3": 0, "J2": 90}[ref], "Confirm orientation")
            b.writerow(
                [
                    ref,
                    1,
                    val,
                    r["Package"],
                    "SMT",
                    item["Specification"],
                    item["Manufacturer"],
                    item["MPN"],
                    item["LCSC"],
                ]
            )
            p.writerow([ref, r["PosX"], r["PosY"], "Top", r["Rot"], val])
    fab_zip = d / (name + "_PCBWay_Fab_REVIEW.zip")
    with ZipFile(fab_zip, "w", ZIP_DEFLATED) as z:
        for path in sorted(fab.iterdir()):
            z.write(path, path.name)
    out = here / "packages"
    out.mkdir(exist_ok=True)
    package = d / (name + "_SMD.zip")
    with ZipFile(package, "w", ZIP_DEFLATED) as z:
        for path in [
            d / "BOM.csv",
            d / "Placement.csv",
            d / "Schematic.pdf",
            fab_zip,
            root / "assembly/Assembly-notes.txt",
            root / "docs/placement.png",
        ]:
            z.write(path, path.name)
        z.write(paste, "Top-paste.gtp")
    with ZipFile(package) as z:
        check(z.testzip() is None, "Bad ZIP")
    (out / package.name).write_bytes(package.read_bytes())
    print("Verified PI assembly package, 13 placements and 58 stencil apertures.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp))
