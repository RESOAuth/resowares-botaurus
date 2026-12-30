"""Check Botaurus-XQ's stack, inner copper and signal references in KiCad 10."""

import json
import re
from pathlib import Path

import sexpdata
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union


def children(obj, key):
    return [row for row in obj if isinstance(row, list) and row and str(row[0]) == key]


def node(obj, key):
    return next(iter(children(obj, key)), [None, None])


def value(obj, key):
    return node(obj, key)[1]


def net(obj):
    return (value(obj, "net") or "").lstrip("/")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fills(board):
    # KiCad closes holes in zone outlines with coincident out-and-back edges.
    regions = {}
    for z in children(board, "zone"):
        if children(z, "keepout"):
            continue
        layer = value(z, "layer")
        pieces = [
            Polygon([p[1:] for p in children(node(poly, "pts"), "xy")]).buffer(0)
            for poly in children(z, "filled_polygon")
        ]
        key = layer, net(z)
        check(pieces, f"Check saved zone {key}")
        if key in regions:
            check(key[1] == "GND", f"Duplicate power region {key}")
            pieces.append(regions[key])
        regions[key] = unary_union(pieces)
    return regions


def carrier_ground(zones):
    # Only the two sacrificial L4 traces join the two separate ground pours.
    parts = zones["In1.Cu", "GND"]
    check(parts.geom_type == "MultiPolygon" and len(parts.geoms) == 2, "Expected carrier and strip ground")
    strip, main = sorted(parts.geoms, key=lambda shape: shape.area)
    check(strip.symmetric_difference(zones["In2.Cu", "GND"]).area < .00001,
          "Breakaway ground differs on the inner layers")
    return main


def stack_check(fab):
    job = json.loads(next(fab.glob("*.gbrjob")).read_text())
    specs = job["GeneralSpecs"]
    check(
        (specs["LayerNumber"], specs["BoardThickness"], specs["Finish"])
        == (4, 1.6, "ENIG"),
        "Expected a four-layer 1.6 mm ENIG board",
    )
    stack = job["MaterialStackup"]
    copper = [(p["Name"], p["Thickness"]) for p in stack if p["Type"] == "Copper"]
    insulation = [p["Thickness"] for p in stack if p["Type"] == "Dielectric"]
    check(
        copper
        == [("F.Cu", 0.035), ("In1.Cu", 0.018), ("In2.Cu", 0.018), ("B.Cu", 0.035)]
        and insulation == [0.18, 1.114, 0.18],
        "Unexpected four-layer stack",
    )
    for ext, role in [
        ("gtl", "L1,Top"),
        ("g1", "L2,Inr"),
        ("g2", "L3,Inr"),
        ("gbl", "L4,Bot"),
    ]:
        data = next(fab.glob("*." + ext)).read_text()
        check(f"%TF.FileFunction,Copper,{role}*%" in data, f"Incorrect X2 layer {role}")
        if ext in ("g1", "g2"):
            regions = re.findall(r"%TO.N,/([^*]+)\*%\s+G36\*", data)
            expected = ["GND"] if ext == "g1" else ["3V3", "GND", "RF_5V"]
            check(
                sorted(set(regions)) == expected and len(regions) == data.count("G36*"),
                f"Unexpected net in {role} pours",
            )
    return {"copper_mm": dict(copper), "dielectric_mm": insulation}


def verify(board_path, pads, fab=None):
    board = sexpdata.loads(Path(board_path).read_text())
    zones = fills(board)
    check(
        set(zones)
        == {
            ("F.Cu", "GND"),
            ("In1.Cu", "GND"),
            ("In2.Cu", "GND"),
            ("In2.Cu", "RF_5V"),
            ("In2.Cu", "3V3"),
            ("B.Cu", "GND"),
        },
        "Check ground and power pours",
    )
    ground, logic, radio = (
        zones[key]
        for key in [("In1.Cu", "GND"), ("In2.Cu", "3V3"), ("In2.Cu", "RF_5V")]
    )
    ground = carrier_ground(zones)
    check(
        all(p.geom_type == "Polygon" and p.is_valid for p in (ground, logic, radio)),
        "A reference or power pour is split into islands",
    )
    check(logic.distance(radio) >= 0.19999, "Inner power regions too close")
    # x = 20 mm below the USB edge, with clearance past the end of the exposed neck.
    blade = box(122.4, 65, 123, 68.999)
    check(
        all(not blade.intersects(p) for p in zones.values()), "Pour in JP1 cut corridor"
    )
    for t in children(board, "via"):
        n, pt = net(t), Point(node(t, "at")[1:])
        for key, plane in [("GND", ground), ("RF_5V", radio), ("3V3", logic)]:
            check(
                plane.covers(pt) == (key == n), f"Unexpected {key} via contact at {pt}"
            )
    # Check a continuous path at least 1 mm wide through L3 from JP1 to C1.
    trunk = radio.buffer(-0.5)
    feeds = [(16.80, 1.35), (17.70, 1.35), (6.75, 31.08), (6.75, 33.70)]
    check(
        any(
            all(piece.covers(Point(x + 102.7, y + 65)) for x, y in feeds)
            for piece in getattr(trunk, "geoms", [trunk])
        ),
        "Check inner 5 V trunk width",
    )
    # Compare the full trace widths against their adjacent reference, excluding only
    # same-net drilled pad/via clearances. Plotted pad Y increases from the bottom.
    refs = {}
    tracks = children(board, "segment")
    for side, plane, nets in [
        ("F.Cu", ground, ["SCK", "MISO", "MOSI"]),
        ("B.Cu", logic, ["NSS", "IRQ", "BUSY", "RESET", "P3"]),
    ]:
        for n in nets:
            masks = []
            for ref, (name, x, y) in pads.items():
                if name != n or ref.split(".")[0] not in ("U1", "J1", "J2", "J3", "J4"):
                    continue
                x, y = 102.7 + x, 153.5 - y
                masks.append(
                    box(x - 1.12, y - 1.12, x + 1.12, y + 1.12)
                    if ref.endswith(".1")
                    else Point(x, y).buffer(1.12)
                )
            masks.extend(
                Point(node(t, "at")[1:]).buffer(0.60)
                for t in children(board, "via")
                if net(t) == n
            )
            paths = [
                LineString([node(t, k)[1:] for k in ("start", "end")]).buffer(
                    value(t, "width") / 2
                )
                for t in tracks
                if net(t) == n and value(t, "layer") == side
            ]
            check(bool(paths), f"Missing {side} {n}")
            gap = unary_union(paths).difference(unary_union(masks)).difference(plane)
            check(
                gap.area < 0.00001,
                f"{n} over reference gap at {gap.bounds} ({gap.area} mm²)",
            )
            refs[n] = "L2 GND" if side == "F.Cu" else "L3 3V3"
    window = box(116.2, 111.5, 129.2, 124.5)
    check(zones["F.Cu", "GND"].covers(window), "U2 opening must only expose GND")
    check(all(Point(node(v, "at")[1:3]).distance(window) > value(v, "size")/2 + 0.2
              for v in children(board, "via")), "Keep vias outside U2 opening")
    result = {
        "U2_ground_window_mm": [13, 13],
        "adjacent_copper_outside_pad_and_via_clearances": refs,
        "inner_pour_mm2": {
            n: round(shape.area, 2)
            for (layer, n), shape in zones.items()
            if layer.startswith("In")
        },
        "minimum_checked_RF_5V_trunk_mm": 1.0,
        "JP1_inner_clear_depth_mm": 4.0,
    }
    if fab is not None:
        result.update(stack_check(fab))
    return result
