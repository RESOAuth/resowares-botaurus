"""Check physical pin placement against the external Olimex Rev F PCB. Inputs are read-only.
    python3 verify_p4.py [carrier.kicad_pcb] [ESP32-P4-DevKit_Rev_F.kicad_pcb]
    pip install sexpdata shapely
"""
from pathlib import Path
from collections import Counter
import sys,math,csv,hashlib,re
import sexpdata as sp
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union
def kids(d,k):return [x for x in d if isinstance(x,list) and x and str(x[0])==k]
def get(d,k):return kids(d,k)[0]
def value(d,k):return get(d,k)[1]
def board(p):return sp.loads(p.read_text())
def point(f,p):
 x,y,*a=get(f,'at')[1:]
 t=math.radians(a[0] if a else 0)
 dx,dy=get(p,'at')[1:3];return (round(x+dx*math.cos(t)+dy*math.sin(t),5),round(y-dx*math.sin(t)+dy*math.cos(t),5))
def pads(f):return {p[1]:p for p in kids(f,'pad')}
def main():
 target,source=map(Path,sys.argv[1:3])
 board1=board(target);oem=board(source); inline=target.stem.endswith(('-OL', '-P4-Inline'))
 proj=target.parent.parent
 f={next(p[2] for p in kids(e,'property') if p[1]=='Reference'):e for e in kids(board1,'footprint')}
 o={get(e,'fp_text')[2]:e for e in kids(oem,'footprint')}
 u=f['U1'];x,y=get(u,'at')[1:3]
 net=lambda r,n:value(pads(f[r])[str(n)],'net').lstrip('/')
 def near(a,b):assert math.dist(a,b)<.0001,(a,b)
 for label in ['R22','R23']:
  assert '2.2k' in kids(o[label],'fp_text')[1][2]
  assert get(pads(o[label])['1'],'net')[2]=='+3.3V'
 def listed(n):return get(pads(o['EXT1'])[str(n)],'net')[2]
 assert get(pads(o['R22'])['2'],'net')[2]==listed(9) and get(pads(o['R23'])['2'],'net')[2]==listed(8)
 assert len(pads(f['U1']))==40
 oemnets=Counter(get(p,'net')[2] for ft in o.values() for p in kids(ft,'pad') if kids(p,'net'))
 rows=[];drill=[];seen=set()
 def add(ref,key,hole,netname,role):
  px,py=point(f[ref],pads(f[ref])[key])
  if inline:
   col,row=hole[0],int(hole[1:]);assert 1<=row<=63
   near((px-x,py-y),(-15.24+{'A':0,'B':1,'J':11}[col]*2.54,-25.13+(row-5)*2.54))
   spring=(row,col in 'ABCDE');assert spring not in seen
   seen.add(spring)
  rows.append([hole,ref+'.'+key,netname,role,round(px-x+(21.27 if inline else 55),4),round(py-y+36,4)])
 for name,prefix,col in [('EXT1','A','B'),('EXT2','B','J')]:
  for n,p in pads(o[name]).items():
   ox,oy=point(o[name],p)
   near(point(u,pads(u)[prefix+n]),(ox-150+x,oy-86+y))
   signal=get(p,'net')[2].lstrip('/').replace(chr(92),' / ')
   mark=net('U1',prefix+n);mark='Pass through' if inline and mark.startswith('unconnected-') else ('Unused' if mark.startswith('unconnected-') else mark)
   add('U1',prefix+n,(col+str(25-int(n))) if inline else '',name+'.'+n+'  '+signal,mark)
 for n in range(1,5):
  ox,oy=point(o['MH'+str(n)],get(o['MH'+str(n)],'pad'))
  assert any(math.dist(point(h,get(h,'pad')),(x+ox-150,y+oy-86))<.0001 for r,h in f.items() if r.startswith('H'))
 for io,pn,en in [(9,12,'SCK'),(11,13,'NSS'),(12,14,'BUSY'),(14,15,'MOSI'),(15,16,'MISO'),(18,18,'IRQ')]:
  assert listed(io+1)=='/GPIO'+str(io) and oemnets[listed(io+1)]==2
  assert net('U2',pn)==en
  assert net('U1','A'+str(io+1))==en
 assert 'Q1' not in f and get(f['U3'],'property')[2]=='U3'
 assert next(k[2] for k in kids(f['U3'],'property') if k[1]=='Value')=='TCA9537DGS'
 assert f['U3'][1].endswith('VSSOP-10_DGS_3x3mm_P0.50mm')
 for io in (17,19):
  assert listed(io+1)=='/GPIO'+str(io) and oemnets[listed(io+1)]==2
  assert net('U1','A'+str(io+1)).startswith('unconnected-')
 for i,n in enumerate(('CE','RESET','P2','P3','GND','EXP_RST',None,'SCL','SDA','3V3'),1):
  if n:assert net('U3',i)==n
  else:assert net('U3',i).startswith('unconnected-')
 assert net('U2',5)=='CE' and net('U2',17)=='RESET'
 for ref,num,dest in [('R1','100k','NSS'),('R2','4.7k','EXP_RST'),('R3','100k','RESET'),('C5','100 nF','GND')]:
  assert net(ref,1)=='3V3' and net(ref,2)==dest
  assert next(t[2] for t in kids(f[ref],'property') if t[1]=='Value')==num
 assert {r for r in f if re.fullmatch('R[0-9]+',r)}=={'R1','R2','R3'}
 assert {r for r,t in f.items() if 'dnp' in str(kids(t,'attr'))} == {'C1','C2'}
 assert set(pads(f['U2']))=={str(i) for i in range(1,19)}
 # Keep each antenna on a single isolated land, including when mounted on a breadboard.
 for n in (9,10):
  ant=net('U2',n)
  assert ant.startswith('unconnected-(U2-ANT') and ant.endswith('Pad'+str(n)+')')
  assert sum(net(r,j)==ant for r in f for j,p in pads(f[r]).items() if kids(p,'net'))==1
  assert not any(value(t,'net').lstrip('/')==ant for k in ('segment','via','arc','zone') for t in kids(board1,k) if kids(t,'net'))
 assert all('F.Paste' in get(p,'layers') for p in pads(f['U2']).values())
 assert net('U1','B1')==net('JP1',1)=='P4_5V'
 assert net('JP2',1)=='3V3' and net('JP2',2)=='RF_VCC'
 assert net('JP1',2)==net('U2',1)==net('J1',1)==net('C1',1)==net('C2',1)==net('C3',1)==net('C4',1)=='RF_VCC'
 assert net('U1','A1')==net('R1',1)==net('J3',2)=='3V3'
 for i,k in [(3,'SDA'),(4,'SCL')]:assert net('J3',i)==net('U1','A'+str(i+5))==k
 assert net('J3',1)=='GND' and net('R1',2)=='NSS'
 assert net('U1','A2')==net('U2',2)=='GND'
 # Check the rear legend against the verified pad nets in physical row order.
 if inline:
  def legend_row(yrow):
   cells=sorted((value(t,'at'),t[1]) for t in kids(board1,'gr_text')
                if value(t,'layer')=='B.SilkS' and 134<value(t,'at')<149 and get(t,'at')[2]==yrow)
   return [text for _,text in reversed(cells)]
  linked={(value(k,'start'),value(k,'end'),get(k,'start')[2]) for k in kids(board1,'gr_line')
          if value(k,'layer')=='B.SilkS' and get(k,'start')[2]==get(k,'end')[2]}
  assert legend_row(50.95)==['MCU','FUNC']
  assert legend_row(72.758007)==['EXP TCA9537 0x49']
  assert legend_row(74.5)==['*FOR I²C Qwiic AND EXP']
  assert legend_row(53.51)==['5V','JP1','VCC'] and legend_row(55.03)==['3V3','JP2']
  wires={(tuple(get(k,'start')[1:]),tuple(get(k,'end')[1:])) for k in kids(board1,'gr_line')
         if value(k,'layer')=='B.SilkS' and 139<=value(k,'start')<=144 and 53<=get(k,'start')[2]<=56}
  assert wires=={((143.51,53.51),(142.64,53.51)),((143.51,55.03),(142.64,55.03)),
                 ((139.98,53.51),(138.31,53.51)),((139.98,55.03),(139.145,55.03)),
                 ((139.145,53.51),(139.145,55.03))}
  # Starred rows connect to Qwiic and the expander. Only the host has I2C pull-ups.
  for row,pad in enumerate((18,13,14,12,16,15,None,None,5,17),start=2):
   yrow=round(53.51+1.52*row,2)
   host,*markers,radio=legend_row(yrow)
   if host.startswith('EXP P'):
    source_net=net('U3',int(host[-1])+1)
   else:source_net=net('U1','A'+str(int(host)+1))
   if pad is None:
    gpio,signal,qwiic,expander=[('7','SDA',3,9),('8','SCL',4,8)][row-8]
    assert (host,radio)==(gpio,signal+'*')
    assert source_net==net('J3',qwiic)==net('U3',expander)==signal
   else:assert source_net==net('U2',pad)==radio
   if pad==13:
    assert markers==['R'] and (143.51,141.76,yrow) in linked and (140.06,138.31,yrow) in linked
   else:
    assert not markers and (143.51,138.31,yrow) in linked
  # I2C functions sit on the outer side of the rear header, opposite the GPIO numbers.
  rear={(get(t,'at')[1],get(t,'at')[2]):t[1] for t in kids(board1,'gr_text') if value(t,'layer')=='B.SilkS'}
  for gpio in (7,8):
   key='A'+str(gpio+1)
   px,py=point(u,pads(u)[key])
   assert rear[round(px-1.59,2),py]==net('U1',key)
   assert rear[round(px+1.59,2),py]==str(gpio)
  for r,col in [('J1','A'),('J2','J')]:
   assert set(pads(f[r]))=={str(i) for i in range(1,9)}
   for i in range(1,9):
    q=19-i if r=='J2' else i;signal=net('U2',q)
    assert net(r,i)==signal
    add(r,str(i),col+str(41+i),'Radio pad '+str(q),signal)
  for i in (1,2):
   name='P'+str(i+1)
   assert net('J4',i)==name
   add('J4',str(i),'A'+str(32+i),'TCA9537.'+name,name)
  assert len(seen)==58
  rows.sort(key=lambda r:(int(r[0][1:]),r[0][0]))
 with (proj/'assembly/pinout.csv').open('w',newline='') as fp:
  w=csv.writer(fp,lineterminator="\n");w.writerow(['Breadboard','Contact','Module','Carrier','X mm','Y mm']);w.writerows(rows)
 print('File',target.name)
 print('SHA256',hashlib.sha256(target.read_bytes()).hexdigest())
 print('Reference',source.name)
 print('SHA256',hashlib.sha256(source.read_bytes()).hexdigest())
 print('Matched all 40 EXT1/EXT2 pad centres and four DevKit mounting centres to Rev F.')
 print('Six direct radio GPIOs on Rev F. GPIO17 and GPIO19 pass through only. Verified R22/R23 and J3 on GPIO7/8.')
 print('U3 TCA9537. Checked all ten pins, CE, RESET, R1–R3, C5, JP1, JP2 and J4.')
 if inline:
  print('Verified both VCC feeds, eight radio signals, the TCA9537 address and both starred I2C rows against GPIO7/8.')
  print('Confirmed 58 distinct contacts over 58 isolated spring groups. P4 B/J 5–24. J4 A33/A34. Radio A/J 42–49.')
  print('Verified all 16 direct radio pad taps and two isolated antenna lands at U2 pads 9 and 10.')
  assert net('U2',1)=='RF_VCC' and point(f['U2'],pads(f['U2'])['1'])[1] < point(f['U2'],pads(f['U2'])['9'])[1]
  assert point(f['U2'],pads(f['U2'])['1'])[0]<x
  rf_edge=round(get(f['U2'],'at')[2]-y+36-19.5,3)
  assert rf_edge==94.75
  print('Radio orientation checked. VCC upper left and antenna sockets towards far end.')
  print(f'Geometry in mm. RF edge {rf_edge}, USB face 72.75, gap {rf_edge-72.75:.2f}. A 19.5 mm housing leaves {rf_edge-92.25:.2f}.')
  for p in ['3','4']:
   px,py=point(f['J3'],pads(f['J3'])[p])
   assert px<x-15 and abs(py-y-4)<2
  print('J3 SDA and SCL pad centres are outside the DevKit left edge and within 2 mm longitudinally of the GPIO7/8 pair midpoint.')
 vias=kids(board1,'via')
 expected=Counter({'/GND':len(vias)-16,'/RESET':1,'/NSS':1,'/RF_VCC':8,'/3V3':6})
 assert Counter(value(t,'net') for t in vias)==expected
 print('Via counts',dict(expected))
 g=unary_union([Polygon([p[1:3] for p in kids(get(i,'pts'),'xy')]).buffer(0) for z in kids(board1,'zone') if value(z,'layer')=='In1.Cu' and kids(z,'net') and value(z,'net')=='/GND' for i in kids(z,'filled_polygon')])
 print('F.Cu centreline lengths include header branches. Underlying In1.Cu ground checked outside same-net through-hole clearances.')
 for netname in ('SCK','SDA','SCL','NSS','MISO','MOSI','IRQ','BUSY','CE','EXP_RST','P2','P3','RESET'):
  tlist=[t for t in kids(board1,'segment') if value(t,'net')=='/'+netname]
  if not tlist:continue
  if netname in ('RESET','NSS'):tlist=[t for t in tlist if value(t,'layer')=='F.Cu']
  assert all(value(t,'layer')=='F.Cu' for t in tlist)
  segs=unary_union([LineString([get(t,'start')[1:3],get(t,'end')[1:3]]) for t in tlist])
  outside=segs.difference(g)
  for e in f.values():
   for p in kids(e,'pad'):
    if str(p[2])=='thru_hole' and value(p,'net')=='/'+netname:
     outside=outside.difference(Point(*point(e,p)).buffer(1.13))
  if netname in ('RESET','NSS'):
   via=next(t for t in vias if value(t,'net')=='/'+netname)
   outside=outside.difference(Point(get(via,'at')[1:3]).buffer(.6))
  print('%-12s %7.2f mm    Outside ground and own pad clearances %6.3f mm'%(netname,segs.length,outside.length))
  assert outside.length<.001,(netname,outside)
 rf=unary_union([Polygon([p[1:3] for p in kids(get(i,'pts'),'xy')]).buffer(0) for z in kids(board1,'zone') if value(z,'layer')=='In2.Cu' and kids(z,'net') and value(z,'net')=='/RF_VCC' for i in kids(z,'filled_polygon')])
 for netname, pin in [('RESET','2'), ('NSS','6')]:
  via=next(t for t in vias if value(t,'net')=='/'+netname)
  lines=[t for t in kids(board1,'segment') if value(t,'layer')=='B.Cu' and value(t,'net')=='/'+netname]
  back=unary_union([LineString([get(t,'start')[1:3],get(t,'end')[1:3]]) for t in lines])
  ends=Point(get(via,'at')[1:3]).union(Point(*point(f['J2'],pads(f['J2'])[pin])))
  assert back.boundary.equals(ends),netname
  outside=back.difference(rf).difference(Point(get(via,'at')[1:3]).buffer(.62)).difference(Point(*point(f['J2'],pads(f['J2'])[pin])).buffer(1.13))
  print('%s on L4 %6.2f mm    Outside L3 RF_VCC and own clearances %6.3f mm'%(netname,back.length,outside.length))
  assert outside.length<.001,outside
 mintrack=min(value(t,'width') for t in kids(board1,'segment'))
 assert mintrack>=.2 and min(value(t,'drill') for t in vias)>=.3
 u3=pads(f['U3'])
 pitch=math.dist(point(f['U3'],u3['1']),point(f['U3'],u3['2']))
 gap=pitch-value(u3['1'],'size') if value(u3['1'],'size')<.5 else pitch-get(u3['1'],'size')[2]
 assert abs(gap-.23)<1e-6
 print('Minimum track %.3f mm. U3 copper gap %.3f mm. Via drill >= 0.30 mm.'%(mintrack,gap))
 print('Completed geometric and net checks only. No electrical, mechanical, timing or RF tests on hardware.')
if __name__=='__main__':main()
