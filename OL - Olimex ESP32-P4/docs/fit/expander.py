"""Pair the OL KiCad top view with the corresponding X2 plot data in Copper.html."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageDraw, ImageFont

docs = Path(__file__).resolve().parents[1]
data = (docs/"routing/Copper.html").read_text().split("const geo=")[1].split(";\n")[0]
geo = json.loads(data)
# Ethernet at the top. XY in mm relative to the top left of the carrier.
left, up, w, h = 0, 72.7, 14.4, 13.8
top = Image.open(Path(sys.argv[1])).convert("RGBA")
# Register the zoomed render to J4.1 and the straight left edge. KiCad
# can round the actual output dimensions to match its render tile size.
edge = top.getchannel("A").point(lambda a: 255 if a >= 185 else 0).getbbox()[0]
def gold(x,y):
    r,g,b,a = top.getpixel((x,y))
    return r>175 and g>140 and b<100 and a>200
def center(points):
    return (min(points) + max(points) + 1)/2
width = top.width
x0 = center([x for x in range(int(width*.37), int(width*.54)) if gold(x,round(width*.60))])
y0 = center([y for y in range(int(width*.52), int(width*.69)) if gold(round(x0),y)])
scale = (x0-edge)/6.03
y = round(y0-(81.99-up)*scale)
assert y>=0 and y+round(h*scale)<=top.height
crop = top.crop((edge,y,edge+round(w*scale),y+round(h*scale)))
ink = "#152e3c"
bg = "#132332"
legend = {"3V3":"#bd9bff", "GND":"#55b2b8", "SDA":"#89dc62", "SCL":"#70b1ff",
          "EXP_RST":"#ffac79", "CE":"#ffce52", "RESET":"#ff88ae", "P2":"#66f1df", "P3":"#f0bafa"}
def font(size, bold=False):
    for name in (("Arial Bold.ttf","DejaVuSans-Bold.ttf") if bold else ("Arial.ttf","DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

k = 180
cu = Image.new("RGB",(round(w*k),round(h*k)),bg)
d = ImageDraw.Draw(cu)
def xy(x,y):
    return (round((x-left)*k), round((y-up)*k))
def rect(x,y,width,height):
    return [xy(x-width/2,y-height/2),xy(x+width/2,y+height/2)]
def disc(x,y,diam,color):
    d.ellipse(rect(x,y,diam,diam),fill=color)
for index in (3,0):
    for signal,x,y,x1,y1,width in geo["layers"][index]["lines"]:
        if signal not in legend:
            continue
        color = legend[signal]
        if index==3:
            d.line([xy(x,y),xy(x1,y1)],fill="#ac5578",width=round(k*width))
            disc(x,y,width,"#ac5578")
            continue
        d.line([xy(x,y),xy(x1,y1)],fill=color,width=round(k*width))
        disc(x,y,width,color)
        disc(x1,y1,width,color)
for signal,ref,x,y,width,height,r in geo["layers"][0]["pads"]:
    if not 0 <= x <= w or not up <= y <= up+h:
        continue
    d.rounded_rectangle(rect(x,y,width,height),radius=round(k*r),fill=legend.get(signal,"#778998"))
    if ref.startswith("U3."):
        d.text(xy(x,y),ref[3:],font=font(40,True),fill=bg,anchor="mm")
for n,x,y,dia in geo["via"]:
    disc(x,y,dia,legend.get(n,"#8198a7"))
    disc(x,y,.30,bg)
for x,y,dia in geo["holes"]:
    disc(x,y,dia,bg)
for txt,x,y in [("C3",3.255,73.33),("R2",9.35,73.33),("R3",9.35,81.38),("P2",4.25,81.99),
                ("P3",4.25,84.53),("U3",6.03,77.06),("L4",12.63,82.7)]:
    d.text(xy(x,y),txt,anchor="mm",font=font(64,True),fill="#e7f3fa")
size = round(w*60),round(h*60)
out = Image.new("RGB",(1908,1310),"white")
out.paste(crop.resize(size, Image.Resampling.LANCZOS),(60,181),crop.resize(size,Image.Resampling.LANCZOS))
out.paste(cu.resize(size, Image.Resampling.LANCZOS),(984,181))
p = ImageDraw.Draw(out)
p.text((60,36),"RESOWares Botaurus-OL",font=font(53,True),fill=ink)
p.text((1848,69),"TCA9537DGSR    /    0x49",font=font(32,True),fill="#006e67",anchor="rm")
p.text((60,116),"Front assembly",font=font(33,True),fill=ink)
p.text((984,116),"Front copper and RESET on L4",font=font(33,True),fill=ink)
for i,(n,c) in enumerate(legend.items()):
    x=60+i*198
    p.rounded_rectangle((x,1051,x+35,1086),5,c)
    p.text((x+47,1069),n,font=font(27,True),anchor="lm",fill=ink)
p.line([(60,1130),(1848,1130)],fill="#bbd1cf",width=2)
p.text((60,1164),"P0 controls CE. P1 controls RESET. J4 brings P2 and P3 to breadboard holes A33 and A34.",font=font(34),fill=ink)
p.text((60,1228),"Pin 7 is unused. The darker RESET trace runs on the rear. Copper pours are hidden.",font=font(30),fill="#3d5867")
out.save(docs/"expander.png")
