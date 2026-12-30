"""Optional Waveshare G/H fit check with CadQuery 2.6 and sexpdata.
Usage: python3 verification/poe.py H '/path/to/PoE HAT (H).step'
No vendor STEP geometry is bundled. Dimensions are in mm.
"""

from pathlib import Path
import math
import sys
import cadquery as cq
import sexpdata as sx

root = Path(__file__).resolve().parents[1]


def kids(o, key):
    return [v for v in o if isinstance(v, list) and v and str(v[0]) == key]


def child(o, key):
    return next(iter(kids(o, key)))


def coords(x):
    return child(x, "at")[1:3]


def load(path):
    return cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())


def fit(model, path):
    assert model in ("G", "H")
    is_h = model == "H"
    b = sx.loads(next((root / "design").glob("*.kicad_pcb")).read_text())
    fp = {
        next(p[2] for p in kids(f, "property") if p[1] == "Reference"): f
        for f in kids(b, "footprint")
    }
    x0, y0 = coords(fp["H1"])
    upper = [
        (round(x - x0, 5), round(y0 - y, 5))
        for x, y in map(coords, [fp[f"H{i}"] for i in range(1, 5)])
    ]
    assert set(upper) == {(0, 0), (58, 0), (0, -49), (58, -49)}
    j = fp["J1"]
    x1, y1 = coords(j)
    assert (x1 - x0, y0 - y1) == (29, 0)
    assert child(j, "layer")[1] == "B.Cu"
    # Check the hole pattern in the supplier PCB, including the GPIO field.
    lower = load(path).rotate((0, 0, 0), (0, 0, 1), 180).translate((62.5 if is_h else 61.49, 4, 0))
    pcb = max(lower.Solids(), key=lambda s: s.Volume())
    top = max(
        (f for f in pcb.Faces() if abs(f.Center().z) < 0.001 and f.geomType() == "PLANE"),
        key=lambda f: f.Area(),
    )
    holes = []
    for w in top.innerWires():
        r = w.BoundingBox()
        holes.append(((r.xmin + r.xmax) / 2, (r.ymin + r.ymax) / 2, r.xlen))

    def check(pattern, size, limit=0.02):
        found = [(x, y) for x, y, d in holes if abs(d - size) < 0.02]
        assert len(found) == len(pattern)
        error = max(min(math.dist(p, q) for q in found) for p in pattern)
        assert error < limit
        return error

    installed = upper if is_h else [p for p in upper if p != (0, -49)]
    err = check(installed, 3.015)
    gpio = [(x1 - x0 + x, y0 - y1 + y) for x, y in map(coords, kids(j, "pad"))]
    assert len(gpio) == 40
    err_gpio = check(gpio, 0.95, 0.15)
    # z=0 is the upper surface of the PoE PCB. Check J1's housing against
    # the complete assembly, culling only solids with proven larger box gaps.
    socket = (
        load(root / "design/3D/Pi-Socket.step")
        .rotate((0, 0, 0), (1, 0, 0), 180)
        .translate((29, 0, 0))
    )
    housing = max(socket.Solids(), key=lambda s: s.Volume())
    height = -housing.BoundingBox().zmin
    assert abs(height - 13.46) < 0.001
    assert abs(socket.BoundingBox().zmin + height) < 0.001
    solids = [(s, s.BoundingBox()) for s in lower.Solids()]

    def nearest(part, components):
        a = part.BoundingBox()

        def bound(b):
            return math.hypot(
                max(0, b.xmin - a.xmax, a.xmin - b.xmax),
                max(0, b.ymin - a.ymax, a.ymin - b.ymax),
                max(0, b.zmin - a.zmax, a.zmin - b.zmax),
            )

        best = math.inf
        for s, box in sorted(components, key=lambda pair: bound(pair[1])):
            if bound(box) > best:
                break
            best = min(best, part.distance(s))
        return best

    print(f"Waveshare PoE HAT ({model}) for Pi 5. Optional two-board CAD check in mm.")
    print(
        f"{len(solids)} vendor solids. Max offset across {len(installed)} mounting holes {err:.3f} and 40 GPIO holes {err_gpio:.3f}."
    )
    if not is_h:
        print(
            "The fourth corner needs separate support. Check actual header registration before fitting."
        )
    # Use uncut 65 x 56 plate and circular 5 mm spacer envelopes on shared holes.
    posts = [cq.Workplane("XY").center(x, y).circle(2.5).extrude(18).val() for x, y in installed]
    top = [pair for pair in solids if pair[1].zmax > 0.01]
    clear = min(nearest(post, top) for post in posts)
    assert clear > 0.01
    print(f"Minimum upper component clearance to spacer envelopes {clear:.3f}.")
    print("Upper spacing   PCB clearance lower bound   J1 clearance   J1 entrance above PoE")
    for gap in (16, 17, 17.5):
        pc = gap - max(bb.zmax for _, bb in solids)
        sc = nearest(socket.translate((0, 0, gap)), solids)
        assert min(pc, sc) > 0.01
        print(f"{gap:13.2f} {pc:27.3f} {sc:14.3f} {gap - height:23.2f}")
    print("Subtract J1 entrance height from measured exposed pin length to obtain insertion.")
    print(
        "Check actual socket, pin engagement, lower mounting, airflow, cable access and temperatures."
    )
    print(
        "No male extension pins, screws, solder fillets, host, cooler or case in the vendor collision check."
    )
    return lower


if __name__ == "__main__":
    fit(sys.argv[1], Path(sys.argv[2]))
