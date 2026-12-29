from pathlib import Path
import csv,sys
from html import escape
import pymupdf as mu
path=Path(sys.argv[1])
data=list(csv.DictReader((path/'assembly/pinout.csv').open()))
D={k['Breadboard']:k for k in data}
svg=['<svg viewBox="0 0 1030 1640" width="1030" height="1640" xmlns="http://www.w3.org/2000/svg">']
ink='#163047';faded='#526879';teal='#007567';red='#aa3a27';violet='#604399'
def rect(x,y,w,h,c,r=0):
 svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
def txt(x,y,s,size=20,col=ink,b=False,anchor='start'):
 svg.append(f'<text x="{x}" y="{y}" font-family="Helvetica" font-size="{size}" font-weight="{"bold" if b else "normal"}" text-anchor="{anchor}" fill="{col}">{escape(s)}</text>')
def desc(k):
 t=D[k];a=t['Carrier']
 if int(k[1:])>24:
  if a in ('P2','P3'):return 'TCA9537   '+a,violet
  if a=='RF_5V':return 'RF 5V',red
  return a,ink if a=='GND' else teal
 m=t['Module'].split('  ')[1].split(' / ')[0]
 m={'+3.3V':'3V3','+5V':'P4 5V','USB1P1_1N':'USB1 N','USB1P1_1P':'USB1 P','USB_DN':'USB D−','USB_DP':'USB D+','ESP_EN':'EN'}.get(m,m)
 if m in ['3V3','P4 5V']:return m,red
 if m=='GND' or a=='Pass through':
  d={'GPIO23':'ETH','GPIO2':'LED','GPIO3':'SD detect','GPIO4':'UEXT SCK','GPIO5':'UEXT CS','GPIO53':'UEXT MOSI','GPIO54':'UEXT MISO'}.get(m)
  return m+('   '+d if d else ''),ink
 return m+'   '+a,violet if a in ('SDA','SCL') else teal
rect(0,0,1030,1640,'white')
txt(48,67,'RESOWares Botaurus-OL',42,ink,True)
txt(50,109,'Olimex ESP32-P4   /   v0.1   /   Breadboard pinout',26,teal,True)
txt(49,148,'Top view with Ethernet at the top. Use a 63-row board with a centre channel.',22,faded)
rect(48,176,935,2,ink)
for start,stop,origin,heading,left,right in [(5,24,270,'DevKit     EXT1 and EXT2','B','J'),(33,34,989,'Expander     J4','A',None),(42,49,1149,'NiceRF     J1 and J2','A','J')]:
 txt(48,origin-45,heading,24,ink,True)
 for i,ch in enumerate('ABCDEFGHIJ'):
  x=350+30*i+(60 if i>=5 else 0)
  txt(x,origin-20,ch,17,faded,True,'middle')
 for row in range(start,stop+1):
  y=origin+30*(row-start)
  if (row-start)%2==0:rect(46,y-13,939,30,'#f2f6f8')
  for aa,x in [(left,59),(right,714)]:
   if aa is None:continue
   t,c=desc(aa+str(row));txt(x,y+9,t,19,c,c!=ink)
  txt(297,y+9,str(row),18,faded,False,'middle')
  for i,ch in enumerate('ABCDEFGHIJ'):
   x=350+30*i+(60 if i>=5 else 0)
   selected=ch in (left,right)
   color=desc(ch+str(row))[1] if selected else '#c9d4da'
   if selected:rect(x-10,y-8,20,20,color,4);rect(x-3,y-1,6,6,'white',1)
   else:rect(x-4.5,y-2.5,9,9,color,1)
rect(48,1428,935,2,ink)
txt(48,1471,'U3 at 0x49 controls CE on P0 and RESET on P1. J4 provides two spare ports.',21,ink,True)
txt(48,1507,'GPIO17 and GPIO19 are free. Leave USB contacts unwired on the breadboard.',20,faded)
txt(48,1543,'Use the radio’s coax sockets. U2 pads 9 and 10 are isolated from the headers.',20,faded)
txt(48,1579,'JP1 joins both 5 V rails. Cut it and verify isolation before applying a second supply.',20,faded)
svg.append('</svg>')
file=path/'docs/pinout.svg';file.write_text('\n'.join(svg))
with mu.open(file) as m:m[0].get_pixmap(matrix=mu.Matrix(2,2)).save(file.with_suffix('.png'))
