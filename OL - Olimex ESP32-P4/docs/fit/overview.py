"""Assemble the three KiCad views at a common scale. Requires Pillow."""
from pathlib import Path
from PIL import Image
docs=Path(__file__).resolve().parents[1]
images=[]
for view,height in [('assembly',144.92),('rear',144.92),('breadboard',168)]:
 src=Image.open(docs/(view+'.png')).convert('RGBA')
 src.putalpha(src.getchannel("A").point(lambda x: 0 if x<144 else min(255,round((x-144)*255/111))))
 img=src.crop(src.getchannel('A').point(lambda x:255 if x>140 else 0).getbbox())
 images.append(img.resize((round(16*height*img.width/img.height),round(16*height)),Image.Resampling.LANCZOS))
gap=158
page=Image.new('RGB',(sum(im.width for im in images)+gap*4,max(im.height for im in images)+gap*2),'white')
x=gap
for im in images:
 page.paste(im,(x,(page.height-im.height)//2),im)
 x+=im.width+gap
page.save(docs/'overview.png')
page.thumbnail((1160,1000),Image.Resampling.LANCZOS)
page.save(docs/'summary.png')

# Show both legends with the USB-C port and the radio at the same heights.
from PIL import ImageDraw, ImageFont
sides = []
for view in ("assembly", "rear"):
    im = Image.open(docs / (view+".png")).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda a: 255 if a >= 185 else 0).getbbox())
    scale = im.width / 40
    origin = im.height - 138 * scale
    sides.append(im.crop((0, round(origin+69*scale), im.width, round(origin+98*scale))))
width, height = sides[0].size
canvas = Image.new("RGB", (width*2+132, height+142), "white")
draw = ImageDraw.Draw(canvas)
for fontname in ("Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
    try:
        label_font = ImageFont.truetype(fontname, 36)
        break
    except OSError:
        label_font = ImageFont.load_default(size=36)
for i, label in enumerate(("Front", "Rear")):
    left = 44 + i*(width+44)
    draw.text((left, 49), label, font=label_font, fill="#112f39", anchor="lm")
    canvas.paste(sides[i], (left, 96), sides[i])
canvas.save(docs / "silkscreen.png")

# The name block and pin table occupy different sections of the two faces.
# Crop both to 38.1 mm at the same scale for a legible silkscreen proof.
height = round(38.1 * scale)
detail = Image.new("RGB", (width*2+132, height+142), "white")
draw = ImageDraw.Draw(detail)
for i, (view, offset) in enumerate((("assembly", 62.65), ("rear", 17.22))):
    src = Image.open(docs/(view+".png")).convert("RGBA")
    src = src.crop(src.getchannel("A").point(lambda a: 255 if a>=185 else 0).getbbox())
    top = round(src.height - (138-offset)*scale)
    piece = src.crop((0,top,width,top+height))
    left = 44 + i*(width+44)
    draw.text((left,49), ("Front", "Rear")[i], font=label_font, fill="#112f39", anchor="lm")
    detail.paste(piece,(left,96),piece)
detail.save(docs/"legends.png")
