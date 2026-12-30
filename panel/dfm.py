"""Audit three saved KiCad 10 boards against the packaged Gerbers and buying list."""

from pathlib import Path
from zipfile import ZipFile
from io import BytesIO, StringIO
from collections import Counter
from itertools import combinations
from shapely.geometry import Point, box, Polygon
from shapely.ops import unary_union
from shapely.affinity import rotate
import shutil
import csv, json, math, re, sys, hashlib, sexpdata, subprocess, tempfile

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root / "XQ - XIAO and QT Py" / "scripts"))
from planes import children as kids, node as g, value as v, net

with (here / "parts.csv").open() as f:
    parts = list(csv.DictReader(f))
# Accept the value notations used in each local library. Check independently
# of the BOM generators so transposed part references cannot silently pass.
allowed_values = {
    "CL21B104KBCNNNC": {"100 nF"},
    "CL32A476KOJNNNE": {"47 uF / 16 V"},
    "CL32A107MPVNNNE": {"100 uF / 10 V"},
    "SM04B-SRSS-TB(LF)(SN)": {"Qwiic"},
    "RC0603FR-074K7L": {"4.7k", "4k7"},
    "RC0603FR-07100KL": {"100k"},
    "TCA9537DGSR": {"TCA9537DGS"},
    "RC0603FR-073K9L": {"3k9"},
    "RC0603FR-071KL": {"1k"},
    "CAT24C32WI-GT3": {"CAT24C32WI-GT3"},
    "TPS22919DCKR": {"TPS22919DCKR"},
}
assert {item["MPN"] for item in parts} == set(allowed_values)


def get(z, suffix):
    (name,) = [n for n in z.namelist() if n.endswith(suffix)]
    return z.read(name)


def pt(f, p):
    x, y, *angle = g(f, "at")[1:]
    u, vv = g(p, "at")[1:3]
    a = math.radians(-(angle or [0])[0])
    return (x + u * math.cos(a) - vv * math.sin(a), y + u * math.sin(a) + vv * math.cos(a))


def padshape(f, p):
    x, y = pt(f, p)
    w, h = g(p, "size")[1:3]
    a = (g(p, "at")[3:] or [0])[0]
    if str(p[3]) == "circle":
        return Point(x, y).buffer(w / 2)
    rr = (v(p, "roundrect_rratio") or 0) * min(w, h)
    geom = box(x - w / 2 + rr, y - h / 2 + rr, x + w / 2 - rr, y + h / 2 - rr)
    if rr:
        geom = geom.buffer(rr)
    return rotate(geom, -a, origin=(x, y))


def compare_plots(pcb, fab, paste):
    """Require the same KiCad build. Ignore only creation times."""

    def normalized(data):
        return re.sub(
            rb"(?m)^(%TF.CreationDate,|; #@! TF.CreationDate,|; DRILL file KiCad |G04 Created by KiCad )[^\n]*\n",
            b"",
            data,
        )

    with tempfile.TemporaryDirectory() as work:
        tmp = str(Path(work) / "plot")
        Path(tmp).mkdir()
        # XQ builds from a refilled copy. Saving sorts the front silk
        # drawing order in KiCad, so reproduce that step on a copy only.
        if pcb.stem.endswith("-XQ"):
            shutil.copytree(pcb.parent, Path(work) / "design")
            pcb = Path(work) / "design" / pcb.name
            subprocess.run(
                [
                    "kicad-cli",
                    "pcb",
                    "drc",
                    "--refill-zones",
                    "--save-board",
                    "--exit-code-violations",
                    "-o",
                    "drc.rpt",
                    pcb.name,
                ],
                cwd=pcb.parent,
                check=True,
                stdout=subprocess.DEVNULL,
            )
        layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"
        for opts in (
            ["gerbers", "--use-drill-file-origin", "--layers", layers],
            [
                "drill",
                "--drill-origin",
                "plot",
                "--generate-tenting",
                "--excellon-separate-th",
                "--excellon-units",
                "mm",
            ],
        ):
            subprocess.run(
                ["kicad-cli", "pcb", "export", *opts, "-o", tmp + "/", pcb.name],
                cwd=pcb.parent,
                check=True,
                stdout=subprocess.DEVNULL,
            )
        count = 0
        for f in Path(tmp).iterdir():
            if f.suffix == ".gbrjob":
                continue
            packed = paste if f.suffix == ".gtp" else fab.read(f.name)
            assert normalized(packed) == normalized(f.read_bytes()), f"Stale plot: {f.name}"
            count += 1
        assert count == 12, f"{pcb.name}: expected ten plots and two drill files"


