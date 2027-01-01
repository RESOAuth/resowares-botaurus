"""DC sheet model of the XIAO supply and return. No contacts or source impedance.

The input is the saved KiCad board, read by tools/sma/copper.py. Set AREA (mm²) and PLATING (µm) for sensitivity checks.
"""

import os
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import shapely as sh
import triangle as tr
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely.geometry import LineString, Point, Polygon, box

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/sma'))
from copper import geometry
g=geometry("XQ")
keys = "FGPB" if len(g["layers"]) == 4 else "FB"
g.update(dict(zip(keys, g["layers"])))
section = g["section_mm"]
assert len(section) == 2 * len(keys) - 1
foil_um = {l: 1000 * t for l, t in zip(keys, section[::2])}
barrel_mm = [(a + c) / 2 + b for a, b, c in
             zip(section[::2], section[1::2], section[2::2])]


def rr(x, y, w, h, r):
    if w == h == 2 * r:
        return Point(x, y).buffer(r, quad_segs=48)
    return box(x - w / 2 + r, y - h / 2 + r, x + w / 2 - r, y + h / 2 - r).buffer(
        r, quad_segs=32
    )


def regions(s):
    return sh.union_all(
        [
            Polygon([tuple(map(float, v.split(","))) for v in p.split()]).buffer(0)
            for p in re.findall(r"M([^Z]+)Z", s)
        ]
    )


def polys(geo):
    return list(geo.geoms) if hasattr(geo, "geoms") else [geo]


def stroke(x, y, X, Y, w):
    return LineString([(x, y), (X, Y)]).buffer(w / 2, quad_segs=40)


def get_copper(layer):
    z = g[layer]
    feats = []
    for n, p, x, y, w, h, r in z["pads"]:
        feats.append((n, "pad", p, rr(x, y, w, h, r)))
    for n, x, y, w in g["via"]:
        feats.append((n, "via", (x, y), Point(x, y).buffer(w / 2, quad_segs=48)))
    for n, x, y, X, Y, w in z["lines"]:
        feats.append((n, "track", (x, y, X, Y, w), stroke(x, y, X, Y, w)))
    for n, s in z["zones"].items():
        feats.append((n, "pour" if n == "GND" else "bridge", n, regions(s)))
    return feats


features = {l: get_copper(l) for l in keys}
drills = [(x, y, 0.30) for n, x, y, d in g["via"]] + g["holes"]
holes = sh.union_all([Point(x, y).buffer(d / 2, quad_segs=24) for x, y, d in drills])


def netcu(l, nets):
    return sh.union_all(
        [geo for n, k, name, geo in features[l] if n in nets]
    ).difference(holes)


ground = {l: netcu(l, ["GND"]) for l in keys}
power = {l: netcu(l, ["RF_VCC", "VBUS", "JP1"]) for l in keys}
pads = {p: (n, x, y, w, h, r) for l in keys for n, p, x, y, w, h, r in g[l]["pads"]}
area = float(os.getenv("AREA", "0.022"))
thickness = float(os.getenv("PLATING", "20"))  # um


def Rvia(d):
    return 17.24 * 1.6 / (np.pi * d * thickness)  # mOhm


def meshes(poly):
    for geom in polys(poly):
        if geom.area < 1e-6:
            continue
        geom = geom.simplify(0.0025, preserve_topology=True)
        pts = []
        segs = []
        mids = []
        for num, ring in enumerate([geom.exterior, *geom.interiors]):
            base = len(pts)
            if num:
                mids.append(Polygon(ring).representative_point().coords[0])
            pts += list(ring.coords[:-1])
            segs.extend(
                (j, j + 1 if j + 1 < len(pts) else base) for j in range(base, len(pts))
            )
        z = dict(vertices=pts, segments=segs)
        if mids:
            z.update(holes=mids)
        t = tr.triangulate(z, "pq25a%.6fQ" % area)
        yield t["vertices"], t["triangles"]


