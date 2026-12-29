"""Generate the offline copper viewer from the v0.1 KiCad X2 and Excellon plots."""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from botaurus import copper, holes

here = Path(__file__).resolve().parent
root = here.parent

fab = root / "build/manufacturing"
out = root / "build/routing"
out.mkdir(exist_ok=True, parents=True)


def one(ext):
    (f,) = fab.glob("*." + ext)
    return f


def mm(z):
    return round(z, 6)


def origin(x, y):
    return [int(x) / 1e6, mm(69 - int(y) / 1e6)]


def parse(ext):
    path = one(ext)
    s = path.read_text()
    assert "%FSLAX46Y46*%" in s and "%MOMM*%" in s and "%LPC*%" not in s
    assert "G02*" not in s and "G03*" not in s
    aps = {}
    for i, kind, data in re.findall(r"%ADD(\d+)(C|RoundRect),([\d.X-]+)\*%", s):
        z = list(map(float, data.split("X")))
        if kind == "C":
            aps[i] = [z[0], z[0], z[0] / 2]
        else:
            assert z[-1] == 0
            a = z[1:-1:2]
            b = z[2:-1:2]
            assert min(a) == -max(a) and min(b) == -max(b)
            aps[i] = [mm(2 * (max(a) + z[0])), mm(2 * (max(b) + z[0])), z[0]]
    prior = None
    lines = []
    pads = []
    vias = []
    regions = []
    net = ref = pin = region = None
    for row in s.split("G04 APERTURE END LIST*")[1].splitlines():
        if row.startswith("%TO.N,"):
            net = row[6:-2].lstrip("/")
        elif row.startswith("%TO.C,"):
            ref = row[6:-2]
        elif row.startswith("%TO.P,"):
            pin = ".".join(row[6:-2].split(",")[:2])
        elif row == "%TD*%":
            net = pin = ref = None
        elif row == "G36*":
            region = []
        elif row == "G37*":
            assert (net or ref) in ("JP1", "GND", "RF_5V", "3V3")
            regions.append([net or ref, region])
            region = None
        elif a := re.fullmatch(r"D(\d+)\*", row):
            w, h, r = aps[a[1]]
        elif a := re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([123])\*", row):
            point = origin(a[1], a[2])
            op = a[3]
            if region is not None:
                assert op == ("1" if region else "2")
                region.append(point)
            elif op == "3":
                assert net
                if not pin and ext in ("g1", "g2") and w > 0.65:
                    pin = through[tuple(point)]
                if pin:
                    pads.append([net, pin, *point, w, h, r])
                else:
                    assert w == h == 0.65
                    vias.append([net, *point, w])
                pin = None
            elif op == "1":
                assert prior is not None and net and w > 0 and w == h
                lines.append([net, *prior, *point, w])
            prior = point
        else:
            assert row in ("", "G01*", "M02*") or row.startswith(("%TA.", "%TD.")), row
    if ext in ("gtl", "gbl"):
        assert {p: (n, x, mm(69 - y)) for n, p, x, y, *z in pads} == copper(path)
    zones = {}
    for n, region in regions:
        zones.setdefault(n, []).append(region)
    return dict(pads=pads, vias=vias, lines=lines, zones=zones)


f = parse("gtl")
b = parse("gbl")
assert set(f["zones"]) == {"GND"} and set(b["zones"]) == {"GND", "JP1"}
assert b.pop("vias") == f["vias"]
vias = f.pop("vias")
through = {(x, y): p for n, p, x, y, *_ in b["pads"] if not p.startswith("JP1.")}
inner = [parse("g1"), parse("g2")]
for i in inner:
    assert not i["lines"] and sorted(i.pop("vias")) == sorted(vias)
    assert Counter((n, p, x, y) for n, p, x, y, *_ in i["pads"]) == Counter(
        (n, p, x, y) for n, p, x, y, *_ in b["pads"] if not p.startswith("JP1.")
    )
assert set(inner[0]["zones"]) == {"GND"} and set(inner[1]["zones"]) == {"3V3", "RF_5V"}
pts = {p: (n, x, y) for n, p, x, y, *_ in f["pads"] + b["pads"]}
drill = {(x, mm(69 - y)): d for x, y, d in holes(next(fab.glob("*-PTH.drl")))}
assert {(round(x, 3), round(y, 3)) for _, x, y, w in vias} == {
    pt for pt, v in drill.items() if v == 0.3
}
assert {(x, y) for n, p, x, y, *_ in f["pads"] if p in {p[1] for p in b["pads"]}} == {
    pt for pt, v in drill.items() if v != 0.3
}
npth = [(x, mm(69 - y), d) for x, y, d in holes(next(fab.glob("*-NPTH.drl")))]
assert sorted(npth) == [(x, y, 3.2) for x in (3.5, 36.5) for y in (3.5, 65.5)]
nets = {
    line.split()[0]: line.split()[1:]
    for line in (root / "verification/Nets.txt").read_text().splitlines()
}
assert {p: n for n, pins in nets.items() for p in pins} == {
    p: v[0] for p, v in pts.items()
}
pcb = next((root / "design").glob("*.kicad_pcb"))
assert (
    hashlib.sha256(pcb.read_bytes()).hexdigest()
    == json.loads((root / "build/verification/checks.json").read_text())["pcb_sha256"]
)
# Verify every X2 stroke, including width and net, against the editable board.
expected = Counter()
for x, y, u, v, w, side, net in re.findall(
    r'\(segment\s+\(start ([.\d]+) ([.\d]+)\)\s+\(end ([.\d]+) ([.\d]+)\)\s+\(width ([.\d]+)\)\s+\(layer "([FB])\.Cu"\)\s+\(net "/([^"]+)"\)',
    pcb.read_text(),
):
    expected[
        (
            side,
            net,
            mm(float(x) - 102.7),
            mm(float(y) - 65),
            mm(float(u) - 102.7),
            mm(float(v) - 65),
            float(w),
        )
    ] += 1
assert (
    sum(expected.values())
    == json.loads((root / "build/verification/checks.json").read_text())["routing"][
        "track_segments"
    ]
)
assert (
    Counter(
        (side, *line) for side, layer in [("F", f), ("B", b)] for line in layer["lines"]
    )
    == expected
)
print(
    "Verified",
    len(pts),
    "pads,",
    len(vias),
    "vias,",
    len(drill) + len(npth),
    "holes,",
    len(expected),
    "segments",
)
for s, z in [("F", f), ("B", b)]:
    print(s, len(z["lines"]), len(z["zones"]["GND"]), len(z["pads"]))
for layer in (f, *inner, b):
    for n, regions in layer["zones"].items():
        layer["zones"][n] = "".join(
            "M" + " ".join(f"{x},{y}" for x, y in region) + "Z" for region in regions
        )
data = dict(
    layers=[f, *inner, b],
    via=vias,
    holes=[[*pt, d] for pt, d in drill.items() if d != 0.3],
    mounts=npth,
    nets=nets,
)
template = (here / "copper.html").read_text()
(out / "Botaurus-Copper.html").write_text(
    template.replace("__GEOMETRY__", json.dumps(data, separators=(",", ":")))
)
