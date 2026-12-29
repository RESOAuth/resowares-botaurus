"""Check the Pi v0.1 carrier using KiCad's saved copper polygons. Needs sexpdata and shapely."""
import sexpdata as s,math,hashlib,csv
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
root=Path(__file__).resolve().parents[1]
path=next((root/'design').glob('*.kicad_pcb'))
pcb=s.loads(path.read_text())
def kids(o,k):return [x for x in o if isinstance(x,list) and x and str(x[0])==k]
def g(o,k,d=[]):return next(iter(kids(o,k)),d)
def v(o,k,d=''):return g(o,k,[None,d])[1]
def ref(o):return next(p[2] for p in kids(o,'property') if p[1]=='Reference')
def pads(f):
 x,y,*a=g(f,'at')[1:];ang=math.radians(a[0] if a else 0)
 for t in kids(f,'pad'):
  dx,dy=g(t,'at')[1:3]
  yield t[1],(round(x+dx*math.cos(ang)+dy*math.sin(ang),5),round(y+dy*math.cos(ang)-dx*math.sin(ang),5)),v(t,'net')
fp={ref(f):f for f in kids(pcb,'footprint')}
pts={r+n if not n else r+'.'+n:(q,net) for r,f in fp.items() for n,q,net in pads(f)}
assert v(fp['J1'],'layer')=='B.Cu'
pinmap={1:'3V3',2:'PI_5V',3:'SDA',4:'PI_5V',5:'SCL',11:'RF_EN',13:'BUSY',17:'3V3',19:'MOSI',21:'MISO',23:'SCK',24:'NSS',27:'ID_SD',28:'ID_SC',31:'RESET',33:'IRQ',**{k:'GND' for k in (6,9,14,20,25,30,34,39)}}
for n in range(1,41):
 p,net=pts['J1.'+str(n)]
 assert math.dist(p,(113.37+2.54*((n-1)//2),74.77 if n%2 else 72.23))<1e-5
 assert (net=='/'+pinmap[n] if n in pinmap else net.startswith('unconnected-'))
for k,p in enumerate([(108.5,73.5),(166.5,73.5),(166.5,122.5),(108.5,122.5)],1):assert pts['H'+str(k)][0]==p
for f,nets in [('U1','GND GND GND GND ID_SD ID_SC WP 3V3'),('U3','PI_5V GND RF_EN - RF_5V RF_5V'),('J2','GND 3V3 SDA SCL'),('U2','RF_5V GND GND GND CE GND GND GND - - GND SCK NSS BUSY MOSI MISO RESET IRQ')]:
 for num,n in enumerate(nets.split(),1):
  net=pts[f+'.'+str(num)][1]
  assert (net=='/'+n if n!='-' else net.startswith('unconnected-')), (f,num,n,net)
assert pts['U2.9'][0][0]==pts['U2.10'][0][0]<pts['U2.1'][0][0]
assert {k for k,(_,n) in pts.items() if n=='/CE'}=={'U2.5','TP2.1'}
assert {k for k,(_,n) in pts.items() if n=='/ID_SC'}=={'U1.6','J1.28','R5.2'}
assert {k for k,(_,n) in pts.items() if n=='/ID_SD'}=={'U1.5','J1.27','R4.2'}
zones=[z for z in kids(pcb,'zone') if v(z,'layer')=='In1.Cu']
assert len(zones)==1 and v(zones[0],'net')=='/GND'
ground=unary_union([Polygon([q[1:] for q in kids(g(poly,'pts'),'xy')]).buffer(0) for poly in kids(zones[0],'filled_polygon')])
clk=[l for l in kids(pcb,'segment') if v(l,'net')=='/SCK']
assert clk and all(v(l,'layer')=='F.Cu' for l in clk)
assert not any(v(f,'net')=='/SCK' for f in kids(pcb,'via'))
pathclk=unary_union([LineString([g(l,'start')[1:],g(l,'end')[1:]]) for l in clk])
outside=pathclk.difference(Point(pts['J1.23'][0]).buffer(1.14)).difference(ground)
assert outside.length < .001,outside
# Qwiic side entry opens to the right, on the same centreline as the ID IC.
assert g(fp['J2'],'at')[1:]==[166.8,88,90]
assert g(fp['U1'],'at')[1:3]==[159.3,88]
assert pts['J2.3'][0]==(164.8,87.5) and pts['J2.4'][0]==(164.8,86.5)
for net,pin,contact in [('SDA',3,3),('SCL',5,4)]:
 assert {k for k,(_,n) in pts.items() if n=='/'+net}=={f'J1.{pin}',f'J2.{contact}'}
 lines=[l for l in kids(pcb,'segment') if v(l,'net')=='/'+net]
 assert lines and all(v(l,'layer')=='F.Cu' and abs(v(l,'width')-.22)<1e-6 for l in lines)
 assert not any(v(f,'net')=='/'+net for f in kids(pcb,'via'))
 segments=unary_union([LineString([g(l,'start')[1:],g(l,'end')[1:]]) for l in lines])
 copper=segments.buffer(.11).difference(Point(pts[f'J1.{pin}'][0]).buffer(1.14))
 assert copper.difference(ground).area<1e-5
 assert copper.bounds[1] - 70 >= .40
 assert abs(segments.distance(Point(pts[f'J2.{contact}'][0])))<1e-6
 print(f'{net} {segments.length:.2f} mm, 0.22 mm wide, F.Cu, no vias. In1 ground under trace beyond header clearance.')
print('J2 faces right, 7.5 mm centre-to-centre from U1. ID EEPROM bus is separate.')
placements=list(csv.DictReader((root/'assembly/front-pos.csv').open()))
assert len(placements)==14
for a in placements:
 x,y,*_=g(fp[a['Ref']],'at')[1:]
 assert math.dist((x-105,126-y),(float(a['PosX']),float(a['PosY'])))<1e-5
print('Checked RESOWares Botaurus-PI v0.1')
print('SHA256',hashlib.sha256(path.read_bytes()).hexdigest())
print('J1 pin 1 on inner row at (8.37, 4.77) from upper left. Checked all 40 holes and assigned nets.')
print('Four M2.5 centres with 58 x 49 mm spacing. Antenna end at left.')
print('Checked radio, switch, ID, Qwiic and isolated CE test pad assignments.')
print(f'SPI clock {pathclk.length:.2f} mm F.Cu, zero vias. Centreline over filled In1 ground outside 1.14 mm header radius.')
print('14 front placements match PCB centres. Physical and electrical behaviour require bench testing.')

# Check the full trace envelope on the adjacent plane. Remove only the launch
# clearance of the same net, never an unrelated obstruction or plane split.
def plane(name):
 parts = [z for z in kids(pcb,'zone') if v(z,'layer')=='In2.Cu' and v(z,'net')=='/'+name]
 assert len(parts)==1
 return unary_union([Polygon([xy[1:] for xy in kids(g(poly,'pts'),'xy')]).buffer(0)
                     for poly in kids(parts[0],'filled_polygon')])
rails = {'3V3':plane('3V3'), 'PI_5V':plane('PI_5V')}
assert all(p.geom_type=='Polygon' for p in rails.values())
for signal in ['SCK','NSS','MOSI','MISO','BUSY','IRQ','RESET','RF_EN','ID_SC','ID_SD','RF_5V']:
 name = '/'+signal
 traces = [t for t in kids(pcb,'segment') if v(t,'net')==name]
 vias = [t for t in kids(pcb,'via') if v(t,'net')==name]
 assert traces
 excludes = [Point(pt).buffer(1.14) for r,(pt,n) in pts.items() if n==name and r.startswith('J1.')]
 excludes.extend(Point(g(t,'at')[1:3]).buffer(.61) for t in vias)
 reference = 'PI_5V' if signal=='RF_EN' else '3V3'
 total = 0.
 layers = []
 for side, base in [('F.Cu',ground),('B.Cu',rails[reference])]:
  lines = [t for t in traces if v(t,'layer')==side]
  if not lines:continue
  layers.append('L1/GND' if side=='F.Cu' else 'L4/'+reference)
  for t in lines:
   line = LineString([g(t,'start')[1:],g(t,'end')[1:]])
   total+=line.length
   gap = line.buffer(v(t,'width')/2).difference(unary_union(excludes)).difference(base)
   assert gap.area<1e-6,(signal,side,gap.bounds,gap.area)
 print(f'{signal:7s} {total:6.2f} mm   vias {len(vias)}   {", ".join(layers)}   continuous outside own launches')
assert {r for r in fp if r.startswith('R')}=={'R1','R2','R3','R4','R5','R6'}
for r,val,a,b in [('R1','4k7','3V3','NSS'),('R2','4k7','3V3','RF_EN'),('R3','100k','RF_EN','GND'),
                  ('R4','3k9','3V3','ID_SD'),('R5','3k9','3V3','ID_SC'),('R6','1k','3V3','WP')]:
 assert next(t[2] for t in kids(fp[r],'property') if t[1]=='Value')==val
 assert [pts[r+'.'+i][1] for i in '12']==['/'+a,'/'+b]
for r in ['9','10']:
 antenna=pts['U2.'+r][1]
 assert antenna.startswith('unconnected-') and sum(n==antenna for xy,n in pts.values())==1
 assert all(v(t,'net')!=antenna for t in kids(pcb,'segment')+kids(pcb,'via'))
for a in placements:
 assert float(a['Rot'])==float((g(fp[a['Ref']],'at')[3:] or [0])[0]) and a['Side']=='top'
print('Bias resistors, separate ID bus, antenna isolation and front rotations checked.')
