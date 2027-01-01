"""Export the optional front-side SMT files for a panel with a lower-left datum."""

import csv
import io
import re
import subprocess
from collections import Counter
from zipfile import ZipFile, ZIP_DEFLATED

from audit import pads
from build import dimensions, ROOT, g, plan, ref


def assembly(pcb, board, count, origin, out):
    edge_snaps = pcb.stem.endswith("-EdgeSnap")
    height = dimensions(count, edge_snaps)[1]
    assert origin == (0, height), "Rebuild with --lower-left for assembly"
    # Compare the panel positions with independently transformed single-board files.
    positions, _ = plan(count, edge_snaps)
    master = list(csv.DictReader((ROOT / "panel/parts.csv").read_text().splitlines()))
    expected, bom, radios = {}, {}, set()
    for family in ("XQ", "OL", "PI"):
        source, = ROOT.glob(f"{family} - */manufacturing/packages/*_0.1_SMD.zip")
        with ZipFile(source) as archive:
            rows = list(csv.DictReader(io.StringIO(archive.read("Placement.csv").decode())))
            parts = list(csv.DictReader(io.StringIO(archive.read("BOM.csv").decode())))
        codes = {label: r["MPN"] for r in master for label in r[family].split()}
        assert {p["Designator"]: p["MPN"] for p in parts} == codes
        assert len(rows) == len(parts) == len(codes)
        for key, x, y in positions:
            if key[:2] != family:
                continue
            radios.add(key + "_U2")
            for item in parts:
                label = key + "_" + item["Designator"]
                bom[label] = dict(item, Designator=label)
            for item in rows:
                u, w, r = (float(item[col]) for col in ("Mid X (mm)", "Mid Y (mm)", "Rotation (deg CCW)"))
                if family == "PI":
                    xx, yy = x + u, height - y - 56 + w
                else:
                    xx, yy = x + w, height - y - u
                    r -= 90
                expected[key + "_" + item["Designator"]] = (round(xx, 6), round(yy, 6), r % 360)
    path = out / "native.csv"
    subprocess.run(["kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                    "--side", "front", "--smd-only", "--exclude-dnp", "--use-drill-file-origin",
                    "-o", str(path), str(pcb)], check=True, stdout=subprocess.DEVNULL)
    native = list(csv.DictReader(path.read_text().splitlines()))
    assert set(expected) == set(bom)
    assert Counter(r["Ref"] for r in native) == Counter(set(bom) | radios)
    place = []
    for row in native:
        label = row["Ref"]
        if label in radios:
            continue
        x, y, angle = (float(row[k]) for k in ("PosX", "PosY", "Rot"))
        assert (x, y, angle % 360) == expected[label], label
        assert row["Val"] == bom[label]["Value"] and row["Package"] == bom[label]["Package"]
        assert row["Side"] == "top" and x > 0 and y > 0
        place.append({"Designator": label, "Mid X (mm)": row["PosX"], "Mid Y (mm)": row["PosY"],
                      "Layer": "Top", "Rotation (deg CCW)": f"{angle % 360:.6f}", "Value": row["Val"]})
    flashes, per_part = Counter(), Counter()
    for fp, pad, x, y, _ in pads(board):
        if "F.Paste" in g(pad, "layers"):
            flashes[round(1e6 * x), round(1e6 * (origin[1] - y))] += 1
            per_part[ref(fp)] += 1
    assert set(per_part) == set(bom) | radios and all(per_part[k] == 18 for k in radios)
    assert sum(flashes.values()) == sum({"XQ": 50, "OL": 46, "PI": 58}[k[:2]] for k, _, _ in positions)
    stencil, = out.glob("*.gtp")
    hits = re.findall(r"X(-?\d+)Y(-?\d+)D03", stencil.read_text())
    assert Counter((int(x), int(y)) for x, y in hits) == flashes
    assert stencil.read_text().strip().endswith("M02*")

    def to_csv(rows):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return stream.getvalue()

    notes = f"""RESOWares Botaurus v0.1 - {count} carriers per panel - SMT quote only
Use with the matching {pcb.stem}-DFM.zip and retain all attached SMA strips and GND links.
Per panel, fit only the {len(place)} front placements in Placement.csv. BOM.csv is per panel.
Origin for paste, Gerbers, drills and placements is bottom left of the panel in front view.
Dimensions in mm, X right, Y up. Rotation in degrees anticlockwise. Check tape orientation,
pin 1 and connector openings. OL and XQ sockets face the top rail. PI sockets face right.
Leave every U2 off. Print and pre-tin all 18 U2 edge lands per board, including pins 9 and 10,
for hand soldering later. Confirm the process before release. No paste on the 15 x 15 mm
GND squares or SMA contacts. Keep C1 and C2 empty on each board. Leave PI EEPROMs blank.
No hosts, radio modules, through-hole headers, mounting hardware, antenna hardware or coax.
Check the stencil proof ({sum(flashes.values())} top apertures) and placements before assembly.
"""
    with ZipFile(pcb.parent.parent / (pcb.stem + "-SMT.zip"), "w", ZIP_DEFLATED) as z:
        z.writestr("BOM.csv", to_csv([bom[row["Designator"]] for row in place]))
        z.writestr("Placement.csv", to_csv(place))
        z.write(stencil, "Top-paste.gtp")
        z.writestr("Assembly-notes.txt", notes)
    print(f"Matched {len(place)} placements, {len(set(p['MPN'] for p in bom.values()))} part types, "
          f"{sum(flashes.values())} stencil apertures and {len(radios)} unpopulated radio footprints.")
