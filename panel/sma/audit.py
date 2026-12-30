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
    HEIGHT,
    SOURCES,
    WIDTH,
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
    perforated = "-Snap" in path.stem
    half = 3.25 if perforated else 2.50
    panel = sx.loads(path.read_text())
    positions, _ = plan(n)
    report = []
    results = lambda s: report.append(s)
    results(f"{path.stem}  |  {WIDTH[n]} x {HEIGHT[n]} mm  |  v0.1 review")
    for rpt in ("DRC.rpt", "Saved-DRC.rpt"):
        raw = (path.parent / rpt).read_text()
        assert "0 DRC violations" in raw and "0 unconnected pads" in raw and "0 Footprint errors" in raw
    results("KiCad refill and saved-file DRC both clean. Panel is PCB-only.")
    records = list(csv.reader((path.parent / "Separation.csv").open()))[1:]
    factory = [(float(row[2]), float(row[3])) for row in records if row[0].startswith("FACTORY")]
    retain = [(row[1], float(row[2]), float(row[3])) for row in records if row[0].startswith("CUSTOMER")]
    removal = unary_union([box(x - half, y - 1, x + half, y + 1) for x, y in factory])
    blank = solid(panel, (1, 1))
    assert blank.area > 0 and blank.bounds == (0, 0, WIDTH[n], HEIGHT[n])
    released = blank.difference(removal)
    assert len(released.geoms) == n + 1, [(p.area, p.bounds) for p in released.geoms]
    (frame,) = [p for p in released.geoms if p.contains(Point(1, 1))]
    results(
        f"{len(factory)} factory tabs removed flush. Exactly {n} connected units and a single waste frame."
    )
    results(
        f"{len(retain)} customer tabs retained, {4 * len(retain)} customer drills and {len(retain)} rear GND links checked."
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
    if perforated:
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
    assert len(fids) == 3 and min(min(x, WIDTH[n] - x, y, HEIGHT[n] - y) for x, y in fids) >= 5.5
    tracks = [(s, LineString([point(s, "start"), point(s, "end")])) for s in ks(panel, "segment")]
    for key, x, y in retain:
        section = LineString([(x, y - 2.25), (x, y + 2.25)])
        assert removal.disjoint(section)
        (t,) = [s for s, ln in tracks if ln.intersects(section)]
        assert v(t, "net") == "/" + key + "/GND" and v(t, "layer") == "B.Cu" and v(t, "width") == 0.2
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
        results(f"{key}  released outline matches original, both SMA webs intact.")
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
    smt = []
    for fp, p, x, y, b in apertures:
        if fp[1].startswith("Panel:"):
            continue
        distance = removal.distance(b)
        candidates.append((distance, ref(fp)))
        if str(p[2]) == "smd":
            smt.append((distance, ref(fp)))
    for zone in ks(panel, "zone"):
        for poly in ks(zone, "filled_polygon"):
            fill = Polygon([pt[1:3] for pt in ks(g(poly, "pts"), "xy")])
            if not fill.is_valid:
                fill = fill.buffer(0)
            candidates.append((removal.distance(fill), v(poly, "layer")))
    assert min(candidates)[0] >= 0.34999, min(candidates)
    results("Factory removal to copper, %.3f mm minimum (%s)." % min(candidates))
    assert min(smt)[0] >= (3.25 if perforated else 3.6), min(smt)
    results("Nearest SMT pad bounding box, %.3f mm (%s)." % min(smt))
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
