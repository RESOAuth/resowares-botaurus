"""Build standalone v0.1 review packages from an isolated KiCad 10 copy.
All plots, drills and component centres share the attached outline's lower left.
"""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO, StringIO
import csv, hashlib, math, re, shutil, subprocess, sys
import sexpdata as sx
from boardio import kids, g, v, ref

ROOT = Path(__file__).resolve().parents[2]
SIZES = {"XQ": (40, 88.50), "OL": (40, 154.62), "PI": (83.50, 56)}
SPEC = {
    "XQ": (
        "Please panelise for SMT with temporary rails along both long sides, fiducials and tooling holes.\n"
        "Keep factory tabs clear of the J5 opening and the two SMA joins. Remove only factory rails and tabs.\n"
        "Route the 5.50 mm square battery access window with R0.75 corners. J5 opens to the left, with USB at the top. Check the U3 pin 1 triangle. Keep JP1 closed and JP2 open. No paste on either link.\n"
        "Keep all ten U3 mask openings separate (0.23 mm copper gap, 0.128 mm nominal web)."
    ),
    "OL": "J3 opens to the left, with Ethernet at the top. Check the U3 pin 1 triangle. Keep JP1 closed and JP2 open. No paste on either link.",
    "PI": "L2 is split power and ground. L3 is the ground plane. Keep JP1 closed and JP2 open. No paste on either link.\nJ2 opens right with the GPIO header at the top. Route the 8 x 23 mm open cable notch. Fit the same 47 uF part at C3 on the radio rail and C6 at the switch input. Check U1 and U3 pin 1. Leave the EEPROM blank.",
}
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"


