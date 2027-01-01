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
    # Both inner layers carry ground through the two tab necks.
    main = zones["In1.Cu", "GND"]
    check(main.geom_type == "Polygon" and main.is_valid, "Check continuous L2 ground")
    check(zones["In2.Cu", "GND"].difference(main).area < .00001,
          "L2 must cover the L3 ground copper")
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
        == [("F.Cu", 0.035), ("In1.Cu", 0.035), ("In2.Cu", 0.035), ("B.Cu", 0.035)]
        and insulation == [0.18, 1.08, 0.18],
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
            expected = ["GND"] if ext == "g1" else ["3V3", "GND", "RF_VCC", "VBUS"]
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
            ("F.Cu", "RF_VCC"),
            ("In1.Cu", "GND"),
            ("In2.Cu", "GND"),
            ("In2.Cu", "RF_VCC"),
            ("In2.Cu", "VBUS"),
            ("B.Cu", "RF_VCC"),
            ("B.Cu", "VBUS"),
            ("In2.Cu", "3V3"),
            ("B.Cu", "GND"),
        },
        "Check ground and power pours",
    )
    logic, radio = zones["In2.Cu", "3V3"], zones["In2.Cu", "RF_VCC"]
    bus3, rear_bus = zones["In2.Cu", "VBUS"], zones["B.Cu", "VBUS"]
    ground = carrier_ground(zones)
    check(
        all(p.geom_type == "Polygon" and p.is_valid for p in (ground, logic, radio, bus3, rear_bus)),
        "A reference or power pour is split into islands",
    )
    # The L3 split follows the radio on a diagonal and steps past SCK at J4.
    gnd3 = zones["In2.Cu", "GND"]
    check(gnd3.geom_type == "Polygon" and gnd3.is_valid
          and gnd3.covers(box(108.73, 118.34, 136.67, 119.1))
          and all(gnd3.covers(box(x - .11, 133.8, x + .11, 138.2)) for x in (109.45, 135.95))
          and logic.distance(gnd3) >= .25999,
          "Check continuous L3 ground from the antenna end through both tabs")
    check(logic.distance(radio) >= 0.19999, "Inner power regions too close")
    # JP1 pin 1 and both MCU-side 5 V contacts share matched inner and rear pours.
    check(bus3.equals(rear_bus) and bus3.covers(box(125.0, 66.9, 134.13, 68.15)),
          "Check L3 and L4 VBUS through U1.14 and J2.1")
    check(radio.covers(box(113.5, 67.3, 113.95, 70.8)) and
          radio.covers(box(113.45, 85, 116.65, 93.75)), "Check L3 radio trunk")
    check(logic.covers(box(124.0, 71.2, 128.0, 71.5)), "Check logic plane over JP2 feed")
    # The outer corner is chamfered to leave a ground path beside NSS.
    link = Polygon([(119.30, 66.00), (121.60, 66.00), (121.60, 71.90),
                    (121.10, 71.90), (119.30, 70.10)])
    check(zones["B.Cu", "RF_VCC"].covers(link),
          "Keep the full rear connection between the two radio pads")
    check(logic.covers(Point(121.95, 76.43).buffer(.325)),
          "Check Qwiic 3.3 V via below the BUSY row")
    # x = 20 mm below the USB edge, with clearance past the end of the exposed neck.
    blade = box(121.705, 65, 123.695, 70.32)
    check(
        all(not blade.intersects(p) for p in zones.values()), "Pour in JP1 cut corridor"
    )
    inner_cut = box(121.705, 65, 123.695, 72.82)
    check(all(inner_cut.disjoint(p) for (l, _), p in zones.items() if l.startswith("In")),
          "Inner plane in cutter clearance")
    for t in children(board, "via"):
        n, pt = net(t), Point(node(t, "at")[1:])
        if n == "VBUS":
            check(all(bus.covers(pt.buffer(0.325)) for bus in (bus3, rear_bus))
                  and min(pt.distance(plane) for plane in (radio, logic, ground)) >= .52499,
                  f"Check outer connections and inner clearance at {pt}")
        for key, plane in [("GND", ground), ("RF_VCC", radio), ("3V3", logic)]:
            check(
                plane.covers(pt) == (key == n), f"Unexpected {key} via contact at {pt}"
            )
    # The 1.15 mm feed through C1, C2 and C3 is centred on J3.1.
    front = zones["F.Cu", "RF_VCC"]
    check(front.covers(box(108.156, 88.1, 109.30, 100.3)), "Check straight 5 V feed to J3")
    check(front.covers(Point(113.3, 96.5)) and not front.covers(Point(113.3, 96.1)),
          "Check chamfer above the radio VCC pad")
    # Direct front copper from C4 to U2.1. The C4 return via is to the right of its pad.
    check(front.covers(box(110.04, 94.51, 111.36, 97.25)), "Check bypass to VCC")
    check(zones["F.Cu", "GND"].covers(box(110.7, 92.8144, 112.5, 93.2144)),
          "Check C4 to local ground via")
    # Check a continuous path at least 1 mm wide through L3 from JP1 to the radio feed.
    trunk = radio.buffer(-0.5)
    feeds = [(x, y) for x in (16.8, 17.7) for y in (1.35, 2.25)]
    feeds.extend((x, 31.0144) for x in (7.1, 8.0, 8.9, 9.8))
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
    crossings = {}
    # Maximum extent of each L4 launch over RF_VCC and its single reference gap.
    launches = {
        "NSS": (box(115.7, 70.7, 117.9, 72.9), box(117.4, 72.4, 117.9, 72.9), .30),
        "BUSY": (box(115.7, 75.8, 117.1, 77.3), box(116.6, 76.55, 117.1, 77.25), .40),
    }
    tracks = children(board, "segment")
    for side, plane, nets in [
        ("F.Cu", ground, ["SCK", "MISO", "MOSI", "NSS", "IRQ"]),
        ("B.Cu", logic, ["SCK", "NSS", "BUSY", "RESET", "P3"]),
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
            copper = unary_union(paths).difference(unary_union(masks))
            gap = copper.difference(plane)
            if side == "B.Cu" and n in launches:
                launch, seam, limit = launches[n]
                split = gap.difference(radio)
                check(gap.within(launch) and split.within(seam) and
                      split.geom_type == "Polygon" and 0 < split.area < .25 * limit,
                      f"Unexpected L3 split below {n}")
                path = unary_union([LineString([node(t, k)[1:] for k in ("start", "end")])
                                    for t in tracks if net(t) == n and value(t, "layer") == side])
                crossing = path.difference(unary_union(masks + [radio, logic]))
                check(crossing.geom_type == "LineString" and 0 < crossing.length < limit
                      and crossing.within(seam), f"Check {n} crossing near U1")
                crossings[n] = round(crossing.length, 4)
                refs[n + " B.Cu"] = "L3 RF_VCC to 3V3"
                continue
            check(
                gap.area < 0.00001,
                f"{n} over reference gap at {gap.bounds} ({gap.area} mm²)",
            )
            refs[n + (" " + side if n in ("SCK", "NSS") else "")] = "L2 GND" if side == "F.Cu" else "L3 3V3"
    # The straight L4 clock run has uninterrupted L1 ground opposite it.
    clock = max((LineString([node(t, k)[1:] for k in ("start", "end")])
                 for t in tracks if net(t) == "SCK" and value(t, "layer") == "B.Cu"),
                key=lambda seg: seg.length)
    check(clock.length >= 29.4 and clock.bounds[0] == clock.bounds[2] == 139.5
          and zones["F.Cu", "GND"].covers(clock.buffer(.125, cap_style=2)),
          "Check L1 ground opposite the long L4 SCK track")
    # The L1 strip must run past U2.13 and join the ground pours at both ends.
    front_gnd = zones["F.Cu", "GND"]
    strip = box(134.92, 116.35, 135.13, 118.35)
    neighbours = [Point(131.6, y) for y in (115.09445, 119.02335)]
    check(any(part.covers(strip) and all(part.covers(p) for p in neighbours)
              for part in getattr(front_gnd, "geoms", [front_gnd])),
          "Check L1 ground continuity between SCK and U2.13 (NSS)")
    front_width = front_gnd.intersection(LineString([(134.7, 117.0589), (135.48, 117.0589)])).length
    # Measure across the filled L4 ground between the RESET barrel and NSS.
    from shapely.ops import nearest_points
    reset, = [Point(node(t, "at")[1:]) for t in children(board, "via") if net(t) == "RESET"]
    nss = unary_union([LineString([node(t, k)[1:] for k in ("start", "end")])
                       for t in tracks if net(t) == "NSS" and value(t, "layer") == "B.Cu"])
    section = LineString(nearest_points(reset, nss))
    rear = zones["B.Cu", "GND"]
    # The ground strip beside J4.5 must connect to the stitch inside the clock run.
    stitch = Point(138.4, 108.95)
    guard = next(poly for poly in getattr(rear, "geoms", [rear]) if poly.covers(stitch))
    check(guard.covers(box(138.32, 110.15, 139.10, 112.01)), "Check L4 ground between SCK and NSS")
    width = guard.intersection(LineString([(137.92, 111), (139.5, 111)])).length
    local = next(poly for poly in getattr(rear, "geoms", [rear]) if poly.covers(Point(123.525, 93.35)))
    bridge = local.intersection(section)
    check(bridge.geom_type == "LineString" and bridge.length >= 1.2,
          "Check L4 ground between RESET via and NSS")
    window = box(115.05, 111.55, 130.05, 126.55)
    check(zones["F.Cu", "GND"].covers(window), "U2 opening must only expose GND")
    check(gnd3.covers(window), "L3 ground must cover the full U2 thermal square")
    check(all(Point(node(v, "at")[1:3]).distance(window) > value(v, "size")/2 + 0.2
              for v in children(board, "via")), "Keep vias outside U2 opening")
    result = {
        "U2_ground_window_mm": [15, 15],
        "adjacent_copper_outside_pad_and_via_clearances": refs,
        "NSS_L3_split_crossing_mm": crossings["NSS"],
        "BUSY_L3_split_crossing_mm": crossings["BUSY"],
        "SCK_to_NSS_L1_ground_mm": round(front_width, 3),
        "SCK_to_NSS_L4_ground_mm": round(width, 3),
        "RESET_to_NSS_L4_ground_mm": round(bridge.length, 3),
        "SCK_straight_run_opposite_L1_GND_mm": round(clock.length, 3),
        "inner_pour_mm2": {
            n: round(shape.area, 2)
            for (layer, n), shape in zones.items()
            if layer.startswith("In")
        },
        "minimum_checked_RF_VCC_trunk_mm": 1.0,
        "VBUS_pours": ["In2.Cu", "B.Cu"],
        "JP1_inner_clear_depth_mm": 7.83,
    }
    if fab is not None:
        result.update(stack_check(fab))
    return result
