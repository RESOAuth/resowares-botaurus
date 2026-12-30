"""Botaurus v0.1 SMA mixed-carrier review panels. Requires KiCad 10, sexpdata, Shapely 2.
Run with --out <new-directory>. Each output has its own board, local libraries and checks.
Coordinates below are in mm from the top left. No carrier project is ever written.
"""

import argparse
import csv
import hashlib
import json
import math
import subprocess
import uuid
from collections import Counter
from copy import deepcopy
from itertools import combinations, count
from pathlib import Path

import sexpdata as sx
from shapely import LineString, box

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {k: next(ROOT.glob(k + " - */options/SMA/*.kicad_pcb")) for k in ("OL", "XQ", "PI")}
SIZE = {"OL": (154.62, 40), "XQ": (88.5, 40), "PI": (83.5, 56)}
LANDS = {"OL": [40, 94, 138], "XQ": [36, 65], "PI": [34, 61]}
GAP = 2
RAIL = 8
RIB = 6
WIDTH = {6: 199, 7: 274.5, 9: 274.5}
HEIGHT = {6: 218, 7: 168, 9: 210}


def plan(n):
    # Cavities are outlined around groups, with a 2 mm routed perimeter.
    # Each column has identical tab centres through every row.
    cavities = []
    boards = []

    def bank(k, cols, rows, x, y):
        w, h = SIZE[k]
        cavities.append((x - GAP, y - GAP, round(x + cols * (w + GAP), 5), y + rows * (h + GAP)))
        for row in range(rows):
            for col in range(cols):
                boards.append((k + str(1 + row * cols + col), x + col * (w + GAP), y + row * (h + GAP)))

    if n == 6:
        bank("OL", 1, 2, (199 - 154.62) / 2, 10)
        bank("XQ", 2, 1, 10, 102)
        bank("PI", 2, 1, 15, 152)
    else:
        rows = (n - 3) // 2
        bank("OL", 1, rows, 10, 10)
        bank("XQ", 1, rows, 176, 10)
        bank("PI", 3, 1, 10, 10 + rows * 42 + 8)
    B = [box(x, y, x + SIZE[key[:2]][0], y + SIZE[key[:2]][1]) for key, x, y in boards]
    C = [box(*p) for p in cavities]
    assert min(a.distance(b) for a, b in combinations(B, 2)) >= 1.99999
    assert min(a.distance(b) for a, b in combinations(C, 2)) >= RIB - 0.00001
    assert all(box(RAIL, RAIL, WIDTH[n] - RAIL, HEIGHT[n] - RAIL).covers(p) for p in C)
    assert len(boards) == n and min(Counter(k[:2] for k, x, y in boards).values()) >= 2
    return boards, cavities


def ks(a, k):
    return [t for t in a if isinstance(t, list) and t and str(t[0]) == k]


def g(a, k):
    return next(iter(ks(a, k)), [None, None])


def v(a, k):
    return g(a, k)[1]


def nodes(a):
    if not isinstance(a, list):
        return
    yield a
    for i in a:
        if isinstance(i, list):
            yield from nodes(i)


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def num(x):
    return round(x, 6)


def ref(p):
    return g(p, "property")[2]


def isedge(d):
    return v(d, "layer") == "Edge.Cuts"


def point(t, k):
    return tuple(g(t, k)[1:3])


def ang(p, rotation):
    if len(p) == 3:
        p.append(0)
    p[3] = num((p[3] + rotation + 180) % 360 - 180)
    if p[3] == -180:
        p[3] = 180


def read_sources():
    sources = {k: sx.loads(f.read_text()) for k, f in SOURCES.items()}
    for k, b in sources.items():
        assert v(g(b, "general"), "thickness") == 1.6
        assert g(g(b, "setup"), "stackup") == g(g(sources["PI"], "setup"), "stackup")
        for key in ["pad_to_mask_clearance", "solder_mask_min_width", "tenting"]:
            assert g(g(b, "setup"), key) == g(g(sources["PI"], "setup"), key)
    return sources


