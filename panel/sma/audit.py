"""Check the closed panel, released outlines and retained features after KiCad saves it."""

import csv
import math
import sys
from collections import Counter
from pathlib import Path

import sexpdata as sx
from shapely import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

from build import (
    EDGE_WAIST,
    dimensions,
    row_count,
    SIZE,
    SOURCES,
    digest,
    g,
    isedge,
    ks,
    num,
    place,
    plan,
    point,
    read_sources,
    ref,
    v,
)


def geometry(el):
    a = point(el, "start")
    b = point(el, "end")
    if str(el[0]) == "gr_line":
        return LineString([a, b])
    assert str(el[0]) == "gr_arc"
    m = point(el, "mid")
    p, q, r = map(lambda xy: complex(*xy), (a, m, b))
    t = (r - p) / (q - p)
    centre = p + (q - p) * complex(0.5, (abs(t) ** 2 - t.real) / (2 * t.imag))
    arg = lambda z: math.atan2((z - centre).imag, (z - centre).real)
    start = arg(p)
    delta = (arg(r) - start) % math.tau
    if (arg(q) - start) % math.tau > delta:
        delta -= math.tau
    rad = abs(centre - p)
    steps = max(12, round(abs(delta) * 30))

    def at(i):
        angle = start + delta * i / steps
        return centre.real + rad * math.cos(angle), centre.imag + rad * math.sin(angle)

    return LineString([a] + [at(i) for i in range(1, steps)] + [b])


def solid(objs, inside):
    lines = [geometry(el) for el in objs if isinstance(el, list) and isedge(el)]
    assert all(
        i == 2
        for i in Counter(tuple(p) for line in lines for p in (line.coords[0], line.coords[-1])).values()
    )
    (face,) = [p for p in polygonize(lines) if p.contains(Point(*inside))]
    assert face.is_valid
    return face


def at(t):
    return (g(t, "at")[1:] + [0])[:3]


def pads(board):
    for p in ks(board, "footprint"):
        x, y, r = at(p)
        c = math.cos(math.radians(r))
        s = math.sin(math.radians(r))
        for pad in ks(p, "pad"):
            u, z, a = at(pad)
            xx, yy = num(x + u * c + z * s), num(y - u * s + z * c)
            w, h = g(pad, "size")[1:]
            if a % 180:
                w, h = h, w
            assert a % 90 == 0
            yield p, pad, xx, yy, box(xx - w / 2, yy - h / 2, xx + w / 2, yy + h / 2)


