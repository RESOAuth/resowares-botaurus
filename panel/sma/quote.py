"""Bare-PCB quotation plots for the preferred panel. Keep instructions with the ZIP."""

import re
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import sexpdata as sx
from shapely import LineString

from audit import pads
from build import isedge, ks, point, v


def plot_check(home):
    pcb = home / "9up-Route" / "Botaurus-9up-Route.kicad_pcb"
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        for cmd in [
            [
                "gerbers",
                "--use-drill-file-origin",
                "--layers",
                "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts",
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

        def coord(t, d):
            return (round(t[0], 3), round(-t[1], 3), d)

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
        assert sum(1 for x, y, d in plain if d == 0.55) == 72
        edge = (out / (pcb.stem + "-Edge_Cuts.gm1")).read_text()
        assert "%FSLAX46Y46*%" in edge
        points = [(int(x) / 1e6, -int(y) / 1e6) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)", edge, re.M)]
        required = [point(e, k) for e in board[1:] if isedge(e) for k in ("start", "end")]
        assert Counter(required) == Counter(points)
        assert LineString(points).bounds == (0, 0, 274.5, 210)
        print("Matched", len(required), "outline endpoints", flush=True)
        files = [p for p in out.iterdir() if p.suffix != ".gbrjob"]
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
        with zipfile.ZipFile(home / "Botaurus-9up-Route-DFM.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(files):
                z.write(path, path.name)


if __name__ == "__main__":
    plot_check(Path(sys.argv[1]))