def place(src, key, x, y):
    # Absolute KiCad graphic and zone coordinates rotate with the carrier.
    # Footprint children use local coordinates, pads store an absolute angle.
    kind = key[:2]
    turn = 0 if kind == "PI" else -90
    w, h = SIZE[kind]
    edges = [n for n in src[1:] if isedge(n)]
    assert all(str(t[0]) in ("gr_line", "gr_arc") for t in edges)
    pts = [point(t, i) for t in edges for i in ("start", "end")]
    a, b, c, d = LineString(pts).bounds
    assert (num(c - a), num(d - b)) == ((h, w) if turn else (w, h))

    def tr(q):
        u, z = q[1:3]
        q[1:3] = [num(x + d - z), num(y + u - a)] if turn else [num(x + u - a), num(y + z - b)]

    for obj in src[1:]:
        tag = str(obj[0])
        if tag in (
            "version",
            "generator",
            "generator_version",
            "general",
            "paper",
            "title_block",
            "layers",
            "setup",
            "embedded_fonts",
        ):
            continue
        p = deepcopy(obj)
        for t in nodes(p):
            if str(t[0]) == "uuid":
                t[1] = str(uuid.uuid5(uuid.NAMESPACE_URL, "Botaurus/SMA/" + key + "/" + t[1]))
            if str(t[0]) == "net" and t[1]:
                t[1] = "/" + key + "/" + t[1].lstrip("/")
        if tag == "footprint":
            p[1] = kind + "-" + p[1]
            g(p, "property")[2] = key + "_" + ref(p)
            tr(g(p, "at"))
            ang(g(p, "at"), turn)
            for pad in ks(p, "pad") + ks(p, "property"):
                ang(g(pad, "at"), turn)
            assert not ks(p, "fp_text")
            p[:] = [
                i
                for i in p
                if type(i) != list or str(i[0]) not in ("path", "sheetfile", "sheetname", "model")
            ]
        else:
            assert tag in (
                "segment",
                "via",
                "zone",
                "gr_text",
                "gr_arc",
                "gr_line",
                "gr_poly",
                "gr_rect",
                "gr_circle",
            )
            for t in nodes(p):
                if str(t[0]) in ("at", "start", "mid", "end", "center", "xy"):
                    tr(t)
            if tag == "gr_text":
                ang(g(p, "at"), turn)
        yield p


def libraries(out, sources, perforated):
    table = sx.loads("(fp_lib_table (version 7))")
    defs = {}
    for k, source in SOURCES.items():
        for lib in ks(sx.loads((source.parent / "fp-lib-table").read_text()), "lib"):
            name = v(lib, "name")
            where = Path(v(lib, "uri").replace("${KIPRJMOD}", str(source.parent)))
            defs[k + "-" + name] = {
                f.name: f.read_text()
                for f in where.glob("*.kicad_mod")
                if name + ":" + f.stem in {p[1] for p in ks(sources[k], "footprint")}
            }
            assert defs[k + "-" + name], where
    spec = {
        "Fiducial": '(pad "1" smd circle (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask") (solder_mask_margin 0.35) (clearance 0.5))',
        "Tooling": '(pad "" np_thru_hole circle (at 0 0) (size 2 2) (drill 2) (layers "*.Cu" "*.Mask"))',
    }
    if perforated:
        spec["Factory5"] = " ".join(
            f'(pad "" np_thru_hole circle (at {x} 0) (size 0.55 0.55) (drill 0.55) (layers "*.Cu" "*.Mask"))'
            for x in [-1.8, -0.9, 0, 0.9, 1.8]
        )
    defs["Panel"] = {}
    for name, pads in spec.items():
        defs["Panel"][
            name + ".kicad_mod"
        ] = f'''(footprint "{name}" (version 20260206) (generator "pcbnew") (layer "F.Cu")
        (attr exclude_from_pos_files exclude_from_bom)
        (property "Reference" "REF**" (at 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
        (property "Value" "{name}" (at 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
        {pads})'''
    for name, files in defs.items():
        dirname = name + ".pretty"
        table.append(
            sx.loads(
                f'(lib (name "{name}")(type "KiCad")(uri "${{KIPRJMOD}}/{dirname}")(options "")(descr "Panel reference"))'
            )
        )
        dest = out / dirname
        dest.mkdir(exist_ok=True)
        for filename, content in files.items():
            (dest / filename).write_text(content)
    (out / "fp-lib-table").write_text(sx.dumps(table) + "\n")
    return defs["Panel"]


