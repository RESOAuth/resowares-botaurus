"""Regenerate the family check table from KiCad 10, sexpdata and Shapely."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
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
sys.path.insert(0, str(here / "sma"))
from audit import solid

# Centres in the fabrication plots, from the bottom-left origin.
models = {"XQ": (19.85, 34.45, 50), "OL": (19.85, 34.45, 46), "PI": (38.58, 23.65, 58)}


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

    square = box(x-7.5, y-7.5, x+7.5, y+7.5)
    masks = [region(v) for v in re.findall(r"G36\*(.*?)G37\*", gerber("gts"), re.S)]
    check(sum(m.symmetric_difference(square).area < 1e-6 for m in masks) == 1,
          "Expected a single 15 mm square in F.Mask")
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


def access_openings(b, model):
    # Measure the routed profile itself, independently of the silkscreen.
    if model == "XQ":
        board = solid(b, (110, 100))
        aperture = box(119, 77, 126, 84).difference(board)
        check(aperture.geom_type == "Polygon" and aperture.bounds == (119.95, 77.49, 125.45, 82.99)
              and abs(aperture.area - (5.5**2 - (4 - math.pi) * .75**2)) < .012,
              "Check the 5.5 mm square XIAO battery opening and its R0.75 corners")
    elif model == "PI":
        board = solid(b, (140, 75))
        notch = box(149, 102, 163, 126).difference(board)
        throat = notch.intersection(LineString([(149, 110), (163, 110)]))
        check(notch.geom_type == "Polygon" and notch.bounds == (150.5, 103, 162, 126)
              and throat.bounds == (152.25, 110, 160.25, 110) and abs(notch.area - 8 * 23) < .01
              and notch.intersection(LineString([(149, 126), (163, 126)])).length == 11.5,
              "Check the open PI cable notch and flared mouth")


def geometry(b, model):
    access_openings(b, model)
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
    check(layers == [("F.Cu", .035), ("dielectric 1", .18), ("In1.Cu", .035),
                     ("dielectric 2", 1.08), ("In2.Cu", .035), ("dielectric 3", .18),
                     ("B.Cu", .035)], "Stack mismatch")
    zones = fills(b)
    gnd = zones["F.Cu", "GND"]
    ref = zones["In1.Cu", "GND"] if model == "PI" else carrier_ground(zones)
    if model == "PI":
        inner_ground = zones["In2.Cu", "GND"]
        check(inner_ground.geom_type == "Polygon" and inner_ground.is_valid, "PI L3 carrier and strip ground")
    power_layer = "In1.Cu" if model == "PI" else "In2.Cu"
    rail = "PI_5V" if model == "PI" else "RF_VCC"
    for plane in (ref, zones[power_layer, rail], zones[power_layer, "3V3"]):
        check(plane.geom_type == "Polygon" and plane.is_valid, "Split reference or power region")
    if model == "OL":
        for z in (ref, zones[power_layer, rail], zones[power_layer, "3V3"]):
            check(z.disjoint(box(132.7, 26.01, 151.46, 41.99)), "Ethernet keepout")
            check(z.disjoint(box(156.01, 99.71, 159.99, 102.29)), "JP1 inner keepout")
    # The PI switch separates the incoming rail from the L1 radio supply.
    # PI takes 5 V to JP1 on L2 and L4. The output of the selector feeds the switch.
    cluster = {"PI": (127.7, 80.2), "XQ": (111.15, 96.0144), "OL": (128.40, 122.7844)}
    feed = [v for v in children(b, "via") if net(v) == rail]
    local = [v for v in feed if Point(node(v, "at")[1:3]).distance(Point(cluster[model])) < 1.6]
    check(len(feed) == {"PI": 4, "XQ": 8, "OL": 8}[model] and len(local) == 4,
          f"{model} needs four local 5 V vias")
    check(all(value(v, "drill") == .30 and zones[power_layer, rail].covers(Point(node(v, "at")[1:3]))
              for v in feed), f"{model} 5 V feed drill or plane contact")
    if model == "XQ":
        check(zones["In2.Cu", "VBUS"].equals(zones["B.Cu", "VBUS"]) and
              all(zones["In2.Cu", "VBUS"].covers(Point(x, 67.54)) for x in (130.32, 134.13)),
              "XQ VBUS must connect U1.14 and J2.1 on L3 and L4")
        for name, xs in (("VBUS", (125.3, 126.2)), ("RF_VCC", (119.5, 120.4))):
            sides = ("In2.Cu", "B.Cu")
            group = [v for v in children(b, "via") if net(v) == name and node(v, "at")[2] < 69]
            check({tuple(node(v, "at")[1:3]) for v in group} ==
                  {(x, y) for x in xs for y in (66.35, 67.25)}
                  and all(value(v, "drill") == .30 and
                          zones[side, name].covers(Point(node(v, "at")[1:3])) for v in group for side in sides),
                  f"XQ JP1 via group on {name}")
    if model != "PI":
        # The switchless boards have a solid front power pour between the
        # four radio vias, the fitted capacitor bank and the VCC contact.
        direct = zones["F.Cu", rail]
        check(direct.geom_type == "Polygon" and not direct.interiors and
              all(direct.covers(Point(node(v, "at")[1:3]).buffer(.325)) for v in local),
              f"{model} radio copper fill or via contact")
        # Check each pattern relative to its radio VCC land.
        vx, vy = {"XQ": (112.2, 97.4144), "OL": (129.5, 124.5344)}[model]
        offsets = {(round(x - vx, 5), round(y - vy, 5))
                   for via in local for x, y in [node(via, "at")[1:3]]}
        if model == "XQ":
            expected = {(x, -1.4) for x in (-2.4, -1.5, -0.6, 0.3)}
            chamfer = 2.40
        else:
            expected = {(x, y) for x in (-1.55, -0.65) for y in (-2.2, -1.3)}
            chamfer = 2.20
        check(offsets == expected, f"{model} radio 5 V via placement")
        # Sample either side of the upper 45 degree boundary at two locations.
        for dx in (-0.20, 0.90):
            check(direct.covers(Point(vx + dx, vy + dx - chamfer + 0.10)) and
                  not direct.covers(Point(vx + dx, vy + dx - chamfer - 0.10)),
                  f"{model} VCC chamfer")
        if model == "OL":
            # C4.1 faces VCC. The header branch skirts the grounded C4.2 pad.
            runs = [t for t in children(b, "segment")
                    if net(t) == rail and value(t, "layer") == "F.Cu"]
            spine = unary_union([LineString([node(t, k)[1:3] for k in ("start", "end")])
                                 for t in runs if value(t, "width") >= 1.15])
            check(spine.covers(LineString([(126.03, 115.5844), (126.03, 125.8344)])) and
                  spine.covers(LineString([(126.03, 124.5344), (129.5, 124.5344)])),
                  "OL 5 V feed through C1-C4 and VCC")
            check(spine.covers(LineString([(126.03, 124.9344), (123.98, 126.9844),
                                           (123.98, 128.8), (126.03, 130.85)])),
                  "OL J1.1 branch around the C4 ground pad")
    caps = {p[2]: f for f in children(b, "footprint") for p in children(f, "property")
            if p[1] == "Reference" and p[2].startswith("C")}
    for name in ("C1", "C2", "C3", "C4", "C5"):
        f = caps[name]
        spare = name in ("C1", "C2")
        check(("dnp" in map(str, node(f, "attr"))) == spare, f"{model} {name} population")
        pads = children(f, "pad")
        check({net(p) for p in pads} == {"GND", "3V3" if name == "C5" else "RF_VCC"},
              f"{model} {name} supply")
        check(all(("F.Paste" in node(p, "layers")) != spare and "F.Mask" in node(p, "layers")
                  for p in pads), f"{model} {name} mask or paste")
    for name in ("C1", "C2", "C3"):
        check(node(caps[name], "at")[1] == node(caps["C3"], "at")[1], f"{model} bank alignment")
    if model == "XQ":
        check(node(caps["C4"], "at")[1:] == [110.7, 93.9644, 90] and
              any(net(v) == "GND" and node(v, "at")[1:] == [112.5, 93.0144]
                  for v in children(b, "via")), "XQ C4 orientation and adjacent ground via")
    if model == "OL":
        check(node(caps["C4"], "at")[1:] == [126.03, 126.7844, -90] and
              any(net(v) == "GND" and node(v, "at")[1:] == [127.405, 127.7344]
                  for v in children(b, "via")), "OL C4 orientation and adjacent ground via")
    u, = [f for f in children(b, "footprint") if f[1].endswith((":NiceRF_39x21", ":NiceRF_39x21_SMA"))]
    ux, uy, *angle = node(u, "at")[1:]

    def project(r):
        local = box(*node(r, "start")[1:3], *node(r, "end")[1:3])
        return translate(rotate(local, -(angle or [0])[0], origin=(0, 0)), ux, uy)

    rects = children(u, "fp_rect")
    window, = [project(r) for r in rects if value(r, "layer") == "F.Mask"]
    # In module coordinates, x increases towards pin 18 and y towards the antennas.
    mask, = [r for r in rects if value(r, "layer") == "F.Mask"]
    x0, y0 = node(mask, "start")[1:3]
    x1, y1 = node(mask, "end")[1:3]
    check((x0, y0, x1, y1) == (-7.65, -1.58, 7.35, 13.42), "U2 mask registration")
    # NiceRF v1.3 bottom views (39 x 21 mm). These are nominal fit checks only.
    opening = box(19.5-y1, 10.5-x1, 19.5-y0, 10.5-x0)
    for radio, contacts in {
        "1121F33-2G4": [(15.36, 3.22, 5.50, 5.51), (8.44, 13.47, 4.09, 2.71)],
        "1121F33-1G9": [(15.36, 3.30, 5.50, 6.42), (9.68, 12.32, 4.00, 5.00)],
    }.items():
        for x, y, w, h in contacts:
            check(opening.contains(box(x, y, x+w, y+h)), f"Nominal {radio} contact coverage")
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
    expected = {"F.Cu", "B.Cu"} if model in ("XQ", "PI") else {"F.Cu"}
    check({value(t, "layer") for t in clocks} == expected
          and sum(net(v) == "SCK" for v in vias) == int(model == "PI"), f"{model} SCK layers or vias")
    if model == "XQ":
        check(all(t in signals for t in children(b, "segment") if net(t) == "IRQ"),
              "XQ IRQ must stay on L1")
        nss = unary_union([trace(t) for t in children(b, "segment")
                           if net(t) == "NSS" and value(t, "layer") == "B.Cu"])
        check(nss.boundary.equals(Point(115.08, 70.08).union(Point(136.67, 113.26))),
              "XQ NSS must run on L4 between U1.2 and J4.6")
        check(all(trace(t).bounds[1] >= 115.8 if t in signals else trace(t).bounds[3] <= 115.8
                  for t in clocks), "XQ SCK should change layers at J4.7")
    for t in clocks:
        plane = ref if t in signals else zones[power_layer, "3V3"]
        if model == "PI":
            plane = zones["In1.Cu" if t in signals else "In2.Cu", "GND"]
        remaining = trace(t).buffer(value(t, "width")/2).difference(plane)
        for fp in children(b, "footprint"):
            fx, fy, *a = node(fp, "at")[1:]
            for p in children(fp, "pad"):
                if str(p[2]) == "thru_hole" and net(p) == "SCK":
                    centre = translate(rotate(Point(node(p, "at")[1:3]), -(a or [0])[0],
                                              origin=(0, 0)), fx, fy)
                    remaining = remaining.difference(centre.buffer(1.14))
        if model == "PI":
            for via in vias:
                if net(via) == "SCK":
                    remaining = remaining.difference(Point(node(via, "at")[1:3]).buffer(.60))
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
             "Each board has four local 0.30 mm supply vias. PI uses L2 and XQ and OL use L3. XQ has four vias on each side of JP1. The MCU 5 V feed uses L3 and L4. OL shares four radio vias across JP1 and JP2.",
             "C1 and C2 are unpopulated with exposed lands and no paste. C3 is fitted on the same radio supply.",
             "XQ SCK runs on L4 over L3 3V3 to J4.7 and on L1 to the module. OL uses L1. PI uses L4 over L3 ground and L1 over L2 ground, with one SCK via.",
             "The front mask plot has one 15 × 15 mm window over solid GND. No paste touches it.",
             "", "Distances from the window edge in mm. The module margin uses the two nominal LoRa2021F33-2G4 F.Fab outlines.", "",
             "| Model | Nearest L1 signal trace | Nearest via annulus | Module margin | GND beyond window | Stencil openings on board |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for key, (_, _, count) in models.items():
        signal, via, margin, edge = check_model(key)
        row = f"| Botaurus-{key} | {signal:.3f} | {via:.3f} | {margin:.3f} | {edge:.3f} | {count} |"
        print(row, flush=True)
        lines.append(row)
    lines.extend(["", "These checks cover the design files only. Confirm module fit, ground identity and thermal behaviour on hardware."])
    (here/"checks.md").write_text("\n".join(lines)+"\n")