def audit(key):
    (project,) = root.glob(key + " - *")
    (pcb,) = (project / "design").glob("*.kicad_pcb")
    cfg = json.loads(pcb.with_suffix(".kicad_pro").read_text())
    b = sexpdata.loads(pcb.read_text())
    report = (
        project / "verification" / ("checks.json" if key == "XQ" else "geometry.txt")
    ).read_text()
    assert hashlib.sha256(pcb.read_bytes()).hexdigest() in report
    rules = cfg["board"]["design_settings"]["rules"]
    outer = cfg["net_settings"]["classes"][0]["clearance"]
    min_track = min(v(t, "width") for t in kids(b, "segment"))
    via = kids(b, "via")
    drills = {(v(t, "size"), v(t, "drill")) for t in via}
    assert drills == {(0.65, 0.30)} and min(min_track, outer, rules["min_clearance"]) >= 0.1524
    fonts = [
        g(g(t, "effects"), "font")
        for t in kids(b, "gr_text")
        if v(t, "layer") in ("F.SilkS", "B.SilkS")
    ]
    assert min(v(t, "size") for t in fonts) >= 0.8 and min(v(t, "thickness") for t in fonts) >= 0.15
    refs = {
        next(p[2] for p in kids(f, "property") if p[1] == "Reference"): f
        for f in kids(b, "footprint")
    }
    # Confirm the resistor library, body orientation and two stencil lands.
    resistors = {r: f for r, f in refs.items() if re.fullmatch(r"R\d+", r)}
    assert len(resistors) == {"XQ": 5, "OL": 3, "PI": 6}[key]
    for ref, f in resistors.items():
        assert f[1] == "Botaurus:R_0603_1608Metric", ref
        assert v(f, "model").endswith("/R_0603_1608Metric.step"), ref
        lands = {p[1]: p for p in kids(f, "pad")}
        assert set(lands) == {"1", "2"} and len(kids(f, "pad")) == 2, ref
        for n, x in (("1", -0.825), ("2", 0.825)):
            pad = lands[n]
            assert g(pad, "at")[1:3] == [x, 0] and g(pad, "size")[1:3] == [0.8, 0.95], ref
            assert ((g(pad, "at")[3:] or [0])[0] - (g(f, "at")[3:] or [0])[0]) % 180 == 0, ref
            assert {"F.Cu", "F.Mask", "F.Paste"} <= set(g(pad, "layers")[1:]), ref
    pads = [
        (r, p, padshape(f, p))
        for r, f in refs.items()
        for p in kids(f, "pad")
        if "F.Mask" in g(p, "layers") or "*.Mask" in g(p, "layers")
    ]
    smt = [(r, p, geom) for r, p, geom in pads if str(p[2]) == "smd"]

    def adjacent(group):
        return min(
            (a.distance(c), ra + "." + pa[1], rc + "." + pc[1])
            for (ra, pa, a), (rc, pc, c) in combinations(group, 2)
            if net(pa) != net(pc) and ra == rc
        )

    gap = adjacent(smt)
    assert gap[0] > 0.1524
    lands = unary_union([s for _, _, s in smt])
    hole_gap = min(Point(g(t, "at")[1:]).distance(lands) - v(t, "drill") / 2 for t in via)
    assert hole_gap > 0.15
    source = {ref: p for p in parts for ref in p[key].split()}
    assert len(source) == sum(len(p[key].split()) for p in parts)
    assert set(source) == {
        r
        for r, fp in refs.items()
        if r != "U2" and any("F.Paste" in g(p, "layers") for p in kids(fp, "pad"))
    }
    ox, oy = g(g(b, "setup"), "aux_axis_origin")[1:]
    with ZipFile(next((project / "manufacturing/packages").glob("*SMD.zip"))) as z:
        assert z.testzip() is None
        bom = list(csv.DictReader(StringIO(get(z, "BOM.csv").decode())))
        pos = list(csv.DictReader(StringIO(get(z, "Placement.csv").decode())))
        assert all(
            Counter(r["Designator"] for r in ff) == Counter(source.keys()) for ff in (bom, pos)
        )
        for row in pos:
            r = row["Designator"]
            x, y, *rot = g(refs[r], "at")[1:]
            assert (
                math.dist((float(row["Mid X (mm)"]), float(row["Mid Y (mm)"])), (x - ox, oy - y))
                < 0.00001
            )
            assert (float(row["Rotation (deg CCW)"]) - (rot or [0])[0]) % 360 == 0 and row[
                "Layer"
            ] == "Top"
        for row in bom:
            ref = row["Designator"]
            assert row["Package"] == refs[ref][1].split(":")[-1] and int(row["Quantity"]) == 1
            assert row["Value"] == next(t[2] for t in kids(refs[ref], "property") if t[1] == "Value")
            assert all(row[k] == source[ref][k] for k in ("Manufacturer", "MPN", "LCSC"))
            assert row["Value"] in allowed_values[source[ref]["MPN"]], (key, ref, row)
        paste = get(z, ".gtp")
        with ZipFile(BytesIO(get(z, ".zip"))) as fab:
            assert fab.testzip() is None
            for layer in [
                ".gtl",
                ".g1",
                ".g2",
                ".gbl",
                ".gts",
                ".gbs",
                ".gto",
                ".gbo",
                ".gm1",
                "-PTH.drl",
                "-NPTH.drl",
            ]:
                assert len(get(fab, layer)) > 100
            if key != "XQ":
                assert paste == get(fab, ".gtp")
            if "--replot" in sys.argv:
                compare_plots(pcb, fab, paste)
            mask = get(fab, ".gts").decode()
            # Compute actual local web around the finest-pitch IC using plotted mask polygons.
            shapes = []
            for region in re.findall(r"G36\*(.*?)G37\*", mask, re.S):
                pts = [
                    (int(x) / 1e6 + ox, oy - int(y) / 1e6)
                    for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D0[12]", region)
                ]
                if len(pts) > 2:
                    shapes.append(Polygon(pts).buffer(0))
            windows = []
            for pad in kids(refs["U3"], "pad"):
                p = Point(pt(refs["U3"], pad))
                (m,) = [s for s in shapes if s.contains(p)]
                windows.append(m)
            web = min(x.distance(y) for x, y in combinations(windows, 2))
            assert web > 4.5 * 0.0254
        flashes = Counter((int(x), int(y)) for x, y in re.findall(rb"X(-?\d+)Y(-?\d+)D03", paste))
        expected = Counter()
        for r in [*source, "U2"]:
            for p in kids(refs[r], "pad"):
                x, y = pt(refs[r], p)
                assert "F.Paste" in g(p, "layers")
                expected[round((x - ox) * 1e6), round((oy - y) * 1e6)] += 1
        assert expected == flashes
    return f"| {key} | {min_track:.3f} | {rules['min_clearance']:.3f} | {gap[0]:.3f} | {web:.3f} | {hole_gap:.3f} | {len(via)} | {len(pos)} | {sum(expected.values())} |"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    lines = [
        "| Model | Track | Clearance rule | IC pad gap | U3 mask web | Via bore to SMD | Vias | SMT | Paste |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in ("XQ", "OL", "PI"):
        lines.append(audit(key))
    print("\n".join(lines))
