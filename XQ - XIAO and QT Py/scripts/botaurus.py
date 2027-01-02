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
    hybrid = {}
    aperture = None
    rounded = {}
    for code, geometry in re.findall(r"%ADD(\d+)RoundRect,([\d.X-]+)\*%", layer):
        radius, *corners, angle = map(float, geometry.split("X"))
        rounded[code] = tuple(round(2*(radius + max(map(abs, corners[i::2]))), 6)
                              for i in (0, 1)) + (angle,)
    for line in layer.splitlines():
        if m := re.fullmatch(r"D(\d+)\*", line):
            aperture = m[1]
        elif line.startswith("%TO.P,"):
            pin = ".".join(line[6:-2].split(",")[:2])
        elif line.startswith("%TO.N,"):
            net = line[6:-2].lstrip("/")
        elif line == "%TD*%":
            pin = None
        elif pin and (m := re.fullmatch(r"X(\d+)Y(\d+)D03\*", line)):
            flash = (net, int(m[1])/1e6, int(m[2])/1e6)
            # KiCad groups both flashes for one numbered land under one X2 attribute.
            if pin.startswith("U1.") and path.suffix == ".gtl":
                hybrid.setdefault(pin, []).append((flash, aperture))
            else:
                require(pin not in pads, "Duplicate pad " + pin)
                pads[pin] = flash
                pin = None
    if path.suffix == ".gtl":
        require(set(hybrid) == {f"U1.{i}" for i in range(1, 15)}, "Check U1 pin count")
        for name, lands in hybrid.items():
            require(len(lands) == 2, f"Missing hole or toe at {name}")
            (hole, _), (toe, code) = sorted(lands, key=lambda row: abs(row[0][1]-20))
            # The 4.06 mm land starts 0.25 mm inboard and ends on the header centre.
            require(rounded.get(code) == (4.06, 1.7, 0), f"Check joined copper size at {name}")
            dx = -1.78 if hole[1] < 20 else 1.78
            require(toe == (hole[0], round(hole[1]+dx, 6), hole[2]), f"Check hybrid extension at {name}")
            pads[name] = hole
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
                x,y = int(m[1])/1e6,88.5-int(m[2])/1e6
                if pen and m[3] == "1":
                    yield (min(px,x)-pen/2, min(py,y)-pen/2, max(px,x)+pen/2, max(py,y)+pen/2, pen)
                px,py = x,y

    def bounds(paths,x,y,dx,dy):
        ink = [p for p in paths if p[0]>x-dx and p[1]>y-dy and p[2]<x+dx and p[3]<y+dy]
        require(ink and min(p[4] for p in ink) >= .15, f"Missing or narrow legend at {x}, {y}")
        return min(p[0] for p in ink), min(p[1] for p in ink), max(p[2] for p in ink), max(p[3] for p in ink)

    front, rear = list(strokes("gto")), list(strokes("gbo"))
    # Measure the printed strokes, including the descender in "Py", against the MCU centre and the legend area above the radio window.
    usb_bottom = bounds(front, 20, 2, 1.5, .8)[3]
    for y, a, b, halfwidth, gap in [((usb_bottom+12.49)/2, 6.3, 8.47, 3, .56),
                                     (40.13, 38.95, 41.40, 5, 1.13)]:
        upper = bounds(front, 20, a, halfwidth, 1.08)
        lower = bounds(front, 20, b, halfwidth, 1.08)
        require(all(abs((row[0]+row[2])/2-20) < .01 for row in (upper, lower))
                and abs((upper[1]+lower[3])/2-y) < .01 and lower[1]-upper[3] > gap,
                f"Check centred module lettering at {y} mm")
    # Use actual stroke edges rather than the text anchor for the C4 legend.
    _, _, right, bottom = bounds(front, 8.255, 25.889, .76, 1.8)
    require(abs(right - (8 + .725)) < .001 and
            abs((28.0144 - .5 - .051) - bottom - .22) < .001,
            "Align 0.1uF to the right edge of C4 with 0.22 mm to its mask opening")
    require(not any(12.9 < x0 < x1 < 16 and 31.55 < y0 <= y1 < 33.25
                    for x0, y0, x1, y1, _ in front), "Keep the front VCC legend off the radio footprint")
    require(not any(28.3 < top < 67.9 and abs((x0+x1)/2-20) < 10.7 and
                    (x1-x0 > 20 or (abs(abs((x0+x1)/2-20)-10.65) < .02 and bottom-top > 1.4))
                    for x0, top, x1, bottom, _ in front), "Unexpected radio outline")
    # Mirror Gerber X to inspect the rear with the USB edge at the top.
    def fills(ext):
        silk = next(fab.glob("*." + ext)).read_text()
        for region in re.findall(r"G36\*(.*?)G37\*", silk, re.S):
            yield [(int(x)/1e6, 88.5-int(y)/1e6)
                   for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", region)]
    marks = {}
    # Only the crossed-out bin and its bar remain on the rear.
    weee = [[(40-x, y) for x,y in contour] for contour in fills("gbo")]
    require(len(weee) == 6 and any(min(y for x,y in part) > 29 and len(part) == 5 for part in weee),
            "Check all six WEEE shapes including the bar")
    wx, wy = zip(*(p for part in weee for p in part))
    require(abs((min(wx)+max(wx))/2-31.23) < .01 and abs(min(wy)-22.95) < .01
            and abs(max(wy)-29.97) < .01 and abs(min(wx)-28.4) < .01, "Check rear WEEE alignment")
    marks["WEEE"] = [round(max(wx)-min(wx), 2), round(max(wy)-min(wy), 2)]
    polygons = list(fills("gto"))
    lion = [c for c in polygons if c and all(33 < x < 40 and 14 < y < 22 for x,y in c)]
    require(len(lion) == 3, "Check all three front RESOAuth shapes")
    xs, ys = zip(*(p for contour in lion for p in contour))
    # Centre the front lion between the J2 mask opening and the edge.
    require(abs((min(xs)+max(xs))/2 - (31.43+.897+40)/2)<.001, "Centre the lion alongside the header")
    require(abs(min(xs)-33.428)<.01 and abs(max(xs)-38.898)<.01 and abs(min(ys)-14.43)<.01
            and abs(max(ys)-21.45)<.01, "Check the lion above the front title")
    marks["RESOAuth"] = [round(max(xs)-min(xs), 2), round(max(ys)-min(ys), 2)]
    gear = [c for c in polygons if c and all(33 < x < 40 and 8 < y < 14 for x,y in c)]
    require(len(gear) == 1, "Check the front OSHW gear above the lion")
    gx, gy = zip(*gear[0])
    require(abs(min(gx)-min(xs)) < .001 and abs(max(gx)-max(xs)) < .001, "Align the gear with both edges of the lion")
    marks["OSHW"] = [round(max(gx)-min(gx), 2), round(max(gy)-min(gy), 2)]
    # The triangle points towards U3.1 on the lower left of the expander.
    marker = {(round(x,4), round(y,4)) for contour in polygons if contour not in lion + gear for x,y in contour}
    require(marker == {(17.63, 26.6225), (17.63, 27.3775), (18.33, 27.0)},
            "Check the pin 1 triangle beside the expander")
    # Measure the printed stroke edges of R4/R5, accounting for glyph side bearings.
    upper = bounds(front, 24.05, 22.875, .75, 1.32)
    lower = bounds(front, 24.05, 26.638, .75, 1.68)
    require(abs(upper[2] - lower[2]) < .005, "Check the 4K7 / 100K column")
    left = max(upper[2], lower[2])
    centre = (left + 40) / 2
    brand = bounds(front, centre, 23.55, 6.4, 1.2)
    require(abs(min(ys)-max(gy) - (brand[1]-max(ys))) < .001,
            "Match the gaps from gear to lion and lion to RESOWares")
    product = bounds(front, centre, 26.05, 6.4, 1.2)
    version = bounds(front, centre, 28.25, 6.4, .8)
    margins = [[round(p[0]-left, 4), round(40-p[2], 4)] for p in (brand,product,version)]
    require(abs(margins[1][0]-margins[1][1])<.005 and min(margins[1])>1.7 and
            all(abs(row[2]-product[2])<.005 for row in (brand,version)) and
            abs(product[1]-brand[3]-.73)<.005 and abs(version[1]-product[3]-.623)<.005,
            "Check stacked front title beside EXP")
    for y in (31.98, 34.78, 53.91):
        x0, y0, x1, y1 = bounds(rear, 20, y, 8, .18)
        require(abs(x0-12.67)<.005 and abs(x1-27.33)<.005 and abs(y1-y0-.16)<.005,
                "Check rear table width and alignment")
    for x, y, target in [(3.2,8.5,8.5), (3.2,19.22,19.22)]:
        x0, y0, x1, y1 = bounds(front, x, y, 1.8, .8)
        require(abs((x0+x1)/2-3.2)<.005 and abs((y0+y1)/2-target)<.005,
                "Check alignment of 100K and Qwiic")
    # Centre the plotted rear EXP label, including the side bearings. Measure
    # both ink gaps at the bottom rule with the same table stroke width.
    above = bounds(rear, 20, 52.71, 7.4, .86)
    rule = bounds(rear, 20, 53.91, 7.4, .18)
    exp = bounds(rear, 20, 55.238, 7.4, .85)
    require(abs((exp[0]+exp[2])/2-20)<.001 and abs(rule[1]-above[3]-(exp[1]-rule[3]))<.001,
            "Centre the rear EXP label with equal gaps across the rule")
    for y in (22.14,24.62):
        a, _, b, _ = bounds(rear, 20, y, 6.45, 1.23)
        require(abs((a+b)/2-20)<.15 and b-a > 9, "Rear title alignment")
    # Measure whitespace to the last MCU socket labels and the top rule of the table.
    rx_bottom = bounds(rear, 14.9, 17.78, 2.1, .85)[3]
    tx_bottom = bounds(rear, 25.1, 17.78, 2.1, .85)[3]
    title_top = bounds(rear,20,22.14,5.5,1.15)[1]
    text_end = bounds(rear,20,30.38,7.35,.85)[3]
    rule_top = bounds(rear,20,31.98,8.55,.2)[1]
    gap_top = title_top - max(rx_bottom,tx_bottom)
    gap_bottom = rule_top - text_end
    require(gap_top > 2.8 and gap_bottom > .5, "Check jumper instructions clear the table")
    require(not any(a[1] < 55 and a[3]-a[1]>15 for a in rear),
            "Remove rear header outline strokes")
    # Rear rectangle X=8..32, Y=58..68 from the USB edge is reserved for the factory.
    require(not any(a<32 and b<68 and c>8 and d>58 for a,b,c,d,_ in rear)
            and not any(8<x<32 and 58<y<68 for part in weee for x,y in part), "Keep the factory legend area clear")
    # Measured on the rear Gerber looking through the board, including the
    # 0.09 mm end caps. Both sides of each signal row have 0.72 mm of space.
    r_links = [(16.95,18.88), (20.40,22.33)]
    links = {0: [(16.95,18.80), (21.28,22.33)], 1: [(17.785,18.80), (21.28,22.33)],
             3: r_links, 8: r_links, 9: r_links}
    for i in range(12):
        y = 35.99 + 1.52*i
        ink = sorted((round(a,3),round(c,3)) for a,b,c,d,w in rear if 16.9 < a and c < 22.4
                     and abs(w-.18)<.001 and abs(b-y+.09)<.001 and abs(d-y-.09)<.001)
        require(ink == links.get(i, [(16.95,22.33)]), f"Check aligned link on row {i+1}")
        mcu = bounds(rear, 25.05, y, 2.2, .7)
        require(abs(mcu[0]-22.33-.72)<.002, f"Check MCU alignment on row {i+1}")
        if i!=1:
            func = bounds(rear, 14.18, y, 2.38, .7)
            require(abs(16.95-func[2]-.72)<.002, f"Check FUNC alignment on row {i+1}")
    require(any(tuple(round(v,3) for v in p)==(17.785,35.90,17.965,37.60,.18) for p in rear),
            "Check JP2 joins the JP1 stroke before VCC")
    # The exposed pad radius is 0.85 mm plus 0.051 mm mask expansion.
    # A rear header body extends 1.27 mm from the post centre.
    gaps = []
    for face, left, right, pin, radius, first, count in [
        (rear,13.26,17.60,12.38,.901,2.54,7),
        (rear,9.84,11.85,8.57,1.27,20.32,1),
        (rear,7.23,11.55,6.03,1.27,35.56,8)]:
        for sign in (1,-1):
            for i in range(count):
                cx = 20+sign*((left+right)/2-20)
                a,_,b,_ = bounds(face,cx,first+2.54*i,(right-left)/2,.8)
                if sign < 0:
                    a,b = 40-b,40-a
                gaps.append((a-pin if left>pin else pin-b)-radius)
    require(len(gaps)==32 and min(gaps)>=.15 and max(gaps)<=.30, f"Check header legend gaps {gaps}")
    return {"front_name_centre_mm": round(centre, 4), "front_name_left_right_gaps_mm": margins,
            "inscription_gaps_mm": [round(gap_top,3),round(gap_bottom,3)], "logo_dimensions_mm": marks, "factory_silk_area_mm": [24,10], "pin_labels":len(gaps), "min_gap_mm":round(min(gaps),3), "max_gap_mm":round(max(gaps),3)}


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
    expect(19.982, 55.238, "EXP TCA9537 0x49")
    expect(20.018, 56.98, "*FOR I²C Qwiic AND EXP")
    require(not any(y > 56.98 and name != "GND" for _,y,name in labels),
            "Keep the space below the expander address free for factory markings")
    front = [(round(float(x)-102.7, 3), round(float(y)-65, 3), name)
             for name,x,y in re.findall(
                 r'\(gr_text\s+"([^"]+)"\s+\(at\s+([\d.]+)\s+([\d.]+)[^)]*\)'
                 r'\s+\(layer\s+"F\.SilkS"\)', design)]
    require(not any("TCA9537" in name or "0x49" in name for _,_,name in front), "Expander address belongs on the rear")
    for x,y,title in [(19.825,21.06,"EXP"),(3.2,8.54,"100K"),(3.200,19.219,"Qwiic"),
                      (1.514,24.214,"C1"),(1.514,28.014,"C2"),(1.514,31.814,"C3"),(8.255,25.889,"0.1uF"),
                      (33.119,23.62,"RESOWares"),(32.213,26.12,"Botaurus-XQ"),(37.116,28.27,"v0.1")]:
        require((x,y,title) in front, f"Check front label {title}")
    for name in ("XIAO", "QT Py", "NiceRF", "LoRa Module"):
        require(sum(t == name for _, _, t in front) == 1, f"Check module label {name}")
    pin_names = set("D0 D1 D2 D3 D4 D5 D6 P2 5V G 3V 10 D9 D8 D7 P3 IRQ RST MISO MOSI BUSY NSS SCK GND VCC CE".split())
    require(pin_names.isdisjoint(name for _,_,name in front), "Keep header pin labels on the rear")
    require(not any("U2" in name or "1  VCC" in name or name == "LR2021" for _, _, name in front),
            "Unexpected radio reference on front legend")
    vertical = re.findall(r'\(gr_text\s+"(4K7|100K|0\.1uF)"\s+\(at\s+([\d.]+)\s+([\d.]+)\s+90\)'
                          r'\s+\(layer\s+"F\.SilkS"\)', design)
    require(len(vertical)==6, "Check six vertical passive values")
    for name,x,y in vertical:
        target = (round(float(x)-102.7,3),round(float(y)-65,3),name)
        require(target in front, "Check passive value orientation")
    require(("0.1uF","110.955321","90.889353") in vertical, "Check the vertical 0.1uF above C4")
    require(sorted(t for t in front if t[0]>10 and t[2] in ("4K7","0.1uF","100K")) ==
            [(12.05,25.91,"4K7"),(14.15,25.91,"4K7"),(16.6,26.252,"0.1uF"),
             (24.08,22.875,"4K7"), (24.08,26.638,"100K")],
            "Align each vertical value with its component")
    require(not any(name in {"SUB", "2G4", "SUB GHz", "2.4 GHz"} for _,_,name in front),
            "Check for leftover antenna legends")
    expect(20, 3.77, "JP1")
    expect(20, 8.39, "JP2")
    expect(20, 26.68, "CUT JP1 (5V) TO")
    expect(19.86, 28.53, "ISOLATE RADIO VCC")
    expect(20, 30.38, "BEFORE BRIDGING JP2 (3V3)")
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
    # Anchors vary slightly by glyph bearing. The Gerber check above
    # measures the visible edges. Verify each complete row in reading order.
    def table_row(y):
        return [name for x,h,name in sorted(labels) if 12<x<28 and h==y]

    require(table_row(33.43)==["MCU","FUNC"], "Check rear headings")
    require(pads["U1.13"][0]==pads["U2.2"][0]=="GND", "Check radio and host ground")
    feeds = [("5V","U1.14","JP1"), ("3V3","U1.12","JP2")]
    for i,(source,host,jumper) in enumerate(feeds):
        expected = [source,jumper] + (["VCC"] if i==0 else [])
        require(table_row(round(35.99+1.52*i,2))==expected, f"Check {jumper} legend")
        require(pads[host][0]==pads[jumper+".1"][0] and pads[jumper+".2"][0]==pads["U2.1"][0],
                f"Check {source} feed via {jumper}")
    bus = {"D4":("SDA","J5.3","U3.9","R2"), "D5":("SCL","J5.4","U3.8","R3")}
    rows = [("D0","U1.1",18), ("D1","U1.2",13), ("D3","U1.4",14), ("D8","U1.9",12),
            ("D9","U1.10",16), ("D10","U1.11",15), ("D4","U1.5",None), ("D5","U1.6",None),
            ("EXP P0","U3.1",5), ("EXP P1","U3.2",17)]
    for i,(name,host,radio) in enumerate(rows,start=len(feeds)):
        expected = [name]
        if name in bus:
            signal,connector,expander,resistor = bus[name]
            require(pads[connector][0]==pads[expander][0]==signal, f"Check {signal} and Qwiic")
            expected.extend(["R",signal+"*"])
        else:
            signal = u2[radio-1]
            require(pads[f"U2.{radio}"][0]==signal, f"Check radio pad {radio}")
            resistor = "R1" if signal=="NSS" else None
            if resistor:
                expected.append("R")
            expected.append(signal)
        require(pads[host][0]==signal, f"Check {name} on {host}")
        if resistor:
            require(pads[resistor+".1"][0]=="3V3" and pads[resistor+".2"][0]==signal,
                    f"Check {signal} pull-up {resistor}")
        require(table_row(round(35.99+1.52*i,2))==expected, f"Check rear map row {i+1}")
    return {"pad_labels":32, "connection_rows":len(rows)+len(feeds),
            "VCC":{jumper:source for source,_,jumper in feeds}, "pullups":["NSS","SDA*","SCL*"]}


def check_routing(board, pads, drilled):
    """Check signal vias and the rear clock route through J2.6 and J4.7."""
    source = board.read_text()
    vias = re.findall(r'\(via\s+\(at ([.\d]+) ([.\d]+)\)\s+\(size 0\.65\)\s+'
                      r'\(drill 0\.3\)\s+\(layers "F\.Cu" "B\.Cu"\)\s+\(net "/([^"]+)"\)', source)
    by_net = Counter(n for _, _, n in vias)
    require(by_net == {"GND": 40, "RESET": 1, "P3": 1, "VBUS": 4, "RF_VCC": 8, "3V3": 3} and len(vias) == source.count("(via\n"),
            "Check 40 ground stitches, two signal vias and fifteen supply vias")
    xy = Counter((round(float(x)-102.7, 3), round(153.5-float(y), 3)) for x, y, _ in vias)
    require(xy == Counter((x, y) for x, y, d in drilled if d == .30), "Check 0.30 mm via drill positions")
    guards = {(round(float(x)-102.7, 3), round(float(y)-65, 3)) for x,y,n in vias if n == "GND"}
    require({(33,14), (34.84,14), (36.6,14), (36.6,17), (38.1,36.83), (35.7,43.95), (38.1,48.75)} <= guards, "Check SCK ground strip")
    pattern = (r'\(segment\s+\(start ([.\d]+) ([.\d]+)\)\s+\(end ([.\d]+) ([.\d]+)\)'
               r'\s+\(width ([.\d]+)\)\s+\(layer "([FB])\.Cu"\)\s+\(net "/([^"]+)"\)')
    segments = re.findall(pattern, source)
    require(len(segments) == source.count("(segment\n"), "Could not read all tracks")
    # The 2.54 mm header pitch leaves 0.44 mm after a 1.70 mm pad and two 0.20 mm gaps.
    qwiic = [float(width) for x,y,u,z,width,face,n in segments
             if n == "3V3" and face == "F" and max(float(x),float(u)) <= 121.95
             and max(float(y),float(z)) <= 78.5]
    require(qwiic == [.44]*6, "Check uniform Qwiic supply width from J5 and R1 to the 3V3 via")
    require(all(w in ("1", "1.15") for *_, w, face, n in segments if n == "RF_VCC"),
            "Check RF_VCC widths")
    require(not any(n == "VBUS" for *_, n in segments), "VBUS must use just L3/L4 pours")
    require({(float(x),float(y),float(u),float(z),float(w)) for x,y,u,z,w,face,n in segments
             if n=="3V3" and face=="B"} == {(123.7,71.42,129.12,71.42,1.1),
                                             (129.12,71.42,130.32,72.62,1.1)},
            "Check JP2 feed from MCU 3V3")
    # Front-view coordinates in mm, measured from the USB end.
    def power_vias(name):
        return {(round(float(x)-102.7,4), round(float(y)-65,4)) for x,y,n in vias if n == name}

    def square(xs):
        return {(x, y) for x in xs for y in (1.35, 2.25)}

    require(power_vias("VBUS") == square((22.6, 23.5)), "Check four MCU vias at JP1")
    # Leave the central 0.60 mm path clear to the edge on both faces.
    for x, y, u, v, width, face, name in segments:
        a, b = sorted(round(float(i)-102.7, 6) for i in (x,u))
        top = round(min(float(y), float(v))-65, 6)
        r = float(width)/2
        if b+r <= 19.7 or a-r >= 20.3:
            continue
        require(top-r >= 4.0, f"{name} crosses the JP1 cut path on {face}")
    require(all(abs(float(x)-122.7) >= .625 or float(y) >= 69.325 for x,y,_ in vias),
            "Via in JP1 cut path")
    for i, y in enumerate((64.2856,60.4856,56.6856),1):
        require(pads[f"C{i}.1"] == ("RF_VCC",pads["J3.1"][1],y) and pads[f"C{i}.2"] == ("GND",3.08,y),
                "Check the 1210 row and returns")
    require(pads["C4.1"] == ("RF_VCC",8,58.5856) and pads["C4.2"] == ("GND",8,60.4856)
            and pads["J3.1"][1] == 6.03 and math.dist(pads["C4.1"][1:],pads["U2.1"][1:]) < 2.92,
            "Check C4 orientation, VCC distance and header offset")
    require({(3.08,29.96),(3.08,33.8),(3.08,26.16),(3.08,22.17),(9.80,28.014),
             (15.43,24),(12.85,32.414)} <= guards, "Check capacitor ground vias")
    bank = {(x,31.0144) for x in (7.1,8.0,8.9,9.8)}
    require(power_vias("RF_VCC") == bank | square((16.8, 17.7)),
            "Check four RF vias at JP1 and four at U2")
    for pad, xs in (("JP1.1", (22.6, 23.5)), ("JP1.2", (16.8, 17.7))):
        via_rows = [y for x, y in power_vias(pads[pad][0]) if x in xs]
        require(math.isclose(88.5 - pads[pad][2], sum(via_rows) / len(via_rows)),
                f"{pad} is off the via bank centreline")
    # L3 alone distributes 5 V between JP1, the external headers and U2.
    require(all(119.5 <= min(float(x),float(u)) and max(float(x),float(u)) <= 121.7
                and 66.35 <= min(float(y),float(z)) and max(float(y),float(z)) <= 71.42
                for x,y,u,z,_,face,n in segments if n == "RF_VCC" and face == "B"),
            "Keep rear RF_VCC tracks within the JP1 and JP2 fan-out")
    column = [(108.73,y) for y in (89.2144,93.0144,96.8144)]
    actual = [frozenset(((float(x),float(y)),(float(u),float(z)))) for x,y,u,z,_,face,n in segments
              if n == "RF_VCC" and face == "F"]
    require(Counter(actual) == Counter(map(frozenset, zip(column, column[1:]))),
            "Check the straight front feed through C1 to C3")
    edges = {}
    faces = {}
    def point(x, y):
        return round(float(x)-102.7, 6), round(153.5-float(y), 6)
    for x, y, u, v, width, face, name in segments:
        if name in ("IRQ", "MISO", "MOSI", "CE", "P2", "SCL", "SDA"):
            require(face == "F", f"{name} should stay on the front")
        if name != "SCK":
            continue
        a, b = point(x, y), point(u, v)
        edges.setdefault(a, []).append(b)
        edges.setdefault(b, []).append(a)
        faces[frozenset((a, b))] = face
    # The J4.7 barrel is the only layer change between U1 and the SMD land.
    order = ["U1.9", "J2.6", "J4.7", "U2.12"]
    pins = [pads[p][1:] for p in order]
    path = [pins[0]]
    while path[-1] != pins[-1]:
        options = [p for p in edges.get(path[-1], []) if p not in path]
        require(len(options) == 1, "Check SCK for a branch or missing track")
        path.append(options[0])
    require([p for p in path if p in pins] == pins and len(edges) == len(path)
            and sum(map(len, edges.values())) == 2*(len(path)-1), "Check SCK header order and stubs")
    turn = path.index(pins[2])
    runs = list(zip(path, path[1:]))
    require([faces[frozenset(pair)] for pair in runs] == ["B"]*turn + ["F"]*(len(runs)-turn),
            "SCK must run on L4 to J4.7 and then on L1 to U2.12")
    require(max(x for x, y in path[:turn]) > pins[2][0] + 1.2, "SCK should pass outside J4")
    back = sum(math.dist(*run) for run in runs[:turn])
    front = sum(math.dist(*run) for run in runs[turn:])
    # Shortest possible path with 45-degree bends, measured pad centre to pad centre.
    dx, dy = sorted(abs(a-b) for a, b in zip(pins[2], pins[3]))
    require(math.isclose(front, dy + dx*(math.sqrt(2)-1), abs_tol=.001),
            "Check direct diagonal link from J4.7 to U2.12")
    # The MCU socket and J4.6 connect the rear NSS route to the front links.
    nss = [(point(x,y), point(u,v)) for x,y,u,v,_,face,n in segments if n == "NSS" and face == "B"]
    ends = Counter(pt for run in nss for pt in run)
    require({pt for pt, degree in ends.items() if degree == 1} ==
            {pads["U1.2"][1:], pads["J4.6"][1:]} and max(ends.values()) == 2,
            "NSS must run from U1.2 to J4.6 without branching on L4")
    nss_length = sum(math.dist(a, b) for a, b in nss)
    total = sum(math.hypot(float(x)-float(u), float(y)-float(v)) for x, y, u, v, *_ in segments)
    return {"track_segments": len(segments), "track_length_mm": round(total, 3), "vias_by_net": dict(sorted(by_net.items())),
            "signal_vias": 2, "power_vias": 15, "Qwiic_3V3_width_mm": qwiic[0],
            "NSS": {"L4": ["U1.2", "J4.6"], "L4_mm": round(nss_length, 3)}, "SCK": {
                "path": order, "transition": "J4.7",
                "L4_mm": round(back, 3), "L1_mm": round(front, 3),
                "total_length_mm": round(back + front, 3)}}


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
    require(bounds == [(0, 40000000), (0, 88500000)], "Profile or plot origin changed")
    top = next(fab.glob("*.gtl"))
    pads = copper(top)
    back = copper(next(fab.glob("*.gbl")))
    require(not any(p.startswith(("JP1.","JP2.")) for p in pads), "JP1 should be on the rear")
    pads.update({p: row for p, row in back.items() if p.startswith(("JP1.","JP2."))})
    for layer in (pads, back):
        for p in list(layer):
            if p.startswith("MP"):
                require(layer.pop(p)[0] == "GND", "Check breakaway contact net")
    require({p: row[0] for p, row in pads.items()} == pins, "Gerber pin nets differ from schematic")
    # Check the actual L1 Gerber polygons as well as the board's saved fills.
    # The narrow strip beside NSS must reach the ground stitches above and below U2.13.
    ground = planes.unary_union([
        planes.Polygon([(int(x)/1e6, int(y)/1e6) for x,y in
                        re.findall(r"X(\d+)Y(\d+)D0[12]\*", region)]).buffer(0)
        for block in top.read_text().split("%TD*%") if "%TO.N,/GND*%" in block
        for region in re.findall(r"G36\*(.*?)G37\*", block, re.S)
    ])
    bridge = planes.box(32.22, 35.15, 32.43, 37.15)
    require(any(island.covers(bridge) and all(island.covers(planes.Point(28.9, y))
                for y in (34.47665, 38.40555)) for island in getattr(ground, "geoms", [ground])),
            "Missing ground strip beside U2.13 on the front plot")
    rear = next(fab.glob("*.gbl")).read_text()
    link = re.findall(r"%TO.C,JP1\*%\s+G36\*(.*?)G37\*", rear, re.S)
    require(len(link) == 1 and "%TO.C,JP1*%" not in top.read_text(), "JP1 bridge must be on B only")
    corners = {(int(x), int(y)) for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", link[0])}
    require(corners == {(x, y) for x in (19460000, 20540000) for y in (86150000, 87250000)},
            "Unexpected 1.10 mm rear bridge geometry")
    # Check all four copper plots at the centre of the JP1 cut.
    for copper_file in (top, next(fab.glob("*.g1")), next(fab.glob("*.g2")), next(fab.glob("*.gbl"))):
        limit = 84500000 if copper_file.suffix in (".g1", ".g2") else 83700000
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
                    if 85700000 < y_hit < 87700000:
                        hits.append(y_hit)
        return sorted(hits)
    require(window_edges("*.gbs") == [86050000, 87350000] and window_edges("*.gts") == [],
            "Check the rear mask opening at the JP1 bridge")
    # F.Mask exposes an exact square in the ground pour without adding a paste land.
    mask = next(fab.glob("*.gts")).read_text()
    regions = re.findall(r"G36\*(.*?)G37\*", mask, re.S)
    openings = [planes.Polygon([(int(x)/1e6, int(y)/1e6)
                  for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]\*", r)]) for r in regions]
    require(sum(p.equals(planes.box(12.35, 26.95, 27.35, 41.95)) for p in openings) == 1,
            "Expected the 15 mm U2 ground opening on F.Mask")
    # Each row has one continuous front opening. P2 and P3 stay separate.
    joined = set()
    for i in range(7):
        for pin, header in [(f"U1.{i+1}", f"J1.{i+1}"), (f"U1.{14-i}", f"J2.{i+1}")]:
            name, px, py = pads[pin]
            other, hx, hy = pads[header]
            require(name == other and py == hy, f"Check net and alignment at {pin} and {header}")
            span = planes.LineString([(px, py), (hx, hy)]).buffer(.70)
            hits = [j for j, opening in enumerate(openings) if opening.covers(span)]
            require(len(hits) == 1 and hits[0] not in joined, f"Check joined mask at {pin} and {header}")
            joined.add(hits[0])
    for header in ("J1.8", "J2.8"):
        point = planes.Point(*pads[header][1:])
        require(not any(openings[j].covers(point) for j in joined), f"Keep {header} separate")
    # Independent expectations in the view looking at the radio, USB uppermost.
    for i in range(7):
        y = round(85.96 - 2.54*i, 2)
        for pin, x in [(f"J1.{i+1}", 8.57), (f"J2.{i+1}", 31.43),
                       (f"U1.{i+1}", 12.38), (f"U1.{14-i}", 27.62)]:
            require(pads[pin][1:] == (x, y), f"Check USB orientation and spacing of {pin}")
    for i in range(1, 19):
        x, y = ((9.5, 5-i) if i <= 9 else (30.5, i-14))
        require(pads[f"U2.{i}"][1:] == (x, round(40.37 + 3.9289*y, 5)), f"Radio land {i} changed")
    # Model both banks on a standard A-E / F-J board. No two pins may
    # share a five-hole contact. Count the first occupied position as 1.
    contacts = set()
    for ref, col, start, count in [("J1","B",1,8), ("J2","I",1,8),
                                   ("J3","A",14,8), ("J4","J",14,8)]:
        index = "ABCDE..FGHIJ".index(col)
        for i in range(count):
            pin = f"{ref}.{i+1}"
            want = (round(6.03+2.54*index, 2), round(88.5-2.54*(start+i), 2))
            require(pads[pin][1:] == want, f"Check breadboard grid of {pin}")
            bank = (index > 4, start+i)
            require(bank not in contacts, f"Shared terminal strip at {pin}")
            contacts.add(bank)
    require(len(contacts) == 32, "Check breadboard pin count")
    for i in range(8):
        for ref, land in [("J3", i+1), ("J4", 18-i)]:
            require(pads[f"{ref}.{i+1}"][0] == pads[f"U2.{land}"][0], f"Check U2 land {land}")
    require(pads["JP1.1"] == ("VBUS", 21, 86.70) and pads["JP1.2"] == ("RF_VCC", 19, 86.70),
            "Check JP1 placement and direction")
    require(pads["JP2.1"] == ("3V3", 21, 82.08) and pads["JP2.2"] == ("RF_VCC", 19, 82.08), "Check JP2")
    for name, nodes in [("VBUS", {"U1.14", "J2.1", "JP1.1"}),
                        ("RF_VCC", {"JP2.2", "J3.1", "JP1.2", "U2.1", "C1.1", "C2.1", "C3.1", "C4.1"})]:
        require({p for p, row in pads.items() if row[0] == name} == nodes, "Check supply " + name)
    drilled = holes(fab / (NAME + "-PTH.drl"))
    nonplated = fab / (NAME + "-NPTH.drl")
    mounts = holes(nonplated)
    require("NonPlated" in nonplated.read_text() and len(mounts) == 13 and
            {hit for hit in mounts if hit[2] == 3.3} ==
            {(x, y, 3.3) for x in (3.5, 36.5) for y in (26.7, 85)} | {(20, 8.25, 3.3)} and
            sum(d == .55 for x, y, d in mounts) == 8,
            "Check the four M3 mounting holes and 33 x 58.3 mm pattern")
    for net, wanted in {
        "SDA": {"J5.3","J1.5","U1.5","R2.2","U3.9"},
        "SCL": {"J5.4","J1.6","U1.6","R3.2","U3.8"},
        "3V3": {"JP2.1","J5.2","J2.3","U1.12","R1.1","R2.1","R3.1","R4.1","R5.1","U3.10","C5.1"},
        "NSS": {"U1.2","R1.2","J4.6","J1.2","U2.13"},
        "CE": {"U3.1","J3.5","U2.5"}, "RESET": {"U3.2","R5.2","J4.2","U2.17"},
        "EXP_RST": {"U3.6","R4.2"}, "unconnected-(U3-~{INT}-Pad7)": {"U3.7"},
        "P2": {"J1.8","U3.3"}, "P3": {"J2.8","U3.4"}, "RX": {"J2.7","U1.8"},
        "TX": {"J1.7","U1.7"}, "D2": {"J1.3","U1.3"},
    }.items():
        require({p for p, row in pads.items() if row[0] == net} == wanted, "Check " + net)
    # Reject any front SMT land that intrudes into the host envelope.
    # USB at top. Use a 19.2 x 21 mm rectangle, wider than the socket body.
    half = {"J5":(.9,.6), "R1":(.475,.40), "R2":(.475,.40), "R3":(.475,.40),
            "C1":(.575,1.35), "C2":(.575,1.35), "C4":(.725,.50), "C3":(.575,1.35), "C5":(.725,.50), "U3":(.135,.725),
            "R4":(.475,.40), "R5":(.475,.40), "U2":(1.5,.8)}
    for pin, (_,x,y) in pads.items():
        part = pin.split(".")[0]
        if part in half:
            dx,dy = half[part]
            require(x+dx<=10.4 or x-dx>=29.6 or 88.5-y-dy>=21.0, "SMT land below MCU at "+pin)
            if part in ("C5","U3","R2","R3","R4","R5"):
                require(21.0 < 88.5-y-dy and 88.5-y+dy < 28.38, "Check inter-module spacing for "+pin)
    # DGS top view rotated counterclockwise. Pin 1 is at bottom left.
    for i, name in enumerate(["CE","RESET","P2","P3","GND","EXP_RST",
                              "unconnected-(U3-~{INT}-Pad7)","SCL","SDA","3V3"]):
        x = round(18.825 + .50*min(i,9-i), 3)
        require(pads[f"U3.{i+1}"] == (name,x,61.5 if i<5 else 65.9), "Check U3 pinout and pitch")
    require(pads["C5.2"][0]=="GND" and math.dist(pads["C5.1"][1:],pads["U3.10"][1:])<2.6,
            "Check expander bypass placement")
    for num, net in enumerate(("GND","3V3","SDA","SCL"),1):
        require(pads[f"J5.{num}"] == (net,5.2,77-num), "Check Qwiic order and orientation")
    require(pads["R1.1"]==("3V3",5.5,79.175) and pads["R1.2"]==("NSS",5.5,80.825),
            "Check rotated R1 pull-up")
    require(all(pads["J5.MP"+i][0] == "GND" for i in "12"), "Check J5 locking tabs")
    pth = {pin: val for pin, val in pads.items() if pin.startswith(("U1.","J1.","J2.","J3.","J4."))}
    require(back == {p: row for p, row in pads.items() if p in pth or p.startswith(("JP1.","JP2."))}, "Through pads differ across layers")
    hits = Counter((x, y, size) for x, y, size in drilled if size != .3)
    sizes = {"U1": 1.05, "J1": 1.05, "J2": 1.05, "J3": 1.05, "J4": 1.05}
    contacts = Counter((x, y, 1.05) for x in (2.22, 7.3, 32.7, 37.78) for y in (21.75, 13.96))
    require(hits == contacts + Counter((x, y, sizes[p.split(".")[0]]) for p, (_, x, y) in pth.items()),
            "Check plated drills against header and component lands")
    paste = next(fab.glob("*.gtp")).read_text()
    apertures = Counter((int(x)/1e6, int(y)/1e6) for x,y in re.findall(r"X(\d+)Y(\d+)D03\*",paste))
    require({(x,y) for x,y,*_ in radio_stencil(paste)} ==
            {pads[f"U2.{n}"][1:] for n in range(1,19)}, "Check radio paste positions")
    require("G36*" not in paste and "D01*" not in paste and paste.count("D03*") == 50
            and len(apertures) == 50 and apertures == Counter(
        row[1:] for p, row in pads.items() if p.startswith(("U2.", "J5.", "C4.", "C3.", "C5.", "R1.", "R2.", "R3.", "R4.", "R5.", "U3."))),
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
    spares = {"C1", "C2"}
    require(bom.keys() == spec.keys() and pos.keys() == spec.keys() - spares, "Assembly references differ")
    require({ref for ref,row in bom.items() if row["DNP"]} == spares, "Unexpected unpopulated part")
    require(all(pos[j]["Side"] == "bottom" for j in ("J1", "J2", "J3", "J4")),
            "Header mounting sides differ")
    for ref, row in spec.items():
        if ref in spares:
            require(row["Quantity"] == "0" and bom[ref]["Value"] == row["Value"] == "47 uF / 16 V" and
                    bom[ref]["Footprint"] == "Botaurus:" + row["Package"] == "Botaurus:C_1210_3225Metric_HandFit",
                    "Check optional 1210 position " + ref)
            continue
        require(row["Quantity"] == "1", "Check population of " + ref)
        require(bom[ref]["Value"] == pos[ref]["Val"] == row["Value"] and
                bom[ref]["Footprint"] == ("SMA:" if ref == "U2" else "Botaurus:") + row["Package"] and
                pos[ref]["Package"] == row["Package"] and pos[ref]["Side"] == row["Side"],
                "Check side, part or footprint of " + ref)
    require(all(pos[r]["Package"]=="Header_1x08" for r in ("J1","J2","J3","J4")), "Match outer strips")
    for ref, value in [("R1","100k"),("R2","4.7k"),("R3","4.7k"),("R4","4.7k"),("R5","100k"),("C5","100 nF"),("U3","TCA9537DGS")]:
        require(pos[ref]["Side"]=="top" and pos[ref]["Val"]==value, "Check SMT population of " + ref)
    require(pos["C4"]["Val"]==pos["C5"]["Val"] and pos["C4"]["Package"]==pos["C5"]["Package"],
            "Use the same bypass capacitor")
    for ref, expected in [("R1",(5.5,80,90)), ("J5",(3.2,74.5,-90)), ("U3",(19.825,63.7,90)), ("C4", (8.0,59.5356,90)), ("C3", (4.555,56.6856,180))]:
        require(tuple(float(pos[ref][k]) for k in ("PosX","PosY","Rot")) == expected,
                "Check placement for " + ref)
    require((float(pos["U2"]["PosX"]), float(pos["U2"]["PosY"]), float(pos["U2"]["Rot"])) ==
            (20, 40.37, 0), "Check module orientation and centroid")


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
    parser.add_argument("action", choices=["check"])
    parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp) / "design"
        shutil.copytree(ROOT / "design", work, ignore=shutil.ignore_patterns(".history", "*.kicad_prl", "*.lck", "*-backups"))
        checks, fab, assy = [Path(tmp)/s for s in ("verification", "manufacturing", "assembly")]
        for folder in (checks, fab, assy):
            folder.mkdir()
        pins = rules(work, checks)
        drilled, pads = plot(work, fab, pins)
        saved = planes.verify(ROOT / "design" / PCB, pads)
        refilled = planes.verify(work / PCB, pads)
        require(saved == refilled, "Saved copper does not match the refill checks")
        refilled.update(planes.stack_check(fab))
        parts(work, assy)
        summary = {"kicad": cli(work, "version"), "board_mm": [40, 88.5],
                   "four_layer_checks": refilled,
                   "routing": check_routing(work / PCB, pads, drilled),
                   "legend": check_legend(fab),
                   "rear_map": check_rear_map(work / PCB, pads),
                   "mounting": {"npth_mm": 3.3, "count": 4, "centres_mm": [33, 58.3]},
                    "xiao_rows_mm": 22.86, "radio_rows_mm": 27.94,
                   "inner_rows_mm": 15.24, "pitch_mm": 2.54,
                   "breadboard": {"J1": "B1-B8", "J2": "I1-I8", "J3": "A14-A21", "J4": "J14-J21",
                                  "distinct_terminal_strips": 32},
                   "drill_counts_mm": dict(sorted(Counter(h[2] for h in drilled).items())),
                   "JP1": {"default": "closed", "from_usb_edge_mm": 1.80, "vias_per_side": 4, "rear_bridge_mm": 1.10, "mask_window_mm": 1.30},
                   "JP2": {"default": "open", "from_usb_edge_mm": 6.42, "supply": "3V3"},
                   "mcu_smd_keep_clear_mm": {"width":19.2, "depth_from_usb_edge":21.0},
                   "radio_capacitor_shift_mm": 0.795, "vertical_legends": ["0.1uF","4K7","4K7","0.1uF","4K7","100K"],
                   "verified_copper_pads": len(pads), "paste_lands": 50,
                   "U2": {"edge_paste_lands": 18, "ground_paste": False, "factory_placement": False},
                   "qwiic": {"J5": ["GND","3V3","SDA","SCL"], "pullups_ohms": 4700},
                   "U3": {"part":"TCA9537DGS", "address":"0x49", "P0":"CE", "P1":"RESET", "P2":"J1.8", "P3":"J2.8",
                          "expander_reset":"R4 4.7k to 3V3", "radio_reset":"R5 100k to 3V3", "INT":"NC"},
                   "NSS": {"XIAO_ESP32S3": 2, "QT_Py_ESP32_S3": 17, "pullup_ohms":100000},
                   "pcb_sha256": hashlib.sha256((ROOT / "design" / PCB).read_bytes()).hexdigest()}
        (checks / "checks.json").write_text(json.dumps(summary, indent=2) + "\n")
        # Destructive only inside TemporaryDirectory, after all production plots.
        check_open_link(work, checks)
        shutil.copytree(checks, BUILD / "verification", dirs_exist_ok=True)
        print("Passed ERC, DRC, parity, L2 / L3 reference coverage, four copper X2 layers, copper net and footprint checks, header fit, plated drills, M3 mounting holes, Qwiic, U3 pinout and SMD pull-ups, legend spacing, rear pin map, routing and via counts, DNP, paste, BOM, rear link and cut simulation.")


if __name__ == "__main__":
    main()
