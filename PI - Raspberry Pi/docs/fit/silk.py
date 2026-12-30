"""Combine front and rear views at matching scale. Run render.py first."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parents[1]


def cut(name):
    a = Image.open(out / (name + ".png")).convert("RGBA")
    return a.crop(a.getchannel("A").point(lambda x: 255 if x >= 178 else 0).getbbox())


def font(n, bold=True):
    for f in ("Arial Bold.ttf", "DejaVuSans-Bold.ttf") if bold else ("Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans")


for name, top, back, head in [
    ("legends", "bare", "bare-rear", "Bare PCB"),
    ("assembled", "front", "rear", "Populated PCB"),
]:
    a, b = cut(top), cut(back)
    w, h = b.size
    margin = round(w * 0.05)
    W = 2 * w + 3 * margin
    im = Image.new("RGB", (W, h + 2 * margin + 330), "white")
    d = ImageDraw.Draw(im)
    ink = "#112f39"
    green = "#086960"
    d.text((margin, 124), "RESOWares Botaurus-PI", font=font(87), anchor="lm", fill=ink)
    d.text((W - margin, 127), head, font=font(69), anchor="rm", fill=green)
    d.line((margin, 234, W - margin, 234), fill="#c7d4d8", width=4)
    for i, (board, title) in enumerate(((a, "Front"), (b, "Rear"))):
        x = margin + i * (w + margin)
        d.text((x + w // 2, 333), title, font=font(59, False), anchor="mm", fill=ink)
        im.paste(board, (x + (w - board.width) // 2, margin + 330 + (h - board.height) // 2), board)
    im.save(out / (name + ".png"))
    im.thumbnail((1640, 1100), Image.Resampling.LANCZOS)
    im.save(out / (name + "-preview.png"))

# Register both detail crops to the board outline, not the socket body.
bare = cut("bare")
a, b = bare, cut("front")
w, h = bare.size
assert abs(w / h - 65 / 56) < 0.002 and abs(b.height - h) < 3
crop = (round(47.74 * w / 65), 0, w, round(40.0 * h / 56))
cw, ch = crop[2] - crop[0], crop[3] - crop[1]
pair = Image.new("RGB", (2 * cw + 144, ch + 170), "white")
d = ImageDraw.Draw(pair)
d.text((48, 52), "Botaurus-PI", font=font(36), fill="#112f39", anchor="lm")
d.text((pair.width - 48, 52), "ID EEPROM and Qwiic", font=font(31), fill="#086960", anchor="rm")
d.line((48, 101, pair.width - 48, 101), fill="#bccbd3", width=2)
for i, view in enumerate([a, b]):
    piece = view.crop(crop)
    pair.paste(piece, (48 + i * (cw + 48), 127), piece)
pair.save(out / "id-detail.png")
