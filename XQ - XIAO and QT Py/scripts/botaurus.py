"""Check the editable Botaurus design and plot prototype review files with KiCad 10."""
import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import planes
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
NAME = "RESOWares-Botaurus-XQ"
SCH, PCB = NAME + ".kicad_sch", NAME + ".kicad_pcb"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"


def require(test, why):
    if not test:
        raise SystemExit(why)


def cli(work, *args):
    process = subprocess.run(["kicad-cli", *args], cwd=work, text=True, capture_output=True)
    if process.returncode:
        detail = ""
        if "-o" in args:
            report = work / args[args.index("-o") + 1]
            if report.is_file() and report.suffix == ".rpt":
                detail = report.read_text()
        raise SystemExit(f"{process.args} failed\n{process.stdout}\n{process.stderr}\n{detail}")
    return process.stdout.strip()


def previews(work, dest):
    # Keep solder paste out of the illustrations. Source footprints are unchanged.
    src = (work / PCB).read_text().replace(' "F.Mask" "F.Paste")', ' "F.Mask")')
    src = src.replace('(color "Black")', '(color "#092229F9")')
    for label, side in [("bare-modules", "top"), ("bare-headers", "bottom"),
                        ("modules", "top"), ("headers", "bottom"), ("assembly", "top"), ("qtpy", "top"),
                        ("expander", "top")]:
        bare = label.startswith("bare")
        board = work / (label + ".kicad_pcb")
        board.write_text(re.sub(r'\(model ".*?\n\t\t\)', '', src, flags=re.S) if bare else src)
        if label == "qtpy":
            board.write_text(src.replace("XIAO-socketed.step", "QTPy-S3-socketed.step"))
        if label == "expander":
            # Remove only the plug-in module to show the SMT parts between the sockets.
            board.write_text(re.sub(r'\(model "[^"]*XIAO-socketed.step".*?\n\t\t\)', '', src, flags=re.S))
        w, h, zoom, extra = 1436, 2048, ".90", []
        if label == "assembly":
            w, h, zoom = 2090, 1960, ".785"
            extra = ["--rotate", "-13,15,-26", "--perspective"]
        cli(work, "pcb", "render", "--side", side, "--use-board-stackup-colors",
            "--quality", "basic", "--background", "transparent", "--zoom", zoom,
            "-w", str(w), "-h", str(h), "--light-camera", ".11", "--light-top", ".40",
            "--light-bottom", ".40", "--light-side", ".28", *extra, "-o", dest / (label + ".png"), board)


def rules(work, checks):
    cli(work, "sch", "erc", "--exit-code-violations", "-o", checks / "erc.rpt", SCH)
    for suffix, opts in [("saved", []), ("refilled", ["--refill-zones", "--save-board"])]:
        cli(work, "pcb", "drc", "--all-track-errors", "--schematic-parity",
            "--exit-code-violations", *opts, "-o", checks / f"drc-{suffix}.rpt", PCB)
    cli(work, "sch", "export", "netlist", "--format", "kicadxml", "-o", "nets.xml", SCH)
    nets = {}
    for net in ET.parse(work / "nets.xml").findall("nets/net"):
        nets[net.get("name").lstrip("/")] = {a.get("ref") + "." + a.get("pin") for a in net.findall("node")}
    spec = (ROOT / "verification/Nets.txt").read_text()
    expected = {name: set(nodes) for name, *nodes in (line.split() for line in spec.splitlines())}
    require(nets == expected, "Schematic changed. Compare nets.xml with verification/Nets.txt.")
    (checks / "Nets.txt").write_text(spec)
    return {pin: name for name, pins in expected.items() for pin in pins}


def holes(path):
    tools, result = {}, []
    for line in path.read_text().splitlines():
        if m := re.fullmatch(r'(T\d+)C([\d.]+)', line):
            tools[m[1]] = float(m[2])
        elif line in tools:
            diameter = tools[line]
        elif m := re.fullmatch(r'X([-\d.]+)Y([-\d.]+)', line):
            result.append((float(m[1]), float(m[2]), diameter))
    return result


def copper(path):
    """Read component pad flashes in the X2 plot. Positions are bottom-left, in mm."""
    layer = path.read_text()
    require("%MOMM*%" in layer and "%FSLAX46Y46*%" in layer, "Unexpected Gerber scale")
    pads = {}
    pin = None
    for line in layer.splitlines():
        if line.startswith("%TO.P,"):
            pin = ".".join(line[6:-2].split(",")[:2])
        elif line.startswith("%TO.N,"):
            net = line[6:-2].lstrip("/")
        elif line == "%TD*%":
            pin = None
        elif pin and (m := re.fullmatch(r"X(\d+)Y(\d+)D03\*", line)):
            require(pin not in pads, "Duplicate pad " + pin)
            pads[pin] = (net, int(m[1])/1e6, int(m[2])/1e6)
            pin = None
    return pads


