"""Regenerate the family check table from KiCad 10, sexpdata and Shapely."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import shutil
import subprocess
import sys

import sexpdata
from shapely.affinity import rotate, translate
from shapely.geometry import box, Point, Polygon, LineString
from shapely.ops import unary_union

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root / "XQ - XIAO and QT Py" / "scripts"))
from planes import children, node, net, value, fills, check, carrier_ground

# Centres in the fabrication plots, from the bottom-left origin.
models = {"XQ": (20.0, 35.5, 50), "OL": (20.0, 35.5, 46), "PI": (39.63, 23.5, 58)}


def run(work, *args):
    result = subprocess.run(["kicad-cli", *args], cwd=work, text=True, capture_output=True)
    if result.returncode:
        print(result.stdout, result.stderr[-500:])
        if "-o" in args:
            p = work / args[args.index("-o") + 1]
            if p.is_file():
                print(p.read_text())
        result.check_returncode()


def plot_checks(work, x, y, paste_count):
    def gerber(ext):
        path, = work.glob("*." + ext)
        data = path.read_text()
        check("%MOMM*%" in data and "%FSLAX46Y46*%" in data, "Unexpected units")
        return data

    def region(text):
        return Polygon([(int(a) / 1e6, int(b) / 1e6) for a, b in
                        re.findall(r"X(-?\d+)Y(-?\d+)D0[12]\*", text)]).buffer(0)

    square = box(x-6.5, y-6.5, x+6.5, y+6.5)
    masks = [region(v) for v in re.findall(r"G36\*(.*?)G37\*", gerber("gts"), re.S)]
    check(sum(m.symmetric_difference(square).area < 1e-6 for m in masks) == 1,
          "Expected a single 13 mm square in F.Mask")
    copper = gerber("gtl")
    check("%LPC*%" not in copper, "Inspect subtractive Gerber features")
    # An X2 object net remains active across successive G36 polygons.
    active, polygons = None, []
    for token in re.finditer(r"%TO\.N,([^*]+)\*%|%TD(?:\.N)?\*%|G36\*(.*?)G37\*", copper, re.S):
        if token[2] is None:
            active = token[1]
        elif active == "/GND":
            polygons.append(region(token[2]))
    ground = unary_union(polygons)
    check(ground.covers(square), "Front Gerber does not expose solid GND under U2")
    # This family uses circular or rounded rectangular flashes for paste.
    paste = gerber("gtp")
    flashes = 0
    check("G36*" not in paste and "D01*" not in paste, "Unexpected paste geometry")
    tools = {}
    for key, shape, params in re.findall(r"%ADD(\d+)(C|RoundRect),([0-9.X-]+)\*%", paste):
        args = list(map(float, params.split("X")))
        if shape == "C":
            tools[key] = (args[0]/2, args[0]/2)
        else:
            check(args[-1] == 0, "Rotated aperture")
            tools[key] = tuple(args[0] + max(map(abs, args[i:-1:2])) for i in (1, 2))
    for row in paste.splitlines():
        if t := re.fullmatch(r"D(\d+)\*", row):
            w, h = tools[t[1]]
        if flash := re.fullmatch(r"X(\d+)Y(\d+)D03\*", row):
            a, b = int(flash[1])/1e6, int(flash[2])/1e6
            check(square.disjoint(box(a-w, b-h, a+w, b+h)), "Paste on U2 ground window")
            flashes += 1
    check(flashes == paste_count == paste.count("D03*"), "Check stencil count")
    job, = work.glob("*.gbrjob")
    specs = json.loads(job.read_text())["GeneralSpecs"]
    check((specs["LayerNumber"], specs["BoardThickness"], specs["Finish"]) == (4, 1.6, "ENIG"),
          "Check fabrication stack")
    return ground.boundary.distance(square)


def geometry(b, model):
    # Use SparkFun's spelling and connector pin order across the family.
    labels = [t[1] for t in children(b, "gr_text")
              if value(t, "layer") in ("F.SilkS", "B.SilkS") and "qwiic" in t[1].casefold()]
    check("Qwiic" in labels and all("Qwiic" in text for text in labels),
          f"{model} connector legend should read Qwiic")
    ports = [fp for fp in children(b, "footprint") if ":JST_SH_SM04B-SRSS-TB_1x04" in fp[1]]
    check(ports, f"Missing {model} four-pin Qwiic connector")
    for port in ports:
        pins = {pad[1]: net(pad) for pad in children(port, "pad") if pad[1].isdigit()}
        check(pins == {"1": "GND", "2": "3V3", "3": "SDA", "4": "SCL"},
              f"Check {model} Qwiic pin order")
    stack = node(node(b, "setup"), "stackup")
    layers = [(p[1], value(p, "thickness")) for p in children(stack, "layer")
              if p[1].endswith(".Cu") or p[1].startswith("dielectric")]
    check(layers == [("F.Cu", .035), ("dielectric 1", .18), ("In1.Cu", .018),
                     ("dielectric 2", 1.114), ("In2.Cu", .018), ("dielectric 3", .18),
                     ("B.Cu", .035)], "Stack mismatch")
    zones = fills(b)
    gnd, ref = zones["F.Cu", "GND"], carrier_ground(zones)
    rail = "PI_5V" if model == "PI" else "RF_5V"
    for plane in (ref, zones["In2.Cu", rail], zones["In2.Cu", "3V3"]):
        check(plane.geom_type == "Polygon" and plane.is_valid, "Split reference or power region")
    if model == "OL":
        for z in (ref, zones["In2.Cu", rail], zones["In2.Cu", "3V3"]):
            check(z.disjoint(box(132.7, 26.01, 151.46, 41.99)), "Ethernet keepout")
            check(z.disjoint(box(156.01, 99.71, 159.99, 102.29)), "JP1 inner keepout")
        supply = [v for v in children(b, "via") if net(v) == rail]
        check(len(supply) == 4 and all(zones["In2.Cu", rail].covers(Point(node(v, "at")[1:3]))
                                        for v in supply), "Check OL radio feed")
    u, = [f for f in children(b, "footprint") if f[1].endswith((":NiceRF_39x21", ":NiceRF_39x21_SMA"))]
    ux, uy, *angle = node(u, "at")[1:]

    def project(r):
        local = box(*node(r, "start")[1:3], *node(r, "end")[1:3])
        return translate(rotate(local, -(angle or [0])[0], origin=(0, 0)), ux, uy)

    rects = children(u, "fp_rect")
    window, = [project(r) for r in rects if value(r, "layer") == "F.Mask"]
    lands = [project(r) for r in rects if value(r, "layer") == "F.Fab" and project(r).area < 30]
    check(sorted(round(l.area, 5) for l in lands) == [9, 25], "Missing underside outlines")
    check(all(window.contains(l) for l in lands) and gnd.covers(window), "U2 ground coverage")
    signals = [v for v in children(b, "segment") if net(v) != "GND" and value(v, "layer") == "F.Cu"]
    def trace(t):
        return LineString([node(t, k)[1:3] for k in ("start", "end")])
    signal_gap = min(window.distance(trace(t)) - value(t, "width")/2 for t in signals)
    vias = children(b, "via")
    via_gap = min(window.distance(Point(node(v, "at")[1:3])) - value(v, "size")/2 for v in vias)
    check(min(via_gap, signal_gap) > .2, "Window is too close to a via or signal")
    clocks = [t for t in children(b, "segment") if net(t) == "SCK"]
    check(clocks and all(t in signals for t in clocks)
          and not any(net(v) == "SCK" for v in vias), "SCK must stay on the front")
    for t in clocks:
        remaining = trace(t).buffer(value(t, "width")/2).difference(ref)
        for fp in children(b, "footprint"):
            fx, fy, *a = node(fp, "at")[1:]
            for p in children(fp, "pad"):
                if str(p[2]) == "thru_hole" and net(p) == "SCK":
                    centre = translate(rotate(Point(node(p, "at")[1:3]), -(a or [0])[0],
                                              origin=(0, 0)), fx, fy)
                    remaining = remaining.difference(centre.buffer(1.14))
        check(remaining.area < .00001, f"SCK reference gap {remaining.bounds}")
    return signal_gap, via_gap, min(window.boundary.distance(l) for l in lands)


def check_model(model):
    folder, = root.glob(model + " - */design")
    name = "RESOWares-Botaurus-" + model
    pcb, sch = name+".kicad_pcb", name+".kicad_sch"
    for file in (pcb, sch):
        doc = sexpdata.loads((folder/file).read_text())
        check(value(node(doc, "title_block"), "rev") == "0.1", "Check hardware revision")
    result = geometry(sexpdata.loads((folder/pcb).read_text()), model)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)/"design"
        shutil.copytree(folder, work, ignore=shutil.ignore_patterns("3D", "*.lck", "*.kicad_prl", "*-backups"))
        run(work, "sch", "erc", "--exit-code-violations", "-o", "erc.rpt", sch)
        for options in ([], ["--refill-zones", "--save-board"]):
            run(work, "pcb", "drc", "--all-track-errors", "--schematic-parity",
                "--exit-code-violations", *options, "-o", "drc.rpt", pcb)
        check(result == geometry(sexpdata.loads((work/pcb).read_text()), model), "Refill changed geometry")
        run(work, "pcb", "export", "gerbers", "--use-drill-file-origin", "--layers",
            "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,F.Paste", "-o", "plots/", pcb)
        edge = plot_checks(work/"plots", *models[model])
    check(edge > .20, "Insufficient GND beyond mask opening")
    return (*result, edge)


if __name__ == "__main__":
    lines = ["# Botaurus v0.1 family checks", "",
             "Each model passed ERC, saved and refilled DRC, schematic parity and stack checks.",
             "Every v0.1 board includes the [SMA breakaway](../tools/sma/). See the [nine pairing checks](../tools/sma/checks.txt).",
             "All three boards use the Qwiic spelling and the GND, 3.3 V, SDA, SCL pin order.",
             "SCK stays on L1 over L2 ground outside the clock header clearances. No SCK vias.",
             "The front mask plot has one 13 × 13 mm window over solid GND. No paste touches it.",
             "", "Distances from the window edge in mm. The module margin uses the two nominal F.Fab outlines.", "",
             "| Model | Nearest L1 signal trace | Nearest via annulus | Module margin | GND beyond window | Stencil openings on board |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for key, (_, _, count) in models.items():
        signal, via, margin, edge = check_model(key)
        row = f"| Botaurus-{key} | {signal:.3f} | {via:.3f} | {margin:.3f} | {edge:.3f} | {count} |"
        print(row, flush=True)
        lines.append(row)
    lines.extend(["", "These checks cover the design files only. Confirm module fit, ground identity and thermal behaviour on hardware."])
    (here/"checks.md").write_text("\n".join(lines)+"\n")
