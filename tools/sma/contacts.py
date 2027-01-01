"""Rebuild the two radio comparisons after gallery.py has rendered the current boards."""

from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
from gallery import DIMS, INK, SOURCES, picture, typeface
from copper import at, g, kids, net, ref, sx, v

dest = Path(__file__).resolve().parent


def underside():
    base = "Radio-contacts"
    for k, p in SOURCES.items():
        b = sx.loads(p.read_text())
        f = next(f for f in kids(b, "footprint") if ref(f) == "U2")
        xx = {int(t[1]): round(19.5 - g(t, "at")[2], 5) for t in kids(f, "pad")}
        assert len(xx) == 18 and all(abs(xx[i] - xx[19 - i]) < 0.001 for i in range(1, 10))
        assert all(net(t) == "NC" for t in kids(f, "pad") if t[1] in ["9", "10"])

        def proj(r):
            a, b = g(r, "start")[1:3]
            c, d = g(r, "end")[1:3]
            return tuple(round(x, 4) for x in (19.5 - d, 10.5 - c, d - b, c - a))

        (area,) = [proj(r) for r in kids(f, "fp_rect") if v(r, "layer") == "F.Mask"]
        assert area == (6.08, 3.15, 15.0, 15.0)
        contacts = [
            proj(r) for r in kids(f, "fp_rect") if v(r, "layer") == "F.Fab" and proj(r)[2] <= 5.1
        ]
        if k == "XQ":
            pads0 = contacts
        assert sorted(contacts) == sorted(pads0)
    assert len(pads0) == 2

    # Rectangles from the dimensions on NiceRF's v1.3 underside drawings, in mm.
    sets = [
        ("LoRa2021F33-2G4", "2.4 GHz", "Sub-GHz", pads0),
        (
            "LoRa1121F33-2G4",
            "Sub-GHz",
            "2.4 GHz",
            [(15.36, 3.22, 5.50, 5.51), (8.44, 21 - 4.82 - 2.71, 4.09, 2.71)],
        ),
        (
            "LoRa1121F33-1G9",
            "Sub-GHz",
            "1.9 GHz",
            [(39 - 18.14 - 5.5, 9.72 - 6.42, 5.5, 6.42), (9.68, 21 - 3.68 - 5, 4, 5)],
        ),
    ]

    def rect(x, y, w, h, col, r=0, s=""):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}" rx="{r}" {s}/>'

    def text(x, y, label, size=16, col="#163542", weight="500", anchor="start"):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}" font-weight="{weight}" text-anchor="{anchor}">{label}</text>'

    W, H = 1290, 421
    s = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Arial,sans-serif">'
        + rect(0, 0, W, H, "white")
    )
    s += text(30, 38, "Botaurus   /   15 × 15 mm exposed ground", 26, weight=700) + text(
        1260, 37, "Underside views at the same scale", 18, "#506b79", anchor="end"
    )
    s += rect(30, 55, 1230, 1, "#bfd2db")
    for i, (title, h, l, pads) in enumerate(sets):
        left = 30 + 420 * i
        s += text(left + 195, 87, title, 21, weight=700, anchor="middle")
        s += f'<g transform="translate({left},102) scale(10)">' + rect(
            0, 0, 39, 21, "#122f3e", 0.34
        )
        for j, x in xx.items():
            high = j >= 10
            col = "#ffcc76" if j in (9, 10) else "#abd1dc"
            s += rect(x - 0.8, 0 if high else 19.2, 1.6, 1.8, col, 0.05)
            s += text(x, 1.37 if high else 20.57, j, 1.24, "#112d3a", 700, "middle")
        s += text(3.25, 3.82, h, 1.15, "#ffda91", 650, "middle") + text(
            3.25, 18.1, l, 1.15, "#ffda91", 650, "middle"
        )
        s += text(xx[18], 3.82, "IRQ", 1.35, "#c4dfeb", 500, "middle") + text(
            xx[1], 18.1, "VCC", 1.35, "#c4dfeb", 500, "middle"
        )
        for x, y, w, h in pads:
            assert x >= area[0] and x + w <= area[0] + area[2]
            s += rect(x, y, w, h, "#e4b450")
            assert y >= area[1] and y + h <= area[1] + area[3]

        s += rect(
            *area, "none", 0, 'stroke="#6cead1" stroke-width=".18" stroke-dasharray=".55 .28"'
        )
        s += "</g>"
        margin = min(
            min(x - area[0], y - area[1], area[0] + area[2] - x - w, area[1] + area[3] - y - h)
            for x, y, w, h in pads
        )

        s += text(
            left + 195,
            344,
            "Minimum margin   " + f"{margin:.2f} mm",
            18,
            "#00705d" if i == 0 else "#9e4b13",
            650,
            "middle",
        )
    s += rect(30, 364, 1230, 1, "#bfd2db")
    s += rect(30, 383, 22, 14, "#e4b450", 2) + text(61, 396, "Underside contacts", 17)
    s += rect(
        290, 383, 22, 14, "#122f3e", 2, 'stroke="#24a88d" stroke-width="2" stroke-dasharray="4 2"'
    ) + text(325, 396, "Ground opening on XQ, OL and PI", 17)
    s += (
        text(1260, 396, "Nominal fit with the module centred", 16, "#526c78", anchor="end")
        + "</svg>"
    )

    with sync_playwright() as pw:
        chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        br = pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None)
        for n in (3,):
            pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=n)
            pg.set_content("<style>body{margin:0}svg{display:block;width:100%}</style>" + s)
            pg.screenshot(path=str(dest / (base + ".png")))
        br.close()


def boards():
    z = 34
    im = Image.new("RGB", (z * 81, z * 41), "white")
    pen = ImageDraw.Draw(im)
    ft = typeface(2.65, True)

    for i, k in enumerate(["XQ", "OL", "PI"]):
        b = sx.loads(SOURCES[k].read_text())
        u = next(f for f in kids(b, "footprint") if ref(f) == "U2")
        x0, y1 = g(g(b, "setup"), "aux_axis_origin")[1:3]
        x, y, angle = at(u)
        w, h = DIMS[k]
        board = picture(k + "-bare")
        cx, cy = x - x0, y - (y1 - h)
        assert angle == (-90 if k == "PI" else 0)
        if k == "PI":
            board = board.transpose(Image.Transpose.ROTATE_90)
            cx, cy = cy, w - cx
            w, h = h, w

        def crop(width, height):
            a, b = (cx - width / 2) * board.width / w, (cy - height / 2) * board.height / h
            return board.resize(
                (z * width, z * height),
                Image.Resampling.LANCZOS,
                box=(a, b, a + width * board.width / w, b + height * board.height / h),
            )

        view = crop(25, 35)
        left = z * (1 + 27 * i)
        im.paste(view, (left, z * 5), view)
        pen.text((left + 12.5 * z, z * 2.6), "Botaurus-" + k, fill=INK, font=ft, anchor="mm")
    base = "Radio-windows"
    im.save(dest / (base + ".png"))


if __name__ == "__main__":
    underside()
    boards()