def audit(path, sources):
    n = int(path.stem.split("-")[1][0])
    edge_rows = path.stem.endswith("-EdgeSnap")
    perforated = edge_rows or "-Snap" in path.stem
    half = EDGE_WAIST / 2 + 1 if edge_rows else 3.25 if perforated else 2.50
    panel = sx.loads(path.read_text())
    assert g(g(panel, "setup"), "stackup") == g(g(sources["PI"], "setup"), "stackup")
    positions, pockets = plan(n, edge_rows)
    width, height = dimensions(n, edge_rows)
    compact = n == 6 and edge_rows and not pockets
    report = []
    results = lambda s: report.append(s)
    results(f"{path.stem}  |  {width} x {height} mm  |  v0.1 review")
    results("Four layers with 1 oz copper throughout, nominal 1.60 mm board.")
    for rpt in ("DRC.rpt", "Saved-DRC.rpt"):
        raw = (path.parent / rpt).read_text()
        assert "0 DRC violations" in raw and "0 unconnected pads" in raw and "0 Footprint errors" in raw
    results("KiCad refill and saved-file DRC both clean. Panel is PCB-only.")
    records = list(csv.reader((path.parent / "Separation.csv").open()))[1:]
    factory = [(float(row[2]), float(row[3])) for row in records if row[0].startswith("FACTORY")]
    retain = [(row[1], float(row[2]), float(row[3])) for row in records if row[0].startswith("CUSTOMER")]
    removal = unary_union([box(x - half, y - 1, x + half, y + 1) for x, y in factory])
    blank = solid(panel, (1, 1))
    assert blank.area > 0 and blank.bounds == (0, 0, width, height)
    released = blank.difference(removal)
    assert len(released.geoms) == n + 1, [(p.area, p.bounds) for p in released.geoms]
    (frame,) = [p for p in released.geoms if p.contains(Point(1, 1))]
    results(
        f"{len(factory)} factory tabs removed flush. Exactly {n} connected units and a single waste frame."
    )
    results(
        f"{len(retain)} customer tabs retained, {4 * len(retain)} customer drills and {4 * len(retain)} GND connections checked on all four layers."
    )
    apertures = list(pads(panel))
    for x, y in factory:
        assert blank.contains(Point(x, y))
    drillcentres = {
        (xx, yy)
        for fp, p, xx, yy, b in apertures
        if str(p[2]) == "np_thru_hole" and v(p, "drill") == 0.55
    }
    expected = {(x, num(y + dy)) for key, x, y in retain for dy in [-1.6, -0.7, 0.7, 1.6]}
    if edge_rows:
        # Recover the required rows from every carrier boundary independently.
        rows = []
        for idx, (u, z) in enumerate(factory, 1):
            ends = [(idx, name, u, edge) for name, x, y in positions
                    if x < u < x + SIZE[name[:2]][0]
                    for edge in (y, y + SIZE[name[:2]][1]) if abs(edge - z) == 1]
            assert 1 <= len(ends) <= 2 and int(records[idx - 1][5]) == 5 * len(ends)
            rows.extend(ends)
        assert Counter(name for idx, name, u, z in rows) == {
            k: row_count(k, compact) for k, x, y in positions}
        csvrows = list(csv.reader((path.parent / "Factory-rows.csv").open()))[1:]
        assert Counter((int(i), k, float(x), float(y)) for i, k, x, y, *_ in csvrows) == Counter(rows)
        holes = {(num(u + dx), z) for i, k, u, z in rows for dx in (-1.8, -0.9, 0, 0.9, 1.8)}
        assert len(holes) == 5 * len(rows)
        expected.update(holes)
        shared = len(rows) - len(factory)
        if n == 3:
            assert (len(factory), shared, len(holes), len(retain)) == (14, 0, 70, 6)
        if compact:
            assert (len(factory), shared, len(holes), len(retain)) == (20, 12, 160, 12)
        if n == 7:
            assert (len(factory), shared, len(holes)) == (27, 5, 160)
        gap = min(blank.boundary.distance(Point(*h)) - 0.275 for h in holes)
        assert gap >= 0.35, gap
        results(f"{len(factory) - shared} single and {shared} double-row tabs, {len(holes)} factory NPTHs.")
        results(f"Minimum hole-to-slot web {gap:.3f} mm. Hole-to-hole web 0.350 mm.")
        # Model the drilled panel, then separate at each row. A very thin
        # slit stands for the fracture. Do not assume completely smooth edges.
        drills = unary_union([Point(*h).buffer(0.275) for h in holes])
        drilled = blank.difference(drills)
        assert drilled.geom_type == "Polygon"
        cuts = unary_union([box(u - half, z - 0.000001, u + half, z + 0.000001)
                            for _, _, u, z in rows])
        snapped = drilled.difference(cuts)
        assert len(snapped.geoms) == n + 1 + shared
        results(f"Row separation yields {n} carriers, 1 frame and {shared} bridge offcuts.")
        results("Each edge row leaves five nominal 0.275 mm deep scallops. Finish residual fibres.")
    elif perforated:
        expected.update({(num(x + dx), y) for x, y in factory for dx in [-1.8, -0.9, 0, 0.9, 1.8]})
    assert drillcentres == expected, (drillcentres - expected, expected - drillcentres)
    assert (
        len(
            [
                p
                for fp, p, x, y, b in apertures
                if ref(fp).startswith("TOOL") and v(p, "drill") == 2 and str(p[2]) == "np_thru_hole"
            ]
        )
        == 4
    )
    fids = [
        (x, y)
        for fp, p, x, y, b in apertures
        if ref(fp).startswith("FID")
        and point(p, "size") == (1, 1)
        and v(p, "solder_mask_margin") == 0.35
    ]
    assert len(fids) == 3 and min(min(x, width - x, y, height - y) for x, y in fids) >= 5.5
    if n == 3 or compact:
        # Check the actual routed pocket, including the stepped return below XQ.
        assert all(frame.contains(Point(x, y).buffer(1.5)) for x, y in fids)
        assert all(frame.contains(Point(x, y).buffer(1.5)) for fp, pad, x, y, _ in apertures
                   if ref(fp).startswith("TOOL"))
        pieces = list(released.geoms)
        gap = min(a.distance(b) for i, a in enumerate(pieces) for b in pieces[i+1:])
        assert gap >= 1.99999, gap
        results(f"{n}-up pocket check, {gap:.3f} mm minimum released gap. All tooling on waste.")
    tracks = [(s, LineString([point(s, "start"), point(s, "end")])) for s in ks(panel, "segment")]
    tab_fills = [
        (v(z, "net"), v(poly, "layer"), Polygon([q[1:3] for q in ks(g(poly, "pts"), "xy")]).buffer(0))
        for z in ks(panel, "zone") for poly in ks(z, "filled_polygon")
    ]
    for key, x, y in retain:
        section = LineString([(x, y - 2.25), (x, y + 2.25)])
        assert removal.disjoint(section)
        assert not any(ln.intersects(section) for _, ln in tracks)
        hits = [(net, layer, shape) for net, layer, shape in tab_fills if shape.intersects(section)]
        assert {net for net, _, _ in hits} == {"/" + key + "/GND"}
        assert {layer for _, layer, _ in hits} == {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"}
        for layer in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
            fill = unary_union([shape for _, side, shape in hits if side == layer])
            assert abs(fill.intersection(section).length - .23) < 1e-5
            assert fill.covers(box(x - .5, y - .11, x + .5, y + .11))
    results("4 tooling holes and 3 asymmetrical top fiducials confirmed.")

    def cmp(t):
        kind = str(t[0])
        if kind == "segment":
            return (kind, v(t, "layer"), point(t, "start"), point(t, "end"), v(t, "width"), v(t, "net"))
        if kind == "via":
            return (kind, point(t, "at"), v(t, "size"), v(t, "drill"), v(t, "net"))

    def sig(p):
        return (
            ref(p),
            p[1],
            tuple(at(p)),
            tuple(
                sorted(
                    (
                        pad[1],
                        str(pad[2]),
                        tuple(at(pad)[:2] + [at(pad)[2] % 360]),
                        point(pad, "size"),
                        v(pad, "net") or "",
                        str(v(pad, "drill")),
                    )
                    for pad in ks(p, "pad")
                )
            ),
        )

    original = []
    for key, x, y in positions:
        objs = list(place(sources[key[:2]], key, x, y))
        original.extend(objs)
        inside = (x + 32, y + 5)
        src = solid(objs, inside)
        (part,) = [p for p in released.geoms if p.contains(Point(*inside))]
        diff = src.symmetric_difference(part).area
        assert diff < 0.0001, (key, diff)
        if edge_rows:
            (unit,) = [p for p in snapped.geoms if p.contains(Point(*inside))]
            assert src.difference(drills).symmetric_difference(unit).area < 0.0001
            assert sum(unit.contains(Point(u, z)) for _, u, z in retain) == 2
        assert sum(part.contains(Point(u, z)) for _, u, z in retain) == 2
        assert (
            len(
                [
                    1
                    for f, p, u, z, b in apertures
                    if ref(f).startswith(key + "_")
                    and part.contains(Point(u, z))
                    and v(p, "drill") == 0.55
                ]
            )
            == 8
        )
        results(f"{key}  nominal outline matches original, both SMA webs intact.")
    kinds = ("segment", "via")
    assert Counter(cmp(x) for x in original if str(x[0]) in kinds) == Counter(
        cmp(x) for x in panel[1:] if str(x[0]) in kinds
    )
    orig = {ref(x): sig(x) for x in ks(original, "footprint")}
    saved = {ref(x): sig(x) for x in ks(panel, "footprint") if not x[1].startswith("Panel:")}
    for k, it in orig.items():
        if saved[k] != it:
            print(
                k,
                it[:3],
                saved[k][:3],
                list(set(it[-1]) - set(saved[k][-1]))[:2],
                list(set(saved[k][-1]) - set(it[-1]))[:2],
            )
            break
    assert orig == saved
    results(
        f"{len(tracks)} tracks, {len(ks(panel, 'via'))} vias and {len(ks(original, 'footprint'))} footprints match the transformed sources."
    )
    # Bound every copper feature near the routed area conservatively.
    candidates = [(removal.distance(line) - v(t, "width") / 2, "track") for t, line in tracks]
    candidates.extend(
        (removal.distance(Point(*point(t, "at"))) - v(t, "size") / 2, "via") for t in ks(panel, "via")
    )
    smt, hand_fit = [], []
    for fp, p, x, y, b in apertures:
        if fp[1].startswith("Panel:"):
            continue
        distance = removal.distance(b)
        candidates.append((distance, ref(fp)))
        if str(p[2]) == "smd":
            # Empty hand-fit lands have no component to strain at separation.
            # Check them separately, keeping the original fitted-part limits.
            if sx.Symbol("dnp") in g(fp, "attr") and "F.Paste" not in g(p, "layers"):
                hand_fit.append((distance, ref(fp)))
            else:
                smt.append((distance, ref(fp)))
    for zone in ks(panel, "zone"):
        for poly in ks(zone, "filled_polygon"):
            fill = Polygon([pt[1:3] for pt in ks(g(poly, "pts"), "xy")])
            if not fill.is_valid:
                fill = fill.buffer(0)
            candidates.append((removal.distance(fill), v(poly, "layer")))
    assert min(candidates)[0] >= 0.34999, min(candidates)
    results("Factory removal to copper, %.3f mm minimum (%s)." % min(candidates))
    if edge_rows:
        margin = min(candidates)[0] - 0.275
        assert margin >= 0.35, margin
        results(f"Conservative copper clearance after allowing for scallops, {margin:.3f} mm.")
    # XQ C1/C2 are bare, paste-free copper during factory separation.
    # They sit on the J3 centreline. Allow 2.50 mm to the removal area for
    # these lands alone, including at least 2.225 mm beyond edge scallops.
    xq_spares = [(gap, name) for gap, name in hand_fit
                 if name.startswith("XQ") and name.endswith(("_C1", "_C2"))]
    assert len(hand_fit) == 4 * n
    assert len(xq_spares) == 4 * sum(k.startswith("XQ") for k, _, _ in positions)
    for gap, name in hand_fit:
        if (gap, name) in xq_spares:
            assert gap >= 2.50 and gap - (0.275 if edge_rows else 0) >= 2.225, (gap, name)
        else:
            assert gap >= 3.25, (gap, name)
    results("Nearest optional hand-fit land, %.3f mm (%s)." % min(hand_fit))
    assert min(smt)[0] >= (3.25 if perforated else 3.6), min(smt)
    results("Nearest fitted SMT pad bounding box, %.3f mm (%s)." % min(smt))
    results(
        "Nearest carrier pad including through-holes, %.3f mm (%s)."
        % min(
            (removal.distance(b), ref(fp))
            for fp, p, x, y, b in apertures
            if not fp[1].startswith("Panel:")
        )
    )
    results("Source hashes")
    for k, f in SOURCES.items():
        results(k + "  " + digest(f))
    results(
        "Nominal geometry. No simulation of FR-4 stress, cutter tolerance, assembly fixture or separation force."
    )
    (path.parent / "Checks.txt").write_text("\n".join(report) + "\n")
    print(path.name, *report[-8:-5], flush=True)


if __name__ == "__main__":
    sources = read_sources()
    for f in sorted(Path(sys.argv[1]).glob("*up-*/*.kicad_pcb"), reverse=True):
        if (f.parent / "Saved-DRC.rpt").exists():
            audit(f, sources)
