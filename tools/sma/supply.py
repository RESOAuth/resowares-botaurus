"""Pair the KiCad bare views with L1 copper. Run after make sma-previews."""
from io import BytesIO
from pathlib import Path
import re
import shutil
import sys

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
import sexpdata

from boardio import g
from copper import svg
from gallery import DIMS, INK, SOURCES, picture, typeface


def comparison(dest):
    # Crop in millimetres relative to the top left of each saved outline.
    views = [("XQ", 18.51), ("OL", 82.92)]
    width, height = 620, 1008
    w, h = 15.70, 25.525
    margin, gap = 28, 16
    sheet = Image.new("RGB", (2 * margin + width * 4 + gap * 3 + 24, height + 116), "white")
    text = ImageDraw.Draw(sheet)
    with sync_playwright() as pw:
        mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        browser = pw.chromium.launch(executable_path=str(mac) if mac.exists() else shutil.which("chromium"))
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
        for i, (key, y) in enumerate(views):
            left = margin + i * (2 * (width + gap) + 24)
            text.text((left + width + gap / 2, 48), "Botaurus-" + key,
                      font=typeface(1.85, True), anchor="mm", fill=INK)
            image = picture(key + "-bare")
            bw, bh = DIMS[key]
            sy = image.height / bh
            area = (0, round(y * sy), round(w * image.width / bw), round((y + h) * sy))
            bare = image.crop(area).resize((width, height), Image.Resampling.LANCZOS)
            sheet.paste(bare, (left, 89), bare)
            board = sexpdata.loads(SOURCES[key].read_text())
            ox, oy = g(g(board, "setup"), "aux_axis_origin")[1:3]
            frame = f'width="{width}" height="{height}" viewBox="{ox} {oy-bh+y} {w} {h}"'
            code = re.sub('viewBox="[^"]+"', frame, svg(board, key, 0), count=1)
            page.set_content("<style>body{margin:0}</style>" + code)
            copper = Image.open(BytesIO(page.screenshot())).resize((width, height), Image.Resampling.LANCZOS)
            sheet.paste(copper, (left + width + gap, 89))
        browser.close()
    sheet.save(dest)


if __name__ == "__main__":
    comparison(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("Radio-supply.png"))
