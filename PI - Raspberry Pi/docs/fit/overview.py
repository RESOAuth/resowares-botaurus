"""Compose the Pi concept sheet from transparent KiCad renders. Requires Pillow and Arial."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
folder=Path(__file__).resolve().parents[1]
def fnt(size,bold=False):
 for p in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf','arialbd.ttf','DejaVuSans-Bold.ttf') if bold else ('/System/Library/Fonts/Supplemental/Arial.ttf','arial.ttf','DejaVuSans.ttf')):
  try:return ImageFont.truetype(p,size)
  except OSError:continue
 raise RuntimeError('Install Arial or DejaVu Sans')
def part(k):
 im=Image.open(folder/(k+'.png')).convert('RGBA')
 alpha=im.getchannel('A').point(lambda c: 255 if c>=248 else 0)
 im.putalpha(alpha)
 return im.crop(alpha.getbbox())
def add(im,x,y,w,h):
 a=im.copy()
 a.thumbnail((w,h),Image.Resampling.LANCZOS)
 board.paste(a,(x+(w-a.width)//2,y+(h-a.height)//2),a)
def text(x,y,st,size=40,b=False,col='#162329'):
 d.text((x,y),st,font=fnt(size,b),fill=col,anchor='lm')
def line(x,y,x2):d.line((x,y,x2,y),fill='#d7dfe2',width=3)
ink='#1b5052'; grey='#465a62'
board=Image.new('RGB',(2840,1500),'white')
d=ImageDraw.Draw(board)
text(96,130,'RESOWares Botaurus-PI',88,True)
text(98,233,'NiceRF LoRa2021F33-2G4    /    Raspberry Pi 4 & 5    /    Prototype v0.1',43,False,grey)
line(96,318,2744)
add(part('mounted'),85,398,1610,1010)
text(1810,432,'Pi-specific components',62,True)
for i,(q,name,desc) in enumerate([('1 ×','CAT24C32WI-GT3','ID EEPROM  ·  SOIC-8'),('1 ×','TPS22919DCKR','5 V load switch  ·  SC70-6'),('2 ×','3.9 kΩ  ·  0603','ID bus pull-ups'),('1 ×','1 kΩ  ·  0603','EEPROM write protect'),('1 ×','100 µF  ·  1210','Switched 5 V supply'),('1 ×','2 × 20 GPIO socket','16 mm board spacing')]):
 y=553+i*150
 line(1810,y-58,2744)
 text(1810,y,q,43,False,grey);text(1938,y,name,47,True,ink);text(1938,y+65,desc,39,False,grey)
board.save(folder/'overview.png')
board.resize((1420,750),Image.Resampling.LANCZOS).save(folder/'preview.png')
