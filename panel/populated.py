"""Same-scale populated views from KiCad 10. Uses Pillow and sexpdata."""
import os
import subprocess
from pathlib import Path
import sexpdata as sx
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = ROOT / "build" / "populated"
CACHE.mkdir(parents=True, exist_ok=True)
BOARDS = {
    "XQ": ("XQ - XIAO and QT Py", 40, 69, "XIAO ESP32S3"),
    "OL": ("OL - Olimex ESP32-P4", 40, 138, "Olimex ESP32-P4 w/PoE"),
    "PI": ("PI - Raspberry Pi", 65, 56, "Raspberry Pi 5"),
}


def kids(obj, name):
    return [i for i in obj if isinstance(i, list) and str(i[0]) == name]


def render(key):
    project, w, h, _ = BOARDS[key[:2]]
    design = ROOT / project / "design"
    source, = design.glob("*.kicad_pcb")
    # Match the XQ black mask preview. Paste and mask appearance are display changes only.
    scene = sx.loads(source.read_text().replace('(color "Black")', '(color "#092229F9")'))
    edges = [e for k in ("gr_line", "gr_arc") for e in kids(scene,k)
             if kids(e,"layer")[0][1] == "Edge.Cuts"]
    pts = [kids(e, end)[0][1:] for e in edges for end in ("start","end")]
    assert [round(max(ax)-min(ax),3) for ax in zip(*pts)] == [w,h]
    for fp in kids(scene, "footprint"):
        for pad in kids(fp, "pad"):
            layers = kids(pad, "layers")[0]
            if "F.Paste" in layers:
                layers.remove("F.Paste")
        if any(sx.Symbol("dnp") in attr for attr in kids(fp, "attr")):
            for m in kids(fp, "model"):
                fp.remove(m)
        if key == "PI5" and kids(fp, "property")[0][2] == "H1":
            # Same mounting datum as the PI fit drawing.
            model = sx.loads('(model "pi" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))')
            model[1] = str(design.parent / "docs/fit/Pi-5-envelope.step")
            fp.append(model)
        for model in kids(fp, "model"):
            path = model[1].replace("$"+"{KIPRJMOD}",str(design))
            model[1] = os.path.expandvars(path)
            if "$" not in model[1] and not Path(model[1]).is_file():
                raise FileNotFoundError(model[1])
    model_board = CACHE / (key + ".kicad_pcb")
    model_board.write_text(sx.dumps(scene))
    target = CACHE / (key + ".png")
    width, height, zoom = {
        "XQ": (1728, 2840, .91), "OL": (1744, 5552, .88),
        "PI": (4624, 2440, .83), "PI5": (4624, 2440, .83)
    }[key]
    run = subprocess.run([
        "kicad-cli","pcb","render","--side","top","--background","transparent",
        "--quality","basic","--use-board-stackup-colors","--zoom",str(zoom),
        "-w",str(width),"-h",str(height),"--light-camera",".11","--light-top",".40",
        "--light-bottom",".40","--light-side",".28","-o",str(target),str(model_board)
    ], capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr[-1800:])
    print(key, target, flush=True)


def crop(key):
    with Image.open(CACHE / (key + ".png")) as src:
        image = src.convert("RGBA")
    bounds = image.getchannel("A").point(lambda v: 255 if v >= 180 else 0).getbbox()
    print(key, image.size, bounds, flush=True)
    assert min(bounds[0],bounds[1],image.width-bounds[2],image.height-bounds[3]) > 3
    return image.crop(bounds)


# Use board width for the projection scale. The host and connectors can extend
# beyond the outline. The HAT and mounted views use identical camera settings.
INK, TEAL, TEXT = "#112f39", "#07695e", "#415e66"


def font(size, bold):
    for name in (("Arial Bold.ttf", "DejaVuSans-Bold.ttf") if bold else
                 ("Arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def compose(mounted):
    keys = ("XQ", "OL", "PI5" if mounted else "PI")
    images = [crop(k) for k in keys]
    # Locate the PCB from the bottom edge so that the USB overhang is excluded.
    if mounted:
        xq = images[0]
        factor = xq.width/40
        y0 = xq.height-69*factor
        detail = xq.crop((0, round(y0+6.35*factor),
                          xq.width, round(y0+34.29*factor)))
        detail.save(HERE / "XQ-detail.png")
    px_per_mm = 30
    spans = [im.width/BOARDS[k[:2]][1] for im, k in zip(images, keys)]
    if mounted:
        spans[-1] = crop("PI").width/65
    assert abs(crop("PI").height/spans[-1] - 56) < .10
    items = []
    for im, scale in zip(images, spans):
        size = [round(d*px_per_mm/scale) for d in im.size]
        items.append(im.resize(size, Image.Resampling.LANCZOS))
    # Keep each caption with its own assembly, centred on the complete stack.
    margin, gutter = 330, 525
    width = sum(p.width for p in items)+2*(margin+gutter)
    height = max(p.height for p in items) + 1490
    page = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(page)

    def text(x,y,caption,sz,colour=INK,bold=False,anchor="mm"):
        draw.text((x,y),caption,font=font(sz,bold),fill=colour,anchor=anchor)

    text(margin,255,"RESOWares Botaurus",175,INK,True,"lm")
    draw.line((margin,467,width-margin,467), fill="#b6cccb", width=6)
    left = margin
    for k, im in zip(keys, items):
        code = k[:2]
        _, w, h, host = BOARDS[code]
        if k == "PI":
            host = "Raspberry Pi 4 / 5"
        top = round(684+(max(p.height for p in items)-im.height)/2)
        mid = left + im.width//2
        page.paste(im, (left,top), im)
        base = top + im.height
        text(mid, base+182, "Botaurus-"+code, 127, TEAL, True)
        text(mid, base+358, host, 102)
        text(mid, base+511, f"{w} × {h} mm", 94, TEXT)
        left += im.width+gutter
    name = "populated" if mounted else "populated-carriers"
    page.save(HERE / (name+".png"), dpi=(762,762))
    page.thumbnail((1720,1560),Image.Resampling.LANCZOS)
    page.save(HERE / (name+"-preview.png"))


if __name__ == "__main__":
    for code in ("XQ","OL","PI","PI5"):
        render(code)
    compose(True)
    compose(False)