def csv_bytes(rows):
    out = StringIO()
    writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def run(directory, *args):
    r = subprocess.run(["kicad-cli", *args], cwd=directory, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    return r.stdout


def check_plots(board, ox, oy, plots):
    # Check actual Excellon drill hits and profile plotted endpoints, including D cuts.
    def drill(x, y, d):
        return (round(x - ox, 3), round(oy - y, 3), d)

    plated = Counter(drill(*g(t, "at")[1:3], v(t, "drill")) for t in kids(board, "via"))
    plain = Counter()
    stencil = Counter()
    for fp in kids(board, "footprint"):
        xx, yy, a = (g(fp, "at")[1:] + [0])[:3]
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for p in kids(fp, "pad"):
            dx, dy = g(p, "at")[1:3]
            x, y = xx + c * dx + s * dy, yy - s * dx + c * dy
            if v(p, "drill"):
                (plain if str(p[2]) == "np_thru_hole" else plated)[drill(x, y, v(p, "drill"))] += 1
            if "F.Paste" in g(p, "layers"):
                stencil[round((x - ox) * 1e6), round((oy - y) * 1e6)] += 1
    for label, hits in [("PTH", plated), ("NPTH", plain)]:
        (path,) = plots.glob("*-" + label + ".drl")
        text = path.read_text()
        tools = {k: float(d) for k, d in re.findall(r"^(T\d+)C([0-9.]+)", text, re.M)}
        seen = Counter()
        for line in text.splitlines():
            if line in tools:
                dia = tools[line]
            if line.startswith("X"):
                x, y = map(float, line[1:].split("Y"))
                seen[x, y, dia] += 1
        assert seen == hits, (seen - hits, hits - seen)
    assert sum(n for (_, _, d), n in plain.items() if d == 0.55) == 8
    (profile,) = plots.glob("*.gm1")
    expected = Counter(
        (round((g(t, k)[1] - ox) * 1e6), round((oy - g(t, k)[2]) * 1e6))
        for t in board[1:]
        if v(t, "layer") == "Edge.Cuts"
        for k in ("start", "end")
    )
    assert (
        Counter((int(x), int(y)) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)", profile.read_text(), re.M))
        == expected
    )
    (paste,) = plots.glob("*.gtp")
    assert (
        Counter((int(x), int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D03", paste.read_text())) == stencil
    )
    return sum(plated.values()), sum(plain.values()), sum(stencil.values()), paste


def package(key, work):
    (project,) = ROOT.glob(key + " - *")
    folder = project / "design"
    (source,) = folder.glob("*.kicad_pcb")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    pcb = sx.loads(source.read_text())
    edges = [g(t, k)[1:3] for t in pcb[1:] if v(t, "layer") == "Edge.Cuts" for k in ("start", "end")]
    xs, ys = zip(*edges)
    ox, oy = min(xs), max(ys)
    w, h = round(max(xs) - ox, 4), round(oy - min(ys), 4)
    assert (w, h) == SIZES[key]
    base = work / "design"
    base.mkdir(parents=True)
    for f in list(folder.glob("*.kicad_*")) + [folder / "fp-lib-table", folder / "sym-lib-table"]:
        if f.suffix in (".kicad_prl", ".kicad_pcb"):
            continue
        shutil.copyfile(f, base / f.name)
    shutil.copytree(project / "design/library", work / "design/library")
    local = base / source.name
    assert g(g(pcb, "setup"), "aux_axis_origin")[1:3] == [ox, oy]
    shutil.copyfile(source, local)
    sch = local.with_suffix(".kicad_sch")
    print(key, "ERC and DRC", flush=True)
    run(base, "sch", "erc", "--exit-code-violations", "-o", "erc.rpt", sch.name)
    for args in [[], ["--refill-zones"]]:
        run(
            base,
            "pcb",
            "drc",
            "--schematic-parity",
            "--all-track-errors",
            "--exit-code-violations",
            *args,
            "-o",
            "drc.rpt",
            local.name,
        )
    if key != "XQ":
        run(base, "sch", "export", "svg", "-o", "svg/", sch.name)
        drawing = next((base / "svg").glob("*.svg")).read_text()
        target_svg = project / "docs" / source.with_suffix(".svg").name
        target_svg.write_text("\n".join(line.rstrip() for line in drawing.splitlines()).rstrip() + "\n")
    if key in ("PI", "XQ"):
        path = project / ("assembly/native/Footprints.csv" if key == "XQ" else "assembly/front-pos.csv")
        opts = ["--side", "both"] if key == "XQ" else ["--side", "front", "--smd-only"]
        run(
            base,
            "pcb",
            "export",
            "pos",
            "--format",
            "csv",
            "--units",
            "mm",
            *opts,
            "--use-drill-file-origin",
            "--exclude-dnp",
            "-o",
            str(path),
            local.name,
        )
    run(base, "sch", "export", "pdf", "-o", "Schematic.pdf", sch.name)
    run(
        base,
        "pcb",
        "export",
        "gerbers",
        "--use-drill-file-origin",
        "--layers",
        LAYERS,
        "-o",
        "plot/",
        local.name,
    )
    run(
        base,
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
        "plot/",
        local.name,
    )
    plots = base / "plot"
    pth, npth, nflash, paste = check_plots(pcb, ox, oy, plots)
    master = {r: row for row in csv.DictReader((ROOT / "panel/parts.csv").open()) for r in row[key].split()}
    fps = {ref(fp): fp for fp in kids(pcb, "footprint")}
    active = {r for r, fp in fps.items() if any("F.Paste" in g(p, "layers") for p in kids(fp, "pad"))}
    assert active == set(master) | {"U2"} and len(kids(fps["U2"], "pad")) == 18
    assert (len(master), nflash) == {"XQ": (10, 50), "OL": (8, 46), "PI": (13, 58)}[key]
    bom = []
    for r in sorted(master):
        fp = fps[r]
        bom.append(
            {
                "Designator": r,
                "Quantity": "1",
                "Value": next(t[2] for t in kids(fp, "property") if t[1] == "Value"),
                "Package": fp[1].split(":")[-1],
                "Process": "SMT",
                **{k: master[r][k] for k in ("Specification", "Manufacturer", "MPN", "LCSC")},
            }
        )
    assert Counter(r["Designator"] for r in bom) == Counter(master.keys())
    place = []
    for row in bom:
        label = row["Designator"]
        fp = fps[label]
        assert all(row[k] == master[label][k] for k in ("Manufacturer", "MPN", "LCSC"))
        assert row["Package"] == fp[1].split(":")[-1]
        assert row["Value"] == next(p[2] for p in kids(fp, "property") if p[1] == "Value")
        assert v(fp, "layer") == "F.Cu" and all(sx.Symbol("dnp") not in a for a in kids(fp, "attr"))
        x, y, rot = (g(fp, "at")[1:] + [0])[:3]
        assert 0 < x - ox < w and 0 < oy - y < h
        place.append(
            {
                "Designator": label,
                "Mid X (mm)": f"{x - ox:.6f}",
                "Mid Y (mm)": f"{oy - y:.6f}",
                "Layer": "Top",
                "Rotation (deg CCW)": f"{rot % 360:.6f}",
                "Value": row["Value"],
            }
        )
    info = f"""RESOWares Botaurus-{key} v0.1 - single carrier with SMA breakaway
Engineering review only. Supply the complete {w:g} x {h:g} mm outline with strip attached.
Keep both four-hole tabs intact. Preserve the 0.23 mm GND necks on all four layers. No cutting or scoring at the white bars.
The eight 0.55 mm NPTH holes are part of the product. Preserve both D cuts, all mounting holes and exposed GND rings.
Four layers, 1.6 mm FR-4, 1 oz copper on all four layers (35 um nominal), ENIG, black mask, white silk, vias tented both sides.
Confirm mask dams at U3. Coordinates in mm from the lower left of the full attached outline in front view.
Only fit the {len(place)} parts in Placement.csv. Confirm tape orientation, pin 1 and stencil before release.
{SPEC[key]}
Leave the two outlined 1210 positions C1 and C2 empty. No paste on either footprint.
Please confirm pre-tinning of all 18 U2 lands including pins 9 and 10. Retain all {nflash} front paste openings.
Leave U2 empty for later hand soldering. Keep the exposed 15 x 15 mm square free of solder and paste.
Do not supply headers, hosts, radio, antenna hardware or coax. No solder paste on the SMA contacts.
"""
    prefix = f"RESOWares_Botaurus_{key}_0.1"
    fab = BytesIO()
    with ZipFile(fab, "w", ZIP_DEFLATED) as z:
        for f in sorted(plots.iterdir()):
            if f.suffix in (".gbrjob", ".gtp"):
                continue
            z.write(f, f.name)
        assert len(z.namelist()) == 11
    target = project / "manufacturing/packages" / (prefix + "_SMD.zip")
    if key == "XQ":
        # Regenerate the two render inputs used in the printable assembly sheets.
        from gallery import CACHE
        import os

        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [sys.executable, str(Path(__file__).with_name("views.py")), "XQ", "XQ-bare", "XQ-bare-rear"],
            cwd=CACHE,
            env=dict(os.environ, OUT=str(CACHE / "sheets")),
            check=True,
        )
        for name, contents in [("BOM.csv", bom), ("Placement.csv", place)]:
            (project / "assembly/native" / name).write_bytes(csv_bytes(contents))
        subprocess.run([sys.executable, str(Path(__file__).with_name("drawings.py"))], check=True)
    with ZipFile(work / target.name, "w", ZIP_DEFLATED) as z:
        if key == "XQ":
            z.write(project / "manufacturing/native/Fabrication.pdf", "Fabrication.pdf")
            for filename in ["Assembly.pdf", "Power.pdf", "Top.pdf"]:
                z.write(project / "assembly/native" / filename, filename)
        z.writestr("BOM.csv", csv_bytes(bom))
        z.writestr("Placement.csv", csv_bytes(place))
        z.writestr("Assembly-notes.txt", info)
        z.write(base / "Schematic.pdf", "Schematic.pdf")
        z.write(paste, "Top-paste.gtp")
        z.writestr(prefix + "_Fab_REVIEW.zip", fab.getvalue())
    with ZipFile(work / target.name) as z:
        assert z.testzip() is None
        with ZipFile(BytesIO(z.read(prefix + "_Fab_REVIEW.zip"))) as inner:
            assert inner.testzip() is None
    assert digest == hashlib.sha256(source.read_bytes()).hexdigest()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(work / target.name, target)
    (project / "assembly/Assembly-notes.txt").write_text(info)
    if key == "XQ":
        native = project / "manufacturing/native"
        native.mkdir(parents=True, exist_ok=True)
        for f in plots.iterdir():
            shutil.copyfile(f, native / f.name)
        (native / (prefix + "_PCBWay_Fab_REVIEW.zip")).write_bytes(fab.getvalue())
        assembly = project / "assembly/native"
        assembly.mkdir(parents=True, exist_ok=True)
        with ZipFile(target) as z:
            for item in z.namelist():
                if item in ("Schematic.pdf", "Top-paste.gtp", "Assembly-notes.txt"):
                    z.extract(item, assembly)
        shutil.copyfile(target, assembly / (prefix + "_PCBWay_SMD_REVIEW.zip"))
    print(
        key,
        w,
        h,
        "mm",
        pth,
        "plated",
        npth,
        "unplated",
        len(place),
        "placements",
        nflash,
        "paste openings",
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    for key in sys.argv[1:] or SIZES:
        with TemporaryDirectory() as td:
            package(key, Path(td))