def system(cu, nets):
    pts = []
    tri = []
    nvert = 0
    offset = {}
    resistances = []
    for l in keys:
        low = nvert
        for vtx, ts in meshes(cu[l]):
            pts.append(vtx)
            tri.append(ts + nvert)
            nvert += len(vtx)
            resistances.extend([17.24 / foil_um[l]] * len(ts))
        offset[l] = (low, nvert)
    pts = np.vstack(pts)
    tri = np.vstack(tri)
    v = pts[tri]
    # Linear triangular elements. Local stiffness matrix is dot(grad N,grad N)*area/Rs.
    dp = v[:, 1, :] - v[:, 0, :]
    dq = v[:, 2, :] - v[:, 0, :]
    twice_area = np.abs(dp[:, 0] * dq[:, 1] - dp[:, 1] * dq[:, 0])
    assert np.min(twice_area) > 0
    print("Triangles", len(v), "vertices", len(pts))
    d = np.roll(v, 1, axis=1) - np.roll(v, -1, axis=1)
    K = (d @ d.transpose(0, 2, 1)) / (
        np.asarray(resistances)[:, None, None] * 2 * twice_area[:, None, None]
    )
    nodes = np.arange(len(pts))
    # Each SMA anchor has two drilled pads and surface copper with one pad
    # number. Match every barrel by centre instead of collapsing those pads.
    diameters = {(x, y): dia for x, y, dia in g["holes"]}
    drilled = [(ref, x, y, diameters[x, y])
               for n, ref, x, y, *_ in g["F"]["pads"] if (x, y) in diameters]
    assert len(drilled) == len(diameters) and {(x, y) for _, x, y, _ in drilled} == set(diameters)
    counts = Counter(ref for ref, *_ in drilled)
    pths = [
        (ref if counts[ref] == 1 else f"{ref}@{x},{y}", x, y, dia)
        for ref, x, y, dia in drilled if pads[ref][0] in nets
    ]
    pths.extend(
        [
            (f"via{i}", x, y, 0.30)
            for i, (net, x, y, _) in enumerate(g["via"])
            if net in nets
        ]
    )
    vias = []
    terminals = {}
    for name, x, y, dia in pths:
        ends = []
        for l, (a, b) in offset.items():
            dist = np.hypot(pts[a:b, 0] - x, pts[a:b, 1] - y)
            ind = np.where(abs(dist - dia / 2) < 0.004)[0] + a
            assert len(ind) > 7, (name, l, len(ind))
            nodes[ind] = ind[0]
            ends.append(ind[0])
            terminals[name + l] = ind[0]
        # Barrel sections between the copper midplanes, in stack order.
        for start, end, L in zip(
            ends, ends[1:], barrel_mm
        ):
            vias.append((start, end, 1.60 / (Rvia(dia) * L)))
    for name, (n, x, y, w, h, r) in pads.items():
        if n in nets and name.startswith("U2."):
            a, b = offset["F"]
            # approximate soldered joint centered on castellation
            ind = (
                np.where((abs(pts[a:b, 0] - x) < 0.70) & (abs(pts[a:b, 1] - y) < 0.50))[
                    0
                ]
                + a
            )
            assert len(ind) > 1
            nodes[ind] = ind[0]
            terminals[name] = ind[0]
    _, mapping = np.unique(nodes, return_inverse=True)
    terms = {k: mapping[q] for k, q in terminals.items()}
    num = mapping.max() + 1
    ti = mapping[tri]
    rows = np.broadcast_to(ti[:, :, None], K.shape).ravel()
    cols = np.broadcast_to(ti[:, None, :], K.shape).ravel()
    values = K.ravel()
    for u, w, c in vias:
        u, w = mapping[u], mapping[w]
        rows = np.r_[rows, u, u, w, w]
        cols = np.r_[cols, u, w, u, w]
        values = np.r_[values, c, -c, -c, c]
    A = coo_matrix((values, (rows, cols)), shape=(num, num)).tocsr()

    from scipy.sparse.csgraph import connected_components
    count = connected_components(A, directed=False, return_labels=False)
    assert count == 1, f"{nets} has {count} disconnected copper regions in the DC model"
    return A, terms


def resistance(sys, srclist, targets, tag):
    A, terms = sys
    src = np.array([terms[s] for s in srclist])
    tar = np.array([terms[s] for s in targets])
    keep = np.ones(A.shape[0], bool)
    keep[tar] = False
    vec = np.zeros((A.shape[0], len(src)))
    vec[src, np.arange(len(src))] = 1
    V = np.zeros_like(vec)
    V[keep] = spsolve(A[keep][:, keep].tocsc(), vec[keep]).reshape(-1, len(src))
    res = np.diag(V[src, :])
    assert np.isfinite(res).all()
    for i, s in enumerate(srclist):
        print(f"{s:9s} → {tag:13s} {res[i]:.4f} mΩ    {res[i] * 1.1:.3f} mV at 1.1A")
    return res


if __name__ == "__main__":
    returns = resistance(
        system(ground, ["GND"]),
        ["U1.13F", "J2.2B", "J3.2B"],
        [k for k in pads if k.startswith("U2.") and pads[k][0] == "GND"],
        "U2 Ground",
    )
    feed = resistance(
        system(power, ["VBUS", "RF_VCC", "JP1"]),
        ["U1.14F", "J2.1B", "J3.1B"],
        ["U2.1"],
        "U2.1",
    )
    print(
        "Loop drops in mV at 1.10 A (U1 top, J2 rear, J3 rear)", 1.10 * (returns + feed)
    )
