"""Make README plates from the native KiCad views in build/previews after make review."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

BUILD = Path(__file__).resolve().parents[1] / "build"
IMAGES = BUILD / "previews"
INK, TEAL, SLATE, SOFT = "#102E39", "#00685F", "#3F5B62", "#F4F8F7"


def raster(pdf, stem, size):
    subprocess.run(["pdftoppm", "-singlefile", "-scale-to", str(size), "-png",
                    str(pdf), str(IMAGES / stem)], check=True)


class Plate:
    def __init__(self, path, w, h, title):
        self.path = path
        self.w, self.h = w, h
        c = self.c = Canvas(str(path), pagesize=(w, h))
        c.setTitle("RESOWares Botaurus-XQ v0.1 | " + title)
        c.setFillColor(HexColor(SOFT))
        c.rect(0, 0, w, h, stroke=0, fill=1)
        self.label(30, 44, "RESOWares Botaurus-XQ", 27, INK)
        self.label(379, 43, "v0.1", 15, TEAL)
        self.label(w-30, 43, title, 17, SLATE, "right")
        c.setLineWidth(1.5)
        c.setStrokeColor(HexColor(TEAL))
        c.line(30, h-65, w-30, h-65)

    def label(self, x, y, s, size, color=INK, align="left", font="Helvetica-Bold"):
        c = self.c
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        {"left": c.drawString, "center": c.drawCentredString,
         "right": c.drawRightString}[align](x, self.h-y, s)

    def view(self, name, x, y, w, h, cx, cy, span):
        c = self.c
        image = str(IMAGES / (name + ".png"))
        iw, ih = ImageReader(image).getSize()
        scale = w / span
        c.saveState()
        frame = c.beginPath()
        frame.roundRect(x, self.h-y-h, w, h, 8)
        c.clipPath(frame, stroke=0, fill=0)
        c.drawImage(image, x+w/2-(iw/2+cx)*scale, self.h-y-h/2-(ih/2-cy)*scale,
                    iw*scale, ih*scale, mask="auto")
        c.restoreState()

    def finish(self):
        self.c.save()
        raster(self.path, self.path.stem, 1880)


def bare_pair(tmp):
    p = Plate(tmp/"bare-pcb.pdf", 960, 908, "Bare PCB    /    40 × 69 mm")
    for cx, side, image in [(250, "Front", "bare-modules"), (710, "Rear", "bare-headers")]:
        p.label(cx, 106, side, 21, TEAL, "center")
        p.view(image, cx-220, 121, 440, 762, -12, -13, 1060)
    p.c.save()
    raster(p.path, "bare-pcb", 2320)


def model_sheet():
    """Four registered orthographic views. Keep the USB overhang in frame."""
    from PIL import Image, ImageFont, ImageDraw
    def face(size, heavy=False):
        names = ["Arial Bold", "DejaVuSans-Bold"] if heavy else ["Arial", "DejaVuSans"]
        for family in names:
            try:
                return ImageFont.truetype(family + ".ttf", size)
            except OSError:
                continue
        return ImageFont.load_default(size=size)
    w, gap, edge, top = 1032, 112, 96, 312
    width = 4*w + 3*gap + 2*edge
    page = Image.new("RGB", (width, top+1779+edge), "white")
    draw = ImageDraw.Draw(page)
    draw.text((edge, 98), "RESOWares Botaurus-XQ", font=face(91, True), fill=INK, anchor="lm")
    draw.text((width-edge, 98), "v0.1    /    40 × 69 mm    /    4 layers",
              font=face(63), fill=SLATE, anchor="rm")
    draw.line((edge, 179, width-edge, 179), fill="#c3d3d4", width=4)
    for i, (key, title) in enumerate([("bare-modules", "Front"), ("bare-headers", "Rear"),
                                        ("modules", "XIAO ESP32S3"), ("qtpy", "QT Py ESP32-S3")]):
        im = Image.open(IMAGES / (key+".png")).convert("RGBA")
        bbox = im.getchannel("A").point(lambda v: 255 if v>150 else 0).getbbox()
        part = im.crop(bbox)
        x = edge + (w+gap)*i
        y = top+1779-part.height+43
        if abs(part.width-w)>4 or abs(part.height-1800)>65:
            raise ValueError(f"Check the native KiCad crop for {key}")
        page.paste(part, (x, y), part)
        draw.text((x+w/2, 252), title, font=face(64, True), fill=TEAL, anchor="mm")
    page.save(IMAGES/"Botaurus-XQ.png")


def plates(tmp):
    model_sheet()
    bare_pair(tmp)
    p = Plate(tmp/"components.pdf", 932, 505, "Front silkscreen")
    p.label(30, 107, "I²C pull-ups and expander", 20, TEAL)
    p.label(570, 107, "Radio supply", 20, TEAL)
    p.view("modules",30,128,512,303,-58,-260,373)
    p.view("modules",570,128,332,303,-419,-113,202)
    p.label(30,464,"R2–R4   /   4.7 kΩ",16,INK)
    p.label(220,464,"R5   /   100 kΩ",16,INK)
    p.label(385,464,"C3   /   0.1 µF",16,INK)
    p.label(570,464,"C2   /   47 µF",16,INK)
    p.label(741,464,"C1   /   0.1 µF",16,INK)
    p.finish()

    p = Plate(tmp/"detail.pdf", 1032, 623, "Silkscreen    /    USB at the top")
    p.label(30, 106, "Front", 20, TEAL)
    p.view("modules", 30, 123, 474, 149, -12, -236, 1000)
    p.label(528, 106, "Rear", 20, TEAL)
    p.view("headers", 528, 123, 474, 149, -12, -229, 862)
    p.label(30, 321, "EXP    /    Pin 1", 20, TEAL)
    p.view("modules", 30, 339, 474, 211, -103, -266, 471)
    p.label(528, 321, "Radio control", 20, TEAL)
    p.view("headers", 528, 339, 474, 211, -12, 439, 516)
    p.label(30, 589, "R4 and R5 sit to the right of the expander.", 16, INK)
    p.label(528, 589, "EXP P0 controls CE. EXP P1 controls RESET.", 16, INK)
    p.finish()

    p = Plate(tmp/"rear-map.pdf", 1140, 620, "Rear silkscreen    /    USB at the top")
    p.label(30, 104, "MCU pads", 21)
    p.label(480, 103, "XIAO nearest each socket", 16, TEAL, "right")
    p.label(510, 104, "Radio headers and connections", 21)
    p.view("headers", 30, 122, 450, 316, 0, -653, 886)
    p.view("headers", 510, 122, 600, 468, 0, 243, 863)
    for i, (code, detail) in enumerate([
        ("-/-", "JP1 links MCU 5 V to VCC."),
        ("-R-", "R1 pulls NSS high through 100 kΩ."),
        ("", "Direct connection.")]):
        y = 482+46*i
        if code:
            p.label(62, y, code, 23, TEAL, "center", "Courier-Bold")
        else:
            p.c.setLineWidth(2.6)
            p.c.line(42, p.h-y+6, 82, p.h-y+6)
        p.label(110, y, detail, 18, INK, "left", "Helvetica")
    p.finish()

    p = Plate(tmp/"compare.pdf", 1032, 676, "40 × 69 mm    /    M3 on 33 × 62 mm centres")
    for x, name, title, caption in [
        (190, "modules", "Seeed XIAO ESP32S3", "GPIO     SDA 5   /   SCL 6   /   NSS 2"),
        (516, "qtpy", "Adafruit QT Py ESP32-S3", "GPIO     SDA 7   /   SCL 6   /   NSS 17"),
        (842, "headers", "Rear of carrier", "MCU and expander to radio pin map")]:
        p.label(x, 104, title, 18, TEAL, "center")
        p.view(name, x-157, 115, 314, 497, 0, -23, 1200)
        p.label(x, 639, caption, 14, INK, "center")
    p.finish()

    p = Plate(tmp/"pullups.pdf", 1032, 539, "TCA9537 and SMD pull-ups")
    for x, name, title, cx, cy, span, desc, detail in [
        (184, "expander", "R1   /   NSS", -356, -708, 380, "100 kΩ above Qwiic", "33 µA when NSS is low"),
        (516, "expander", "EXP   /   0x49", -59, -257, 392, "P0 controls CE, P1 controls RESET", "R4 and R5 bias the reset inputs"),
        (848, "headers", "Rear   /   Breakouts", 0, -594, 1080, "P2 and P3 extend the MCU rows", "Each outer strip has eight pins")]:
        p.label(x, 107, title, 18, TEAL, "center")
        p.view(name, x-150, 128, 300, 288, cx, cy, span)
        p.label(x, 454, desc, 16, INK, "center")
        p.label(x, 481, detail, 15, SLATE, "center", "Helvetica")
    p.finish()


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        plates(Path(work))
    raster(BUILD/"assembly"/"Power.pdf", "power", 1250)
