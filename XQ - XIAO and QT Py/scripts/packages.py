"""Assemble v0.1 review bundles from the verified KiCad build."""
import csv
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

from botaurus import BUILD, NAME, ROOT, holes, radio_stencil, require
from drawings import drawings

PREFIX = "RESOWares_Botaurus_XQ_0.1"
SMT = {"C1", "C2", "C3", "J5", "R1", "R2", "R3", "R4", "R5", "U3"}


def rows(file):
    with file.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def archive(target, files):
    with ZipFile(target, "w", ZIP_DEFLATED) as z:
        for file in files:
            z.write(file, file.name)
    with ZipFile(target) as z:
        require(len(z.namelist()) == len(files) and z.testzip() is None, f"Check {target.name}")
        for file in files:
            require(z.read(file.name) == file.read_bytes(), f"Check {file.name}")


def main():
    fab, assy = BUILD / "manufacturing", BUILD / "assembly"
    packages = BUILD / "packages"
    packages.mkdir(exist_ok=True)
    drill = holes(fab / (NAME + "-PTH.drl")) + holes(fab / (NAME + "-NPTH.drl"))
    parts = {p["Reference"]: p for p in rows(ROOT / "assembly/parts.csv")}
    sourcing = {ref: item for item in rows(ROOT.parent / "panel/parts.csv")
                for ref in item["XQ"].split()}
    require(set(sourcing) == SMT, "Check the shared XQ sourcing list")
    placements = [p for p in rows(assy / "Footprints.csv") if p["Ref"] in SMT]
    require(len(placements) == len(SMT) and {p["Ref"] for p in placements} == SMT
            and all(p["Side"] == "top" for p in placements), "Check front SMT placements")
    with (assy / "Placement.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation (deg CCW)", "Value"])
        for p in placements:
            writer.writerow([p["Ref"], p["PosX"], p["PosY"], "Top", p["Rot"], p["Val"]])
    with (assy / "BOM.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Designator", "Quantity", "Value", "Package", "Process", "Specification", "Manufacturer", "MPN", "LCSC"])
        for ref in sorted(SMT):
            p = parts[ref]
            item = sourcing[ref]
            writer.writerow([ref, p["Quantity"], p["Value"], p["Package"], "SMT", p["Fit"],
                             item["Manufacturer"], item["MPN"], item["LCSC"]])
    paste = fab / (NAME + "-F_Paste.gtp")
    require("U2" not in SMT and len(SMT) == 10, "Pre-tin U2 without placing it")
    drawings(fab, assy, drill, placements, radio_stencil(paste.read_text()))
    shutil.copyfile(paste, assy / "Top-paste.gtp")
    shutil.copyfile(ROOT / "assembly/Assembly-notes.txt", assy / "Assembly-notes.txt")
    files = [assy / name for name in ("BOM.csv", "Placement.csv", "Top-paste.gtp", "Schematic.pdf",
                                     "Top.pdf", "Assembly.pdf", "Power.pdf", "Assembly-notes.txt")]
    archive(assy / (PREFIX + "_PCBWay_SMD_REVIEW.zip"), files)
    archive(packages / (PREFIX + "_SMD.zip"), files + [
        fab / "Fabrication.pdf", fab / (PREFIX + "_PCBWay_Fab_REVIEW.zip")])
    print("Verified the SMT and complete PCBWay review packages.")


if __name__ == "__main__":
    main()
