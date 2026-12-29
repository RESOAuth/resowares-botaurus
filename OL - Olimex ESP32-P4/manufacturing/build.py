"""Build the OL prototype review package. Requires KiCad 10 and Python 3.10+."""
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
pcb, = (root / "design").glob("*.kicad_pcb")
name = "RESOWares_Botaurus_OL_0.1"
with (root.parent / "panel/parts.csv").open() as f:
    sourcing = {ref: item for item in csv.DictReader(f) for ref in item["OL"].split()}
parts = {
    "C1": ("100 nF", "0805 X7R 16 V minimum"),
    "C2": ("47 uF / 16 V", "1210 X5R 16 V ceramic, check DC bias at 5 V"),
    "C3": ("100 nF", "0805 X7R 16 V minimum"),
    "J3": ("Qwiic", "JST SM04B-SRSS-TB, 1 mm pitch, exits left"),
    "R1": ("100k", "0805 1% 0.125 W"),
    "R2": ("4.7k", "0805 1% 0.125 W"),
    "R3": ("100k", "0805 1% 0.125 W"),
    "U3": ("TCA9537DGS", "TI TCA9537DGSR, pin 1 lower left"),
}


def run(*args):
    subprocess.run(["kicad-cli", *args], cwd=pcb.parent, check=True)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_paste(path, mask):
    paste = path.read_text()
    groups = dict(re.findall(r"%TO.C,(\w+)\*%(.*?)%TD\*%", paste, re.S))
    expected = dict.fromkeys(parts, 2)
    expected.update(U3=10, J3=6, U2=18)
    check({k: v.count("D03*") for k, v in groups.items()} == expected, "Paste grouping")
    check(paste.count("D03*") == 46 and "G36*" not in paste and "D01*" not in paste, "Stencil")
    centers = [(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D03", groups["U3"])]
    expected = [(x, y) for x in range(5030000, 7030001, 500000) for y in (58400000, 62800000)]
    check(sorted(centers) == expected, "U3 centre coordinates")
    outlines = []
    for poly in re.findall(r"G36\*(.*?)G37\*", mask.read_text(), re.S):
        coords = [(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]", poly)]
        if not coords:
            continue
        xx, yy = zip(*coords)
        if any(min(xx) < x < max(xx) and min(yy) < y < max(yy) for x, y in centers):
            outlines.append((min(xx), max(xx)))
    check(len(outlines) == 10 and all(abs(b - a - 372000) < 1000 for a, b in outlines),
          "U3 needs ten separate mask openings, nominal web 0.128 mm")


def build(d):
    check(hashlib.sha256(pcb.read_bytes()).hexdigest() in
          (root / "verification/geometry.txt").read_text(), "Refresh OL pin and geometry checks")
    run("sch", "erc", "--exit-code-violations", "-o", d/"erc.txt", pcb.with_suffix(".kicad_sch"))
    run("pcb", "drc", "--exit-code-violations", "--schematic-parity", "--refill-zones",
        "--all-track-errors", "-o", d/"drc.txt", pcb)
    run("sch", "export", "pdf", "-o", d/"Schematic.pdf", pcb.with_suffix(".kicad_sch"))
    fab = d/"plots"
    fab.mkdir()
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"
    run("pcb", "export", "gerbers", "--use-drill-file-origin", "--layers", layers,
        "-o", str(fab)+"/", pcb)
    run("pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th",
        "--generate-tenting", "--excellon-units", "mm", "-o", str(fab)+"/", pcb)
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front",
        "--exclude-dnp", "--smd-only", "--use-drill-file-origin", "-o", d/"pos.csv", pcb)
    paste, = fab.glob("*.gtp")
    mask, = fab.glob("*.gts")
    check_paste(paste, mask)
    with (d/"pos.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    check(set(sourcing) == set(parts), "Check the shared OL sourcing list")
    check(Counter(r["Ref"] for r in rows) == Counter([*parts, "U2"]), "SMD references")
    with (d/"BOM.csv").open("w", newline="") as bom, (d/"Placement.csv").open("w", newline="") as pos:
        b, p = csv.writer(bom), csv.writer(pos)
        b.writerow(["Designator", "Quantity", "Value", "Package", "Process", "Specification", "Manufacturer", "MPN", "LCSC"])
        p.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation (deg CCW)", "Value"])
        for r in rows:
            ref = r["Ref"]
            if ref == "U2":
                continue
            val, spec = parts[ref]
            check(val == r["Val"] and r["Side"] == "top", ref)
            if ref in {"U3", "J3"}:
                check(float(r["Rot"]) == (90 if ref == "U3" else -90), "Confirm orientation")
            item = sourcing[ref]
            b.writerow([ref, 1, val, r["Package"], "SMT", spec,
                        item["Manufacturer"], item["MPN"], item["LCSC"]])
            p.writerow([ref, r["PosX"], r["PosY"], "Top", r["Rot"], val])
    fab_zip = d / (name + "_PCBWay_Fab_REVIEW.zip")
    with ZipFile(fab_zip, "w", ZIP_DEFLATED) as z:
        for path in sorted(fab.iterdir()):
            z.write(path, path.name)
    out = here/"packages"
    out.mkdir(exist_ok=True)
    package = d / (name + "_SMD.zip")
    with ZipFile(package, "w", ZIP_DEFLATED) as z:
        for path in [d/"BOM.csv", d/"Placement.csv", d/"Schematic.pdf", fab_zip,
                     root/"assembly/Assembly-notes.txt"]:
            z.write(path, path.name)
        z.write(paste, "Top-paste.gtp")
    with ZipFile(package) as z:
        check(z.testzip() is None, "Bad ZIP")
    (out / package.name).write_bytes(package.read_bytes())
    print("Verified OL assembly package, 8 placements and 46 stencil apertures.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp))