def check_legend(fab):
    """Check plotted ink in the header rows and the rear connection table."""
    def strokes(ext):
        data = next(fab.glob("*." + ext)).read_text()
        require("%MOMM*%" in data and "%FSLAX46Y46*%" in data, "Check legend units")
        pens = {int(n):float(w) for n,w in re.findall(r"%ADD(\d+)C,([.\d]+)\*%", data)}
        pen = None
        for line in data.splitlines():
            if m := re.fullmatch(r"D(\d+)\*",line):
                pen = pens.get(int(m[1]))
            if m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([12])\*",line):
                x,y = int(m[1])/1e6,69-int(m[2])/1e6
                if pen and m[3] == "1":
                    yield (min(px,x)-pen/2, min(py,y)-pen/2, max(px,x)+pen/2, max(py,y)+pen/2, pen)
                px,py = x,y

    def bounds(paths,x,y,dx,dy):
        ink = [p for p in paths if p[0]>x-dx and p[1]>y-dy and p[2]<x+dx and p[3]<y+dy]
        require(ink and min(p[4] for p in ink) >= .15, f"Missing or narrow legend at {x}, {y}")
        return min(p[0] for p in ink), min(p[1] for p in ink), max(p[2] for p in ink), max(p[3] for p in ink)

    front, rear = list(strokes("gto")), list(strokes("gbo"))
    # Measure the printed strokes, including the descender in "Py", against the MCU centre and the legend area above the radio window.
    for y, a, b, halfwidth in [(10.16, 8.9, 11.1, 3), (40.13, 39.2, 41.25, 5)]:
        upper = bounds(front, 20, a, halfwidth, 1.08)
        lower = bounds(front, 20, b, halfwidth, 1.08)
        require(all(abs((row[0]+row[2])/2-20) < .01 for row in (upper, lower))
                and abs((upper[1]+lower[3])/2-y) < .01 and lower[1]-upper[3] > .7,
                f"Check centred module lettering at {y} mm")
    # VCC reads left to right, on the pad and via centreline, beyond the ground via.
    x0, y0, x1, y1 = bounds(front, 14.36, 32.4144, 1.5, .8)
    require(.30 < x0-(12.85+.15) < .40 and x1-x0 > 1.9 and abs((y0+y1)/2-32.4144) < .01,
            "Check VCC to the right of the radio ground via")
    require(not any(28.3 < top < 67.9 and abs((x0+x1)/2-20) < 10.7 and
                    (x1-x0 > 20 or (abs(abs((x0+x1)/2-20)-10.65) < .02 and bottom-top > 1.4))
                    for x0, top, x1, bottom, _ in front), "Unexpected radio outline")
    # Mirror Gerber X to inspect the rear with the USB edge at the top.
    def fills(ext):
        silk = next(fab.glob("*." + ext)).read_text()
        for region in re.findall(r"G36\*(.*?)G37\*", silk, re.S):
            yield [(int(x)/1e6, 69-int(y)/1e6)
                   for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", region)]
    points = [(40-x, y) for contour in fills("gbo") for x,y in contour]
    marks = {}
    for name, cx in [("OSHW", 7.676), ("RESOAuth", 31.136)]:
        selected = [(x,y) for x,y in points if abs(x-cx) < 4.5 and 22 < y < 31]
        require(selected, f"Missing {name} rear artwork")
        xs, ys = zip(*selected)
        require(abs((min(xs)+max(xs))/2-cx) < .01 and abs(min(ys)-22.95) < .01
                and abs(max(ys)-29.97) < .01, f"Check {name} logo alignment")
        inner = max(xs) if cx < 20 else min(xs)
        require(abs(abs(inner-20)-8.4) < .01, "Check spacing to rear text")
        marks[name] = [round(max(xs)-min(xs), 2), round(max(ys)-min(ys), 2)]
    # Fulmar's six WEEE polygons sit on the rear above the lower right M3 hole.
    weee = [[(40-x, y) for x,y in contour] for contour in fills("gbo")
            if contour and all(x < 8 and y > 54 for x,y in contour)]
    require(len(weee) == 6, "Check all six WEEE shapes, including the lower bar")
    xs, ys = zip(*(point for contour in weee for point in contour))
    require(abs((min(xs)+max(xs))/2 - 36.5) < .01 and abs(max(xs)-min(xs)-5.24) < .01
            and abs(min(ys)-55.1) < .01 and abs(max(ys)-61.6) < .01,
            "Check WEEE alignment above the rear mounting hole")
    require(any(min(y for x,y in part) > 60.8 and len(part) == 5 for part in weee),
            "Check the bar below the crossed-out bin")
    marks["WEEE"] = [round(max(xs)-min(xs), 2), round(max(ys)-min(ys), 2)]
    # The triangle points towards U3.1 on the lower left of the expander.
    marker = {(round(x,4), round(y,4)) for contour in fills("gto") for x,y in contour}
    require(marker == {(17.63, 26.6225), (17.63, 27.3775), (18.33, 27.0)},
            "Check the pin 1 triangle beside the expander")
    # Measure the printed stroke edges of R4/R5, accounting for glyph side bearings.
    upper = bounds(front, 24.05, 22.875, .75, 1.32)
    lower = bounds(front, 24.05, 26.638, .75, 1.68)
    require(abs(upper[2] - lower[2]) < .005, "Check the 4K7 / 100K column")
    left = max(upper[2], lower[2])
    centre = (left + 40) / 2
    brand = bounds(front, centre, 23.55, 6.4, 1.2)
    product = bounds(front, centre, 26.05, 6.4, 1.2)
    version = bounds(front, centre, 28.25, 6.4, .8)
    margins = [[round(p[0]-left, 4), round(40-p[2], 4)] for p in (brand,product,version)]
    require(abs(margins[1][0]-margins[1][1])<.005 and min(margins[1])>1.7 and
            all(abs(row[2]-product[2])<.005 for row in (brand,version)) and
            abs(product[1]-brand[3]-.73)<.005 and abs(version[1]-product[3]-.623)<.005,
            "Check stacked front title beside EXP")
    for y in (31.98, 34.78, 55.56):
        x0, y0, x1, y1 = bounds(rear, 20, y, 8, .18)
        require(abs(x0-12.67)<.005 and abs(x1-27.33)<.005 and abs(y1-y0-.16)<.005,
                "Check rear table width and alignment")
    for x, y, target in [(3.2,8.5,8.5), (3.2,19.22,19.22)]:
        x0, y0, x1, y1 = bounds(front, x, y, 1.8, .8)
        require(abs((x0+x1)/2-3.2)<.005 and abs((y0+y1)/2-target)<.005,
                "Check alignment of 100K and Qwiic")
    # R2 copper starts at 12.05 - 1.40/2 = 11.35 mm. Centre the printed address in that gap.
    a, b, c, d = bounds(front, 5.675, 24.05, 4.5, .75)
    require(abs(a-(11.35-c))<.005 and abs((b+d)/2-24.05)<.005
            and min(a,11.35-c)>2.0, "Check EXP address under Qwiic")
    for y in (22.14,24.62):
        a, _, b, _ = bounds(rear, 20, y, 6.45, 1.23)
        require(abs((a+b)/2-20)<.15 and b-a > 9, "Rear title alignment")
    # Measure whitespace to the last MCU socket labels and the top rule of the table.
    rx_bottom = bounds(rear, 14.9, 17.78, 2.1, .85)[3]
    tx_bottom = bounds(rear, 25.1, 17.78, 2.1, .85)[3]
    title_top = bounds(rear,20,22.14,5.5,1.15)[1]
    text_end = bounds(rear,20,28.562,5.5,.8)[3]
    rule_top = bounds(rear,20,31.98,8.55,.2)[1]
    gap_top = title_top - max(rx_bottom,tx_bottom)
    gap_bottom = rule_top - text_end
    require(gap_top > 2.8 and abs(gap_top-gap_bottom) < .01, "Centre the rear inscription")
    require(not any(a[1] < 55 and a[3]-a[1]>15 for a in rear),
            "Remove rear header outline strokes")
    # Rear rectangle X=8..32, Y=56..68 from the USB edge is reserved for the factory.
    require(not any(a<32 and b<68 and c>8 and d>56 for a,b,c,d,_ in rear)
            and not any(8<x<32 and 56<y<68 for x,y in points), "Keep the factory legend area clear")
    for i in (1, 2, 4, 5, 6, 7, 8, 9):
        y = 36.0 + 2.04*i
        a, b, c, d = bounds(rear, 20, y, 2.05, .25)
        require(abs(c-a-3.88)<.01 and abs(d-b-.18)<.01, f"Check direct link on row {i+1}")
    # The exposed pad radius is 0.85 mm plus 0.051 mm mask expansion.
    # A rear header body extends 1.27 mm from the post centre.
    gaps = []
    for face, left, right, pin, radius, first, count in [
        (front,9.45,11.20,8.57,.901,2.54,8), (rear,13.26,17.60,12.38,.901,2.54,7),
        (rear,9.84,11.85,8.57,1.27,20.32,1),
        (front,.5,5.18,6.03,.901,35.56,8), (rear,7.23,11.55,6.03,1.27,35.56,8)]:
        for sign in (1,-1):
            for i in range(count):
                cx = 20+sign*((left+right)/2-20)
                a,_,b,_ = bounds(face,cx,first+2.54*i,(right-left)/2,.8)
                if sign < 0:
                    a,b = 40-b,40-a
                gaps.append((a-pin if left>pin else pin-b)-radius)
    require(len(gaps)==64 and min(gaps)>=.15 and max(gaps)<=.30, f"Check header legend gaps {gaps}")
    return {"front_name_centre_mm": round(centre, 4), "front_name_left_right_gaps_mm": margins,
            "inscription_gaps_mm": [round(gap_top,3),round(gap_bottom,3)], "logo_dimensions_mm": marks, "factory_silk_area_mm": [24,12], "pin_labels":len(gaps), "min_gap_mm":round(min(gaps),3), "max_gap_mm":round(max(gaps),3)}


def check_rear_map(board, pads):
    """Read the rear silk from the KiCad source with USB up and check it against X2 pads."""
    design = board.read_text()
    labels = [(round(142.7-float(x), 3), round(float(y)-65, 3), name)
              for name, x, y in re.findall(
                  r'\(gr_text\s+"([^"]+)"\s+\(at\s+([\d.]+)\s+([\d.]+)[^)]*\)'
                  r'\s+\(layer\s+"B\.SilkS"\)', design)]
    def expect(x, y, name, tolerance=.03):
        found = [s for u, v, s in labels if abs(u-x) < .03 and abs(v-y) < tolerance]
        require(found == [name], f"Expected {name} near rear ({x}, {y}), found {found}")

    require(not re.search(r'\(gr_text\s+"U3(?: P[01])?"', design), "Check for stray U3 labels")
    require(not re.search(r'\(gr_text\s+"EXT(?: P[01])?"',design), "Check the EXP legend")
    expect(20, 22.14, "RESOWares")
    expect(19.941, 24.62, "Botaurus-XQ")
    require(not any(y > 55.56 for _,y,_ in labels), "Remove text below rear table")
    front = [(round(float(x)-102.7, 3), round(float(y)-65, 3), name)
             for name,x,y in re.findall(
                 r'\(gr_text\s+"([^"]+)"\s+\(at\s+([\d.]+)\s+([\d.]+)[^)]*\)'
                 r'\s+\(layer\s+"F\.SilkS"\)', design)]
    for x,y,title in [(19.825,21.06,"EXP"),(3.2,8.54,"100K"),(3.200,19.219,"Qwiic"),
                      (5.707,24.110,"TCA9537 0x49"),
                      (1.65,29.08,"47uF"),(2.614,32.414,"0.1uF"),
                      (33.119,23.62,"RESOWares"),(32.213,26.12,"Botaurus-XQ"),(37.116,28.27,"v0.1")]:
        require((x,y,title) in front, f"Check front label {title}")
    for name in ("XIAO", "QT Py", "NiceRF", "LoRa2021F33-2G4", "VCC"):
        require(sum(t == name for _, _, t in front) == 1, f"Check module label {name}")
    require(not any("U2" in name or "1  VCC" in name or name == "LR2021" for _, _, name in front),
            "Unexpected radio reference on front legend")
    vertical = re.findall(r'\(gr_text\s+"(4K7|100K|0\.1uF)"\s+\(at\s+([\d.]+)\s+([\d.]+)\s+90\)'
                          r'\s+\(layer\s+"F\.SilkS"\)', design)
    require(len(vertical)==5, "Check five vertical passive values")
    for name,x,y in vertical:
        target = (round(float(x)-102.7,3),round(float(y)-65,3),name)
        require(target in front, "Check passive value orientation")
    require(sorted(t for t in front if t[0]>10 and t[2] in ("4K7","0.1uF","100K")) ==
            [(12.05,25.91,"4K7"),(14.15,25.91,"4K7"),(16.6,26.252,"0.1uF"),
             (24.08,22.875,"4K7"), (24.08,26.638,"100K")],
            "Align each vertical value with its component")
    require(not any(name in {"SUB", "2G4", "SUB GHz", "2.4 GHz"} for _,_,name in front),
            "Check for leftover antenna legends")
    expect(20, 3.32, "JP1")
    expect(20, 26.71, "CUT  JP1 TO ISOLATE")
    expect(20, 28.562, "MCU 5V FROM RADIO")
    require([t for x,y,t in labels if 17 < x < 23 and y < 6] == ["JP1"],
            "Keep the local cut link legend clear")
    # Read each row from the USB end.
    left = "5V GND 3V3 D10/MO D9/MI D8/SCK D7/RX".split()
    right = "A0/D0 A1/D1 A2/D2 A3/D3 SDA/D4 SCL/D5 TX/D6".split()
    u2 = "VCC GND GND GND CE GND GND GND ANT ANT-2G4 GND SCK NSS BUSY MOSI MISO RESET IRQ".split()
    for x, y, pins in [(13.325,2.54,left), (26.675,2.54,right),
                        (7.34,35.56,u2[17:9:-1]), (32.66,35.56,u2[:8])]:
        for i, name in enumerate(pins):
            expect(x, y+2.54*i, name)
    expect(30.09,20.32,"P2")
    expect(9.91,20.32,"P3")
    expect(15.28,33.43,"MCU")
    expect(24.72,33.43,"RADIO")
    rows = [("5V","U1.14",1), ("GND","U1.13",2), ("D0","U1.1",18), ("D1","U1.2",13),
            ("D3","U1.4",14), ("D8","U1.9",12), ("D9","U1.10",16), ("D10","U1.11",15),
            ("EXP P0","U3.1",5), ("EXP P1","U3.2",17)]
    for i, (name, host, radio) in enumerate(rows):
        y = round(36.0+2.04*i, 2)
        expect(15.28,y,name)
        expect(24.72,y,u2[radio-1])
        a, b = pads[host][0], pads[f"U2.{radio}"][0]
        if host == "U1.14":
            expect(20,y,"-/-")
            require((a,b)==(pads["JP1.1"][0],pads["JP1.2"][0]), "Check rear 5 V row")
            continue
        require(a == b == u2[radio-1], f"Check rear map row {i+1} against copper")
        if a=="NSS":
            expect(20,y,"-R-")
            require(pads["R1.2"][0]==a and pads["R1.1"][0]=="3V3", "Check R1")
    return {"pad_labels":32, "connection_rows":len(rows), "5V":"-/-", "NSS":"-R-"}


def check_routing(board, pads, drilled):
    """Check signal via count and the front clock through J2 with a short tap to J4."""
    source = board.read_text()
    vias = re.findall(r'\(via\s+\(at ([.\d]+) ([.\d]+)\)\s+\(size 0\.65\)\s+'
                      r'\(drill 0\.3\)\s+\(layers "F\.Cu" "B\.Cu"\)\s+\(net "/([^"]+)"\)', source)
    by_net = Counter(n for _, _, n in vias)
    require(by_net == {"GND": 40, "RESET": 1, "P3": 1, "VBUS": 2, "RF_5V": 4, "3V3": 3} and len(vias) == source.count("(via\n"),
            "Check 40 ground stitches, two expander vias and nine supply vias")
    xy = Counter((round(float(x)-102.7, 3), round(134-float(y), 3)) for x, y, _ in vias)
    require(xy == Counter((x, y) for x, y, d in drilled if d == .30), "Check 0.30 mm via drill positions")
    guards = {(round(float(x)-102.7, 3), round(float(y)-65, 3)) for x,y,n in vias if n == "GND"}
    require({(33,14), (34.84,14), (36.6,14), (36.6,17), (36.5,54.25), (36.60, 36.83), (36.60, 46.73)} <= guards, "Check SCK ground strip")
    pattern = (r'\(segment\s+\(start ([.\d]+) ([.\d]+)\)\s+\(end ([.\d]+) ([.\d]+)\)'
               r'\s+\(width ([.\d]+)\)\s+\(layer "([FB])\.Cu"\)\s+\(net "/([^"]+)"\)')
    segments = re.findall(pattern, source)
    require(len(segments) == source.count("(segment\n"), "Could not read all tracks")
    for name in ("VBUS", "RF_5V"):
        feed = [(layer, float(width)) for *_, width, layer, n in segments if n == name]
        require(feed and all(w == 1.0 for layer, w in feed), "Check 1 mm 5 V rail")
    # Front-view coordinates in mm, measured from the USB end.
    pair = {(round(float(x)-102.7, 3), round(float(y)-65, 3)) for x,y,n in vias if n == "VBUS"}
    require(pair == {(22.3,1.35), (23.2,1.35)}, "Check the pair of MCU power vias")
    require({layer for *_, layer, n in segments if n == "VBUS"} == {"F", "B"}, "Check the VBUS feed")
    # Check both faces of the exposed bridge. Keep a 0.60 mm wide path
    # from the edge to the main rail free of tracks and via lands.
    rail = False
    for x, y, u, v, width, face, name in segments:
        a, b = sorted(round(float(i)-102.7, 6) for i in (x,u))
        top = round(min(float(y), float(v))-65, 6)
        r = float(width)/2
        if b+r <= 19.7 or a-r >= 20.3:
            continue
        require(top-r >= 4.0, f"{name} crosses the JP1 cut path on {face}")
        if name == "RF_5V" and face == "B" and a <= 19.7 and b >= 20.3 and y == v:
            rail = round(top-r-1.35-.31, 3) == 2.34
    require(rail, "Check 2.34 mm from the inner edge of the bridge to the 5 V trunk")
    require(all(abs(float(x)-122.7) >= .625 or float(y) >= 69.325 for x,y,_ in vias),
            "Via in JP1 cut path")
    require(pads["C1.1"] == ("RF_5V", 6.75, 36.5856) and pads["C2.1"] == ("RF_5V", 6.75, 39.92)
            and pads["J3.1"][1] == 6.03, "Check the aligned supply lands and header offset")
    require(pads["C1.2"] == ("GND",4.85,36.5856) and pads["C2.2"] == ("GND",3.8,39.92),
            "Check radio capacitor returns")
    require({(4.50,31.08),(4.50,34.50),(3.80,27.08),(15.43,24),(12.85,32.414)} <= guards
            and (3.08,32.414) not in guards, "Check the radio and expander ground vias")
    supply_vias = {(round(float(x)-102.7,3), round(float(y)-65,3)) for x,y,n in vias if n == "RF_5V"}
    require(supply_vias == {(6.75,31.08),(6.75,33.7),(16.8,1.35),(17.7,1.35)}, "Check RF supply stitches")
    for face, ys in [("F",[29.08,31.08,32.4144,33.7,34.84]), ("B",[29.65,31.08,33.7,34.84])]:
        feed = [frozenset(((round(float(x)-102.7,4),round(float(y)-65,4)),
                           (round(float(u)-102.7,4),round(float(v)-65,4))))
                for x,y,u,v,_,side,n in segments if n == "RF_5V" and side == face
                and max(float(x),float(u)) <= 109.45 and min(float(y),float(v)) >= 94]
        expected = [frozenset(((6.75,y),(6.75,v))) for y,v in zip(ys,ys[1:])]
        expected.append(frozenset(((6.03,35.56),(6.75,34.84))))
        require(Counter(feed)==Counter(expected), "Check radio supply for gaps and duplicate segments")
    require(any(n=="RF_5V" and face=="F" and {float(x),float(u)}=={109.45,112.2}
                and float(y)==float(v)==97.4144 for x,y,u,v,_,face,n in segments), "Check U2 VCC feed")
    edges = {}
    def point(x, y):
        return round(float(x)-102.7, 6), round(134-float(y), 6)
    for x, y, u, v, width, face, name in segments:
        if name in ("SCK", "MISO", "MOSI", "CE", "P2", "SCL", "SDA"):
            require(face == "F", f"{name} should stay on the front")
        if name != "SCK":
            continue
        a, b = point(x, y), point(u, v)
        edges.setdefault(a, []).append(b)
        edges.setdefault(b, []).append(a)
    # J4.7 is the only SCK tap. Verify its length and its junction before
    # walking the remaining unbranched line from the MCU to the radio.
    tap = pads["J4.7"][1:]
    require(len(edges.get(tap, [])) == 1, "Check the single SCK connection to J4.7")
    junction, = edges.pop(tap)
    tap_length = math.dist(tap, junction)
    require(len(edges[junction]) == 3 and junction[1] == tap[1]
            and 0 < junction[0] - tap[0] <= 1.4, "Check the short horizontal SCK tap to J4.7")
    edges[junction].remove(tap)
    pins = [pads[p][1:] for p in ("U1.9", "J2.6")] + [junction, pads["U2.12"][1:]]
    path = [pins[0]]
    while path[-1] != pins[-1]:
        options = [p for p in edges.get(path[-1], []) if p not in path]
        require(len(options) == 1, "Check SCK for a branch or missing track")
        path.append(options[0])
    require([p for p in path if p in pins] == pins and len(edges) == len(path)
            and sum(map(len, edges.values())) == 2*(len(path)-1), "Check SCK header order and stubs")
    require(max(x for x,y in path) > 37, "SCK should run outside both right headers")
    length = sum(math.dist(a,b) for a,b in zip(path, path[1:]))
    total = sum(math.hypot(float(x)-float(u), float(y)-float(v)) for x, y, u, v, *_ in segments)
    return {"track_segments": len(segments), "track_length_mm": round(total, 3), "vias_by_net": dict(sorted(by_net.items())),
            "signal_vias": 2, "power_vias": 9, "SCK": {
                "path": ["U1.9", "J2.6", "U2.12"], "side": "front", "length_mm": round(length, 3),
                "tap": {"pad": "J4.7", "length_mm": round(tap_length, 4)},
                "total_length_mm": round(length + tap_length, 3)}}


def radio_stencil(paste):
    """Read the U2 edge flashes in mm, using the lower-left plot origin."""
    tools = re.findall(r"D(\d+)\*\n%TO.C,U2\*%", paste)
    require(len(tools) == 1, "Expected one radio aperture group")
    values = re.findall(r"%ADD"+tools[0]+r"RoundRect,([\d.X-]+)\*%", paste)
    require(len(values) == 1, "Missing rounded U2 stencil aperture")
    r, *corners, angle = map(float, values[0].split("X"))
    w, h = (round(2*(r+max(map(abs, corners[i::2]))), 6) for i in (0, 1))
    require((w, h, r, angle) == (3, 1.6, .192, 0), "Check U2 paste against the 3 x 1.6 mm lands")
    group = paste.split("%TO.C,U2*%")[1].split("%TD*%")[0]
    points = [(int(x)/1e6, int(y)/1e6) for x,y in re.findall(r"X(\d+)Y(\d+)D03\*", group)]
    require(len(points) == 18 and len(set(points)) == 18, "Print all 18 radio edge lands")
    return [(x, y, w, h, r) for x, y in points]


def plot(work, fab, pins):
    cli(work, "pcb", "export", "gerbers", "--use-drill-file-origin", "--layers", LAYERS,
        "-o", str(fab) + "/", PCB)
    cli(work, "pcb", "export", "drill", "--drill-origin", "plot", "--generate-tenting", "--excellon-separate-th",
        "-o", str(fab) + "/", PCB)
    profile = next(fab.glob("*.gm1")).read_text()
    xy = re.findall(r"X(-?\d+)Y(-?\d+)", profile)
    bounds = [(min(v), max(v)) for v in (list(map(int, a)) for a in zip(*xy))]
    require(bounds == [(0, 40000000), (0, 69000000)], "Profile or plot origin changed")
    top = next(fab.glob("*.gtl"))
    pads = copper(top)
    back = copper(next(fab.glob("*.gbl")))
    require(not any(p.startswith("JP1.") for p in pads), "JP1 should be on the rear")
    pads.update({p: row for p, row in back.items() if p.startswith("JP1.")})
    require({p: row[0] for p, row in pads.items()} == pins, "Gerber pin nets differ from schematic")
    rear = next(fab.glob("*.gbl")).read_text()
    link = re.findall(r"%TO.C,JP1\*%\s+G36\*(.*?)G37\*", rear, re.S)
    require(len(link) == 1 and "%TO.C,JP1*%" not in top.read_text(), "JP1 bridge must be on B only")
    corners = {(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", link[0])}
    require(corners == {(x, y) for x in (19460000, 20540000) for y in (67340000, 67960000)},
            "Unexpected 0.62 mm rear bridge geometry")
    # Check all four copper plots at the centre of the JP1 cut.
    for copper_file in (top, next(fab.glob("*.g1")), next(fab.glob("*.g2")), next(fab.glob("*.gbl"))):
        limit = 65000000 if copper_file.suffix in (".g1", ".g2") else 64200000
        for region in re.findall(r"G36\*(.*?)G37\*", copper_file.read_text(), re.S):
            if copper_file.suffix == ".gbl" and region == link[0]:
                continue
            pts = [(int(x), int(y)) for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", region)]
            for (x,y), (u,v) in zip(pts, pts[1:]+pts[:1]):
                if min(x,u) <= 20000000 < max(x,u):
                    require(y+(v-y)*(20000000-x)/(u-x) <= limit, f"Copper pour in JP1 cut path on {copper_file.name}")
    # At the centre of the cut, the two mask contours must differ.
    def window_edges(ext):
        hits = []
        for region in re.findall(r"G36\*(.*?)G37\*", next(fab.glob(ext)).read_text(), re.S):
            points = [(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", region)]
            for (x, y), (u, v) in zip(points, points[1:] + points[:1]):
                if min(x, u) <= 20000000 < max(x, u):
                    y_hit = round(y + (v-y)*(20000000-x)/(u-x))
                    if 66600000 < y_hit < 68600000:
                        hits.append(y_hit)
        return sorted(hits)
    require(window_edges("*.gbs") == [67250000, 68050000] and window_edges("*.gts") == [],
            "Check the rear mask opening at the JP1 bridge")
    # F.Mask exposes an exact square in the ground pour without adding a paste land.
    mask = next(fab.glob("*.gts")).read_text()
    regions = re.findall(r"G36\*(.*?)G37\*", mask, re.S)
    openings = [planes.Polygon([(int(x)/1e6, int(y)/1e6)
                  for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", r)]) for r in regions]
    require(sum(p.equals(planes.box(13.5, 9.5, 26.5, 22.5)) for p in openings) == 1,
            "Expected the 13 mm U2 ground opening on F.Mask")
    # Independent expectations in the view looking at the radio, USB uppermost.
    for i in range(7):
        y = round(66.46 - 2.54*i, 2)
        for pin, x in [(f"J1.{i+1}", 8.57), (f"J2.{i+1}", 31.43),
                       (f"U1.{i+1}", 12.38), (f"U1.{14-i}", 27.62)]:
            require(pads[pin][1:] == (x, y), f"Check USB orientation and spacing of {pin}")
    for i in range(1, 19):
        x, y = ((9.5, 5-i) if i <= 9 else (30.5, i-14))
        require(pads[f"U2.{i}"][1:] == (x, round(20.87 + 3.9289*y, 5)), f"Radio land {i} changed")
    # Model both banks on a standard A-E / F-J board. No two pins may
    # share a five-hole contact. Count the first occupied position as 1.
    contacts = set()
    for ref, col, start, count in [("J1","B",1,8), ("J2","I",1,8),
                                   ("J3","A",14,8), ("J4","J",14,8)]:
        index = "ABCDE..FGHIJ".index(col)
        for i in range(count):
            pin = f"{ref}.{i+1}"
            want = (round(6.03+2.54*index, 2), round(69-2.54*(start+i), 2))
            require(pads[pin][1:] == want, f"Check breadboard grid of {pin}")
            bank = (index > 4, start+i)
            require(bank not in contacts, f"Shared terminal strip at {pin}")
            contacts.add(bank)
    require(len(contacts) == 32, "Check breadboard pin count")
    for i in range(8):
        for ref, land in [("J3", i+1), ("J4", 18-i)]:
            require(pads[f"{ref}.{i+1}"][0] == pads[f"U2.{land}"][0], f"Check U2 land {land}")
    require(pads["JP1.1"] == ("VBUS", 21, 67.65) and pads["JP1.2"] == ("RF_5V", 19, 67.65),
            "Check JP1 placement and direction")
    for name, nodes in [("VBUS", {"U1.14", "JP1.1"}),
                        ("RF_5V", {"J2.1", "J3.1", "JP1.2", "U2.1", "C1.1", "C2.1"})]:
        require({p for p, row in pads.items() if row[0] == name} == nodes, "Check supply " + name)
    drilled = holes(fab / (NAME + "-PTH.drl"))
    nonplated = fab / (NAME + "-NPTH.drl")
    mounts = holes(nonplated)
    require("NonPlated" in nonplated.read_text() and len(mounts) == 4 and
            set(mounts) == {(x, y, 3.2) for x in (3.5, 36.5) for y in (3.5, 65.5)},
            "Check the four M3 mounting holes and 33 x 62 mm pattern")
    for net, wanted in {
        "SDA": {"J5.3","J1.5","U1.5","R2.2","U3.9"},
        "SCL": {"J5.4","J1.6","U1.6","R3.2","U3.8"},
        "3V3": {"J5.2","J2.3","U1.12","R1.1","R2.1","R3.1","R4.1","R5.1","U3.10","C3.1"},
        "NSS": {"U1.2","R1.2","J4.6","J1.2","U2.13"},
        "CE": {"U3.1","J3.5","U2.5"}, "RESET": {"U3.2","R5.2","J4.2","U2.17"},
        "EXP_RST": {"U3.6","R4.2"}, "unconnected-(U3-~{INT}-Pad7)": {"U3.7"},
        "P2": {"J1.8","U3.3"}, "P3": {"J2.8","U3.4"}, "RX": {"J2.7","U1.8"},
        "TX": {"J1.7","U1.7"}, "D2": {"J1.3","U1.3"},
    }.items():
        require({p for p, row in pads.items() if row[0] == net} == wanted, "Check " + net)
    # Reject any front SMT land that intrudes into the host envelope.
    # USB at top. Use a 19.2 x 21 mm rectangle, wider than the socket body.
    half = {"J5":(.9,.6), "R1":(.70,.5125), "R2":(.70,.5125), "R3":(.70,.5125),
            "C1":(.50,.725), "C2":(.575,1.35), "C3":(.725,.50), "U3":(.135,.725),
            "R4":(.70,.5125), "R5":(.70,.5125), "U2":(1.5,.8)}
    for pin, (_,x,y) in pads.items():
        part = pin.split(".")[0]
        if part in half:
            dx,dy = half[part]
            require(x+dx<=10.4 or x-dx>=29.6 or 69-y-dy>=21.0, "SMT land below MCU at "+pin)
            if part in ("C3","U3","R2","R3","R4","R5"):
                require(21.0 < 69-y-dy and 69-y+dy < 28.38, "Check inter-module spacing for "+pin)
    # DGS top view rotated counterclockwise. Pin 1 is at bottom left.
    for i, name in enumerate(["CE","RESET","P2","P3","GND","EXP_RST",
                              "unconnected-(U3-~{INT}-Pad7)","SCL","SDA","3V3"]):
        x = round(18.825 + .50*min(i,9-i), 3)
        require(pads[f"U3.{i+1}"] == (name,x,42.0 if i<5 else 46.4), "Check U3 pinout and pitch")
    require(pads["C3.2"][0]=="GND" and math.dist(pads["C3.1"][1:],pads["U3.10"][1:])<2.6,
            "Check expander bypass placement")
    for num, net in enumerate(("GND","3V3","SDA","SCL"),1):
        require(pads[f"J5.{num}"] == (net,5.2,57.5-num), "Check Qwiic order and orientation")
    require(pads["R1.1"]==("3V3",5.5,59.5875) and pads["R1.2"]==("NSS",5.5,61.4125),
            "Check rotated R1 pull-up")
    require(all(pads["J5.MP"+i][0] == "GND" for i in "12"), "Check J5 locking tabs")
    pth = {pin: val for pin, val in pads.items() if pin.startswith(("U1.","J1.","J2.","J3.","J4."))}
    require(back == {p: row for p, row in pads.items() if p in pth or p.startswith("JP1.")}, "Through pads differ across layers")
    hits = Counter((x, y, size) for x, y, size in drilled if size != .3)
    sizes = {"U1": 1.05, "J1": 1.05, "J2": 1.05, "J3": 1.05, "J4": 1.05}
    require(hits == Counter((x, y, sizes[p.split(".")[0]]) for p, (_, x, y) in pth.items()),
            "Check plated drills against header and component lands")
    paste = next(fab.glob("*.gtp")).read_text()
    apertures = Counter((int(x)/1e6, int(y)/1e6) for x,y in re.findall(r"X(\d+)Y(\d+)D03\*",paste))
    require({(x,y) for x,y,*_ in radio_stencil(paste)} ==
            {pads[f"U2.{n}"][1:] for n in range(1,19)}, "Check radio paste positions")
    require("G36*" not in paste and "D01*" not in paste and paste.count("D03*") == 50
            and len(apertures) == 50 and apertures == Counter(
        row[1:] for p, row in pads.items() if p.startswith(("U2.", "J5.", "C1.", "C2.", "C3.", "R1.", "R2.", "R3.", "R4.", "R5.", "U3."))),
            "Check 32 assembly and 18 pre-tinning apertures. No paste on JP1 or the ground square.")
    return drilled + mounts, pads


def parts(work, dest):
    cli(work, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "--use-drill-file-origin", "--exclude-dnp", "-o", dest / "Footprints.csv", PCB)
    cli(work, "sch", "export", "bom", "--fields", "Reference,Value,Footprint,DNP", "-o", "bom.csv", SCH)

    def keyed(path, key):
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        data = {r[key]: r for r in rows}
        require(len(rows) == len(data), f"Duplicate in {path}")
        return data

    bom = keyed(work / "bom.csv", "Reference")
    pos = keyed(dest / "Footprints.csv", "Ref")
    spec = keyed(ROOT / "assembly/parts.csv", "Reference")
    require(bom.keys() == spec.keys() and pos.keys() == spec.keys(), "Assembly references differ")
    require({ref for ref,row in bom.items() if row["DNP"]} == set(), "Unexpected unpopulated part")
    require(all(pos[j]["Side"] == "bottom" for j in ("J1", "J2", "J3", "J4")),
            "Header mounting sides differ")
    for ref, row in spec.items():
        require(row["Quantity"] == "1", "Check population of " + ref)
        require(bom[ref]["Value"] == pos[ref]["Val"] == row["Value"] and
                bom[ref]["Footprint"] == "Botaurus:" + row["Package"] and
                pos[ref]["Package"] == row["Package"] and pos[ref]["Side"] == row["Side"],
                "Check side, part or footprint of " + ref)
    require(all(pos[r]["Package"]=="Header_1x08" for r in ("J1","J2","J3","J4")), "Match outer strips")
    for ref, value in [("R1","100k"),("R2","4.7k"),("R3","4.7k"),("R4","4.7k"),("R5","100k"),("C3","100 nF"),("U3","TCA9537DGS")]:
        require(pos[ref]["Side"]=="top" and pos[ref]["Val"]==value, "Check SMT population of " + ref)
    require(pos["C1"]["Val"]==pos["C3"]["Val"] and pos["C1"]["Package"]==pos["C3"]["Package"],
            "Use the same bypass capacitor")
    for ref, expected in [("R1",(5.5,60.5,90)), ("J5",(3.2,55,-90)), ("U3",(19.825,44.2,90)), ("C1", (5.80,36.5856,180)), ("C2", (5.275,39.92,180))]:
        require(tuple(float(pos[ref][k]) for k in ("PosX","PosY","Rot")) == expected,
                "Check placement for " + ref)
    require((float(pos["U2"]["PosX"]), float(pos["U2"]["PosY"]), float(pos["U2"]["Rot"])) ==
            (20, 20.87, 0), "Check module orientation and centroid")


def check_open_link(work, checks):
    """Remove the JP1 net-tie exception and bridge on a disposable board.

    Also split the mask window in this model so DRC can check for a second
    copper path without a mask-bridge warning. Keep the actual filled zones.
    """
    board = work / PCB
    fp = work / "library/Botaurus.pretty/CutLink.kicad_mod"
    for file, side in [(board, "B"), (fp, "F")]:
        data = file.read_text()
        tie = '(net_tie_pad_groups "1, 2")'
        require(data.count(tie) == 1, "Check JP1 net tie")
        start = data.index("(fp_poly", data.index(tie))
        mask = data.index(f'(layer "{side}.Mask")', start)
        stop = re.compile(r'\(layer "[FB].Mask"\)\s*(?:\(uuid "[^"]+"\)\s*)?\)').match(data, mask).end()
        removed = data[start:stop]
        require(removed.count(f'(layer "{side}.Cu")') == 1 and removed.count(f'(layer "{side}.Mask")') == 1,
                "Unexpected JP1 primitive order")
        file.write_text((data[:start] + data[stop:]).replace(tie, ""))
    cli(work, "pcb", "drc", "--all-track-errors", "--schematic-parity", "--exit-code-violations",
        "-o", checks / "jp1-cut.rpt", PCB)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "previews", "review"])
    action = parser.parse_args().action
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp) / "design"
        shutil.copytree(ROOT / "design", work, ignore=shutil.ignore_patterns(".history", "*.kicad_prl", "*.lck", "*-backups"))
        checks, fab, assy, images = [Path(tmp)/s for s in ("verification", "manufacturing", "assembly", "previews")]
        for folder in (checks, fab, assy, images):
            folder.mkdir()
        if action == "previews":
            previews(work, images)
            shutil.copytree(images, BUILD / images.name, dirs_exist_ok=True)
            return
        pins = rules(work, checks)
        drilled, pads = plot(work, fab, pins)
        saved = planes.verify(ROOT / "design" / PCB, pads)
        refilled = planes.verify(work / PCB, pads)
        require(saved == refilled, "Saved copper does not match the refill checks")
        refilled.update(planes.stack_check(fab))
        parts(work, assy)
        summary = {"kicad": cli(work, "version"), "board_mm": [40, 69],
                   "four_layer_checks": refilled,
                   "routing": check_routing(work / PCB, pads, drilled),
                   "legend": check_legend(fab),
                   "rear_map": check_rear_map(work / PCB, pads),
                   "mounting": {"npth_mm": 3.2, "count": 4, "centres_mm": [33, 62]},
                    "xiao_rows_mm": 22.86, "radio_rows_mm": 27.94,
                   "inner_rows_mm": 15.24, "pitch_mm": 2.54,
                   "breadboard": {"J1": "B1-B8", "J2": "I1-I8", "J3": "A14-A21", "J4": "J14-J21",
                                  "distinct_terminal_strips": 32},
                   "drill_counts_mm": dict(sorted(Counter(h[2] for h in drilled).items())),
                   "JP1": {"default": "closed", "from_usb_edge_mm": 1.35, "to_main_rail_mm": 2.34, "rear_bridge_mm": 0.62, "mask_window_mm": 0.80},
                   "mcu_smd_keep_clear_mm": {"width":19.2, "depth_from_usb_edge":21.0},
                   "radio_capacitor_shift_mm": 0.72, "vertical_legends": ["4K7","4K7","0.1uF","4K7","100K"],
                   "verified_copper_pads": len(pads), "paste_lands": 50,
                   "U2": {"edge_paste_lands": 18, "ground_paste": False, "factory_placement": False},
                   "qwiic": {"J5": ["GND","3V3","SDA","SCL"], "pullups_ohms": 4700},
                   "U3": {"part":"TCA9537DGS", "address":"0x49", "P0":"CE", "P1":"RESET", "P2":"J1.8", "P3":"J2.8",
                          "expander_reset":"R4 4.7k to 3V3", "radio_reset":"R5 100k to 3V3", "INT":"NC"},
                   "NSS": {"XIAO_ESP32S3": 2, "QT_Py_ESP32_S3": 17, "pullup_ohms":100000},
                   "pcb_sha256": hashlib.sha256((ROOT / "design" / PCB).read_bytes()).hexdigest()}
        (checks / "checks.json").write_text(json.dumps(summary, indent=2) + "\n")
        publish = [checks]
        if action == "review":
            from guide import guide, overview
            cli(work, "sch", "export", "pdf", "--exclude-pdf-property-popups", "--exclude-pdf-metadata",
                "-o", assy / "Schematic.pdf", SCH)
            previews(work, images)
            guide(assy / "Assembly.pdf", images, pads, drilled)
            overview(assy / "Power.pdf", images)
            layers = sorted(f for f in fab.iterdir() if f.suffix in
                            {".gtl", ".g1", ".g2", ".gbl", ".gto", ".gbo", ".gts", ".gbs", ".gm1", ".drl"})
            require(len(layers) == 11, "Check Gerber or drill file set")
            archive = fab / "RESOWares_Botaurus_XQ_0.1_PCBWay_Fab_REVIEW.zip"
            with ZipFile(archive, "w", ZIP_DEFLATED) as z:
                for path in layers:
                    z.write(path, path.name)
            with ZipFile(archive) as z:
                require(z.testzip() is None, "Damaged archive")
            publish.extend([assy, fab, images])
        # Destructive only inside TemporaryDirectory, after all production plots.
        check_open_link(work, checks)
        for folder in publish:
            shutil.copytree(folder, BUILD / folder.name, dirs_exist_ok=True)
        print("Passed ERC, DRC, parity, L2 / L3 reference coverage, four copper X2 layers, copper net and footprint checks, header fit, plated drills, M3 mounting holes, Qwiic, U3 pinout and SMD pull-ups, legend spacing, rear pin map, routing and via counts, DNP, paste, BOM, rear link and cut simulation.")


if __name__ == "__main__":
    main()