def generate(out, n, perforated, sources):
    w, h = WIDTH[n], HEIGHT[n]
    positions, pockets = plan(n)
    waist = 4.5 if perforated else 3.0
    half = waist / 2 + 1
    mode = "Snap" if perforated else "Route"
    path = out / f"Botaurus-{n}up-{mode}.kicad_pcb"
    out.mkdir(parents=True, exist_ok=True)
    special = libraries(out, sources, perforated)
    template = sources["PI"]
    panel = sx.loads(f"""(kicad_pcb (version 20260206) (generator "pcbnew") (generator_version "10.0")
    (general (thickness 1.6) (legacy_teardrops no)) (paper "A3")
    (title_block (title "RESOWares Botaurus - {n} carriers with SMA strips") (rev "v0.1 DFM")
    (company "RESOAuth") (comment 1 "Keep every SMA strip and both GND links attached.")))""")
    panel.extend([deepcopy(g(template, i)) for i in ("layers", "setup")])
    for prop in ("aux_axis_origin", "grid_origin"):
        g(g(panel, "setup"), prop)[1:] = [0, 0]
    serial = count()

    def uid():
        return [
            sx.Symbol("uuid"),
            str(uuid.uuid5(uuid.NAMESPACE_URL, f"Botaurus/{n}/{mode}/" + str(next(serial)))),
        ]

    def add(s):
        p = sx.loads(s)
        p.append(uid())
        panel.append(p)

    def tool(name, r, x, y):
        p = sx.loads(special[name + ".kicad_mod"])
        p[1] = "Panel:" + name
        p[:] = [u for u in p if type(u) != list or str(u[0]) not in ("version", "generator")]
        g(p, "property")[2] = r
        p.insert(3, [sx.Symbol("at"), x, y])
        for e in [p] + ks(p, "pad") + ks(p, "property"):
            e.append(uid())
        panel.append(p)

    def edge(a, b, mid=None):
        x, y = map(num, a)
        u, z = map(num, b)
        middle = "" if not mid else f"(mid {num(mid[0])} {num(mid[1])})"
        add(
            f'(gr_{"arc" if mid else "line"} (start {x} {y}) {middle} (end {u} {z}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts"))'
        )

    def silk(x, y, s, size=1.15):
        add(
            f'(gr_text "{s}" (at {x} {y} 0) (layer "F.SilkS") (effects (font (size {size} {size}) (thickness 0.2))))'
        )

    for a, b in [((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (0, h)), ((0, h), (0, 0))]:
        edge(a, b)
    r = 1 - math.sqrt(0.5)
    for a, b, c, d in pockets:
        edge((a + 1, b), (c - 1, b))
        edge((c - 1, b), (c, b + 1), (c - r, b + r))
        edge((c, b + 1), (c, d - 1))
        edge((c, d - 1), (c - 1, d), (c - r, d - r))
        edge((c - 1, d), (a + 1, d))
        edge((a + 1, d), (a, d - 1), (a + r, d - r))
        edge((a, d - 1), (a, b + 1))
        edge((a, b + 1), (a + 1, b), (a + r, b + r))
    for i, (x, y) in enumerate([(6, 5.5), (w - 6, 5.5), (6, h - 5.5), (w - 6, h - 5.5)]):
        tool("Tooling", "TOOL" + str(i + 1), x, y)
    for i, (x, y) in enumerate([(16, 5.6), (w - 21, 5.6), (16, h - 5.6)]):
        tool("Fiducial", "FID" + str(i + 1), x, y)
    silk(w / 2, 4, f"RESOWares Botaurus   v0.1     /     {n} UP     /     KEEP ALL SMA STRIPS ATTACHED")
    silk(
        w / 2,
        h - 4,
        (
            "5 HOLES  /  FACTORY     +     4 HOLES  /  KEEP"
            if perforated
            else "ROUTE SOLID TABS ONLY     /     KEEP ALL PERFORATIONS"
        ),
    )
    tabs = {}
    keep = []
    custody = []
    for key, x, y in positions:
        k = key[:2]
        cw, ch = SIZE[k]
        items = list(place(sources[k], key, x, y))
        panel.extend(items)
        # The wider snap web shifts another 0.4 mm away from J5.
        for offset in [36, 64.6] if perforated and k == "XQ" else LANDS[k]:
            for side in (-1, 1):
                u = num(x + offset)
                z = y - 1 if side == -1 else y + ch + 1
                tabs.setdefault((u, z), []).append(key)
        custody.append([key, num(x), num(y), 0 if k == "PI" else 90, cw, ch])
        for sym, offset in enumerate((6.75, 33.25)):
            keep.append((key, num(x + 17.5), num(y + offset + (8 if k == "PI" else 0))))
    # Open just the straight carrier and frame edges at the two shoulders
    # of each web. No edge of any SMA strip is used to restrain a panel.
    found = Counter()
    for p in panel[:]:
        if str(p[0]) != "gr_line" or not isedge(p):
            continue
        a, b = point(p, "start")
        c, d = point(p, "end")
        if b != d:
            continue
        a, c = sorted((a, c))
        hits = sorted((u, z) for u, z in tabs if abs(z - b) == 1 and a + half < u < c - half)
        if not hits:
            continue
        panel.remove(p)
        for u, z in hits:
            edge((a, b), (u - half, b))
            a = u + half
            found[u, z] += 1
        edge((a, b), (c, b))
    assert len(found) == len(tabs) and set(found.values()) == {2}
    for idx, (u, z) in enumerate(sorted(tabs, key=lambda t: (t[1], t[0])), 1):
        for s in (-1, 1):
            l = u + s * half
            edge((l, z - 1), (l, z + 1), (l - s, z))
        # Extend the original edge clearance slightly, including after a refill.
        a = num(u - half - 0.65)
        b = num(u + half + 0.65)
        add(f"""(zone (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (name "Factory {idx:02d} - no copper fill")
          (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.2)
          (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))
          (polygon (pts (xy {a} {z - 1.45}) (xy {b} {z - 1.45}) (xy {b} {z + 1.45}) (xy {a} {z + 1.45}))))""")
        if perforated:
            tool("Factory5", f"FAB{idx}", u, z)
    with (out / "Positions.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Carrier", "Left_mm", "Top_mm", "Clockwise_deg", "Width_mm", "Height_mm"])
        writer.writerows(custody)
    with (out / "Separation.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["Action", "Carrier", "Tab_centre_X_mm", "Tab_centre_Y_mm", "Waist_mm", "NPTH_per_tab"]
        )
        for u, z in sorted(tabs, key=lambda t: (t[1], t[0])):
            writer.writerow(
                ["FACTORY - remove flush", " + ".join(tabs[u, z]), u, z, waist, 5 if perforated else 0]
            )
        for key, u, z in keep:
            writer.writerow(["CUSTOMER - KEEP both links", key, u, z, 4.5, 4])
    project = json.loads(SOURCES["PI"].with_suffix(".kicad_pro").read_text())
    project["meta"]["filename"] = path.with_suffix(".kicad_pro").name
    project["sheets"] = []
    project["boards"] = []
    path.with_suffix(".kicad_pro").write_text(json.dumps(project, indent=2) + "\n")
    path.write_text(
        "(kicad_pcb\n" + "\n".join(sx.dumps(p).replace(" (xy ", "\n(xy ") for p in panel[1:]) + ")\n"
    )
    print(path.name, w, h, len(tabs), "factory", len(keep), "retained", flush=True)
    return path


def run_drc(path):
    proc = subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--refill-zones",
            "--save-board",
            "--exit-code-violations",
            "--output",
            str(path.parent / "DRC.rpt"),
            str(path),
        ],
        text=True,
        capture_output=True,
    )
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr + (path.parent / "DRC.rpt").read_text()[:1000])
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--exit-code-violations",
            "--output",
            str(path.parent / "Saved-DRC.rpt"),
            str(path),
        ],
        check=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--counts", type=int, nargs="+", choices=[6, 7, 9], default=[9, 7, 6])
    cli.add_argument("--snaps", action="store_true", help="Alternative five-hole factory perforations")
    args = cli.parse_args()
    before = {k: digest(f) for k, f in SOURCES.items()}
    sources = read_sources()
    for n in args.counts:
        dest = args.out.resolve() / (f"{n}up-" + ("Snap" if args.snaps else "Route"))
        path = generate(dest, n, args.snaps, sources)
        run_drc(path)
    assert before == {k: digest(f) for k, f in SOURCES.items()}
