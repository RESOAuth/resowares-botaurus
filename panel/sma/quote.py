"""Checked PCBWay plots for routed panels. Keep the cut instructions separate."""

import argparse
import re
import subprocess
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import sexpdata as sx
from shapely import LineString

from audit import pads
from build import dimensions, row_count, WIDTH, g, isedge, ks, plan, point, v


def plot_check(home, count=9, smt=False, edge_snaps=False):
    name = f"{count}up-" + ("EdgeSnap" if edge_snaps else "Route")
    pcb = home / name / f"Botaurus-{name}.kicad_pcb"
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        for cmd in [
            [
                "gerbers",
                "--use-drill-file-origin",
                "--layers",
                "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
                + (",F.Paste" if smt else ""),
            ],
            [
                "drill",
                "--drill-origin",
                "plot",
                "--generate-tenting",
                "--excellon-separate-th",
                "--excellon-units",
                "mm",
            ],
        ]:
            subprocess.run(
                ["kicad-cli", "pcb", "export", *cmd, "-o", str(out) + "/", str(pcb)],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        board = sx.loads(pcb.read_text())
        origin = ks(g(board, "setup"), "aux_axis_origin")
        ox, oy = origin[0][1:3] if origin else (0, 0)

        def coord(t, d):
            return (round(t[0] - ox, 3), round(oy - t[1], 3), d)

        plated = Counter(coord(point(t, "at"), v(t, "drill")) for t in ks(board, "via"))
        plain = Counter()
        for fp, pad, x, y, _ in pads(board):
            if v(pad, "drill"):
                (plain if str(pad[2]) == "np_thru_hole" else plated)[coord((x, y), v(pad, "drill"))] += 1
        for label, correct in [("PTH", plated), ("NPTH", plain)]:
            text = (out / (pcb.stem + "-" + label + ".drl")).read_text()
            assert "METRIC" in text and "M30" in text
            tools = {k: float(d) for k, d in re.findall(r"^(T\d+)C([0-9.]+)", text, re.M)}
            seen = Counter()
            for line in text.splitlines():
                if line in tools:
                    dia = tools[line]
                if line.startswith("X"):
                    x, y = map(float, line[1:].split("Y"))
                    seen[x, y, dia] += 1
            assert seen == correct, (seen - correct, correct - seen)
            print(label, len(seen), "matched", flush=True)
        rows = sum(row_count(key, count == 6) for key, _, _ in plan(count, True)[0]) if edge_snaps else 0
        assert sum(1 for x, y, d in plain if d == 0.55) == 8 * count + 5 * rows
        print(f"Verified {rows * 5} factory and {count * 8} retained 0.55 mm NPTHs")
        edge = (out / (pcb.stem + "-Edge_Cuts.gm1")).read_text()
        assert "%FSLAX46Y46*%" in edge
        points = [
            (round(ox + int(x) / 1e6, 6), round(oy - int(y) / 1e6, 6))
            for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)", edge, re.M)
        ]
        required = [point(e, k) for e in board[1:] if isedge(e) for k in ("start", "end")]
        assert Counter(required) == Counter(points)
        assert LineString(points).bounds == (0, 0, *dimensions(count, edge_snaps))
        print("Matched", len(required), "outline endpoints", flush=True)
        files = [p for p in out.iterdir() if p.suffix not in (".gbrjob", ".gtp")]
        assert len(files) == 11
        assert {p.suffix for p in files} == {
            ".drl",
            ".gtl",
            ".g1",
            ".g2",
            ".gbl",
            ".gts",
            ".gbs",
            ".gto",
            ".gbo",
            ".gm1",
        }
        assert all(p.read_text().rstrip().endswith("M02*") for p in files if p.suffix != ".drl")
        with zipfile.ZipFile(home / (pcb.stem + "-DFM.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(files):
                z.write(path, path.name)
        if smt:
            from panel_assembly import assembly

            assembly(pcb, board, count, (ox, oy), out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("home", type=Path)
    cli.add_argument("--count", type=int, choices=sorted(WIDTH), default=9)
    cli.add_argument("--smt", action="store_true", help="Also check and export the front SMT package")
    cli.add_argument("--edge-snaps", action="store_true", help="Export factory edge rows")
    args = cli.parse_args()
    plot_check(args.home, args.count, args.smt, args.edge_snaps)
