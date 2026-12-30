"""Check the Pi v0.1 carrier using KiCad's saved copper polygons. Needs sexpdata and shapely."""
import sexpdata as s,math,hashlib,csv
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString,box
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
pinmap={1:'3V3',2:'PI_5V',3:'SDA',4:'PI_5V',5:'SCL',13:'BUSY',17:'3V3',19:'MOSI',21:'MISO',23:'SCK',24:'NSS',27:'ID_SD',28:'ID_SC',29:'RF_EN',31:'RESET',33:'IRQ',**{k:'GND' for k in (6,9,14,20,25,30,34,39)}}
for n in range(1,41):
 p,net=pts['J1.'+str(n)]
 assert math.dist(p,(113.37+2.54*((n-1)//2),74.77 if n%2 else 72.23))<1e-5
 assert (net=='/'+pinmap[n] if n in pinmap else net.startswith('unconnected-'))
for k,p in enumerate([(108.5,73.5),(166.5,73.5),(166.5,122.5),(108.5,122.5)],1):assert pts['H'+str(k)][0]==p
for f,nets in [('U1','GND GND GND GND ID_SD ID_SC WP 3V3'),('U3','PI_5V GND RF_EN - RF_5V RF_5V'),('J2','GND 3V3 SDA SCL'),('U2','RF_5V GND GND GND CE GND GND GND - - GND SCK NSS BUSY MOSI MISO RESET IRQ')]:
 for num,n in enumerate(nets.split(),1):
  net=pts[f+'.'+str(num)][1]
  assert (net=='/'+n if n!='-' else net.startswith('unconnected-')), (f,num,n,net)
assert g(fp['U2'],'at')[1:]==[131,102.5,-90]
assert pts['U2.9'][0][0]==pts['U2.10'][0][0]<pts['U2.1'][0][0]
# U2. Allow 2.00 mm inboard for the module contacts, 0.20 mm beyond
# the new copper. Use square corners for the clearance envelope. Only
# intentional connections to the land itself may enter on the front.
u2_library = s.loads((root/'design/library/Botaurus.pretty/NiceRF_39x21.kicad_mod').read_text())
library_pads = {p[1]:p for p in kids(u2_library,'pad')}
assert set(library_pads)=={str(i) for i in range(1,19)}
assert len(kids(fp['U2'],'pad'))==18
radio_clearances = []
for pad in kids(fp['U2'],'pad'):
 number = int(pad[1])
 group = 'U2.'+pad[1]
 (x,y),net = pts[group]
 master = library_pads[pad[1]]
 assert g(master,'at')[1:3]==g(pad,'at')[1:3]
 assert g(master,'size')[1:]==g(pad,'size')[1:]==[3.3,1.6]
 assert g(master,'layers')[1:]==g(pad,'layers')[1:]==['F.Cu','F.Mask','F.Paste']
 assert (g(pad,'at')[3] % 180)==90
 upper = number <= 9
 assert math.isclose(x,115.2844+3.9289*(9-number if upper else number-10))
 assert math.isclose(y,92.15 if upper else 112.85)
 assert math.isclose(y+(-1.65 if upper else 1.65),90.5 if upper else 114.5)
 envelope = box(x-.8,92 if upper else 111,x+.8,94 if upper else 113)
 trace_gap = min(envelope.distance(LineString([g(t,'start')[1:3],g(t,'end')[1:3]]))-v(t,'width')/2
                 for t in kids(pcb,'segment') if v(t,'layer')=='F.Cu' and v(t,'net')!=net)
 via_gap = min(envelope.distance(Point(g(t,'at')[1:3]))-v(t,'size')/2 for t in kids(pcb,'via'))
 assert min(trace_gap,via_gap) >= .50-1e-6, (group,trace_gap,via_gap)
 radio_clearances.append((trace_gap,via_gap))
trace_min, via_min = map(min,zip(*radio_clearances))
print('All 18 U2 lands are 3.30 x 1.60 mm, 1.80 mm inboard and 1.50 mm outboard.')
print(f'U2 2.00 mm contact envelope to unrelated L1 track edges {trace_min:.3f} mm minimum, via rings {via_min:.3f} mm minimum.')
assert {k for k,(_,n) in pts.items() if n=='/CE'}=={'U2.5','TP2.1'}
ce, = [t for t in kids(pcb,'gr_text') if t[1]=='CE' and v(t,'layer')=='F.SilkS']
tx,ty=pts['TP2.1'][0]
cx,cy=pts['U2.5'][0]
assert tx==cx==g(ce,'at')[1] and ty==g(fp['C3'],'at')[2]
assert abs(g(ce,'at')[2] - ((ty+.7)+(cy-1.65))/2) < .05
assert {k for k,(_,n) in pts.items() if n=='/ID_SC'}=={'U1.6','J1.28','R5.2'}
assert {k for k,(_,n) in pts.items() if n=='/ID_SD'}=={'U1.5','J1.27','R4.2'}
zones=[z for z in kids(pcb,'zone') if v(z,'layer')=='In1.Cu']
assert len(zones)==2 and all(v(z,'net')=='/GND' for z in zones)
ground=unary_union([Polygon([q[1:] for q in kids(g(poly,'pts'),'xy')]).buffer(0) for z in zones for poly in kids(z,'filled_polygon')])
clk=[l for l in kids(pcb,'segment') if v(l,'net')=='/SCK']
assert clk and all(v(l,'layer')=='F.Cu' for l in clk)
assert not any(v(f,'net')=='/SCK' for f in kids(pcb,'via'))
pathclk=unary_union([LineString([g(l,'start')[1:],g(l,'end')[1:]]) for l in clk])
outside=pathclk.difference(Point(pts['J1.23'][0]).buffer(1.14)).difference(ground)
assert outside.length < .001,outside
# Radio SPI data runs between the two ground lands before fanning out to pins 15 and 16.
x4,y4=pts['U2.4'][0]
x3,y3=pts['U2.3'][0]
lanes=[]
for net in ['/MOSI','/MISO']:
 assert sum(v(t,'net')==net for t in kids(pcb,'via'))==1
 leg,=[t for t in kids(pcb,'segment') if v(t,'net')==net and v(t,'layer')=='F.Cu'
       and min(g(t,'start')[2],g(t,'end')[2])<y4<max(g(t,'start')[2],g(t,'end')[2])]
 assert g(leg,'start')[1]==g(leg,'end')[1] and v(leg,'width')==.25
 lanes.append(g(leg,'start')[1])
assert x4+.8+.125+.20 <= lanes[0] < lanes[1] <= x3-.8-.125-.20
assert lanes[1]-lanes[0] >= .25+.50
assert any(v(t,'net')=='/GND' and abs(g(t,'at')[1]-x4)<.80 and 1.65 < g(t,'at')[2]-y4 < 3.0
           for t in kids(pcb,'via'))
print(f'MOSI and MISO through U2.4–U2.3 on L1, {lanes[1]-lanes[0]-.25:.2f} mm straight-section gap. Ground via below U2.4.')
# The lower SPI runs go straight to the inner edges of pads 15 and 16.
mid=(x3+x4)/2
for net,num,sign in [('/MOSI','15',1),('/MISO','16',-1)]:
 px,py=pts['U2.'+num][0]
 pad,=[p for p in kids(fp['U2'],'pad') if p[1]==num]
 leg,=[t for t in kids(pcb,'segment') if v(t,'net')==net and v(t,'layer')=='F.Cu'
       and min(g(t,'start')[2],g(t,'end')[2])<98 and max(g(t,'start')[2],g(t,'end')[2])>=py]
 assert g(leg,'start')[1]==g(leg,'end')[1]
 assert math.isclose(g(leg,'start')[1],px+sign*(g(pad,'size')[2]-v(leg,'width'))/2)
stitches=sorted(g(t,'at')[2] for t in kids(pcb,'via') if v(t,'net')=='/GND'
                and math.isclose(g(t,'at')[1],mid) and y4+4<g(t,'at')[2]<py-1.65)
assert len(stitches)==3 and math.isclose(stitches[2]-stitches[1],stitches[1]-stitches[0])
print(f'Straight SPI pad entries at U2.15 and U2.16. Three centred ground vias at {stitches[1]-stitches[0]:.2f} mm pitch.')
# GPIO 2 and 3 route directly on L4 with one via per signal at the side-entry socket.
assert g(fp['J2'],'at')[1:]==[166.8,100.9,90]
# U1 is rotated, so the 4.90 mm moulding length runs across the PCB.
ux,uy,rotation = g(fp['U1'],'at')[1:]
assert (uy,rotation)==(89.375,90)
assert ux+2.45 == g(fp['H2'],'at')[1] == g(fp['H3'],'at')[1]
assert pts['U1.1'][0]==(162.145,91.85)
legends = {t[1]:g(t,'at')[1:3] for t in kids(pcb,'gr_text')
           if v(t,'layer')=='F.SilkS' and t[1] in ('Qwiic','3V3','ID')}
assert legends['ID'][0]==ux
assert legends['Qwiic'][0]==legends['3V3'][0]==g(fp['J2'],'at')[1]
assert pts['J2.MP1'][0][1] < legends['Qwiic'][1] < legends['3V3'][1]
print('U1 right edge on the H2 and H3 centreline. Both front Qwiic markings below J2.')
assert pts['J2.3'][0]==(164.8,100.4) and pts['J2.4'][0]==(164.8,99.4)
for signal in ('RESET','IRQ'):
 via, = [l for l in kids(pcb,'via') if v(l,'net')=='/'+signal]
 assert g(via,'at')[2]==97.06
for net,pin,contact in [('SDA',3,3),('SCL',5,4)]:
 name='/'+net
 src,dst = f'J1.{pin}',f'J2.{contact}'
 assert {k for k,(_,n) in pts.items() if n==name}=={src,dst}
 traces=[l for l in kids(pcb,'segment') if v(l,'net')==name]
 assert all(abs(v(l,'width')-.22)<1e-6 for l in traces)
 start,end=pts[src][0],(163.1,pts[dst][0][1])
 via, = [t for t in kids(pcb,'via') if v(t,'net')==name]
 assert tuple(g(via,'at')[1:])==end
 def line(side):
  return unary_union([LineString([g(l,'start')[1:],g(l,'end')[1:]]) for l in traces if v(l,'layer')==side])
 front,rear=line('F.Cu'),line('B.Cu')
 assert front.equals(LineString([end,pts[dst][0]])) and abs(front.length-1.7)<1e-6
 bend_y = 85.35 if net=='SDA' else 86.47
 corner=(round(start[0]+end[1]-bend_y,5),end[1])
 assert rear.equals(LineString([start,(start[0],bend_y),corner,end]))
 for ref in ('U2.17','U2.18'):
  cross=(pts[ref][0][0],end[1])
  assert rear.covers(Point(cross)) and end[1]>97.06
  assert any(v(l,'net')==pts[ref][1] and v(l,'layer')=='F.Cu' and
             LineString([g(l,'start')[1:],g(l,'end')[1:]]).covers(Point(cross)) for l in kids(pcb,'segment'))
 print(f'{net} {front.length+rear.length:.2f} mm total, {rear.length:.2f} mm on L4, {front.length:.2f} mm on L1.')
print('J2 faces right at 30.9 mm from the top. Both Qwiic lines pass below the RESET and IRQ vias.')
placements=list(csv.DictReader((root/'assembly/front-pos.csv').open()))
assert len(placements)==14
for a in placements:
 x,y,*_=g(fp[a['Ref']],'at')[1:]
 assert math.dist((x-86.5,126-y),(float(a['PosX']),float(a['PosY'])))<1e-5
print('Checked RESOWares Botaurus-PI v0.1')
print('SHA256',hashlib.sha256(path.read_bytes()).hexdigest())
print('J1 pin 1 on inner row at (26.87, 4.77) from the attached board upper left. Checked all 40 holes and assigned nets.')
print('Four M2.5 centres with 58 x 49 mm spacing. Antenna end at left.')
print('Checked radio, switch, ID, Qwiic and isolated CE test pad assignments.')
print(f'SPI clock {pathclk.length:.2f} mm F.Cu, zero vias. Centreline over filled In1 ground outside 1.14 mm header radius.')
print('14 front placements match PCB centres. Physical and electrical behaviour require bench testing.')

# Check the full trace envelope on the adjacent plane. Remove only the launch
# clearance of the same net, never an unrelated obstruction or plane split.
def plane(name, layer='In2.Cu'):
 parts = [z for z in kids(pcb,'zone') if v(z,'layer')==layer and v(z,'net')=='/'+name]
 assert len(parts)==(2 if name=='GND' else 1)
 return unary_union([Polygon([xy[1:] for xy in kids(g(poly,'pts'),'xy')]).buffer(0)
                     for part in parts for poly in kids(part,'filled_polygon')])
rails = {'3V3':plane('3V3'), 'PI_5V':plane('PI_5V')}
assert all(p.geom_type=='Polygon' for p in rails.values())
for signal in ['SCK','NSS','MOSI','MISO','BUSY','IRQ','RESET','RF_EN','ID_SC','ID_SD','SDA','SCL','WP','RF_5V']:
 name = '/'+signal
 traces = [t for t in kids(pcb,'segment') if v(t,'net')==name]
 vias = [t for t in kids(pcb,'via') if v(t,'net')==name]
 assert traces
 excludes = [Point(pt).buffer(1.14) for r,(pt,n) in pts.items() if n==name and r.startswith('J1.')]
 excludes.extend(Point(g(t,'at')[1:3]).buffer(.61) for t in vias)
 reference = "3V3"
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

# RF_EN leads from BCM5 down L4 to a single via, then around the end of U2.1.
assert {k for k,(_,n) in pts.items() if n=='/RF_EN'}=={'J1.29','R2.2','R3.1','U3.3'}
assert {t[1] for t in kids(pcb,'gr_text') if v(t,'layer')=='B.SilkS' and g(t,'at')[2]==112.4}=={'RF EN','5','29'}
assert len({g(fp[r],'at')[2] for r in ['C1','R3','R2','R6','C4']})==1
assert math.isclose(g(fp['R2'],'at')[1]-g(fp['R3'],'at')[1],g(fp['R6'],'at')[1]-g(fp['R2'],'at')[1])
assert pts['R2.1'][0][1]==pts['R6.1'][0][1]
en_via,=[t for t in kids(pcb,'via') if v(t,'net')=='/RF_EN']
def routed(net,side):
 return unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]).buffer(v(t,'width')/2)
                     for t in kids(pcb,'segment') if v(t,'layer')==side and v(t,'net')==net])
en_back=routed('/RF_EN','B.Cu')
en_all=unary_union([routed('/RF_EN','F.Cu'),en_back,Point(g(en_via,'at')[1:3]).buffer(.325)])
assert en_all.disjoint(rails['PI_5V'])
for n in ['/PI_5V','/RF_5V']:
 assert en_all.disjoint(routed(n,'F.Cu'))
assert en_all.disjoint(plane('PI_5V','F.Cu'))
# Keep the enable trace clear of the ground connection from C2 to U2.2.
p1,p2,p3=(pts['U2.'+str(i)][0] for i in (1,2,3))
mid=((p1[0]+p2[0])/2,p2[1])
stitch,=[t for t in kids(pcb,'via') if v(t,'net')=='/GND' and math.dist(g(t,'at')[1:3],mid)<.001]
assert ground.covers(Point(mid).buffer(v(stitch,'size')/2))
assert plane('GND','F.Cu').covers(LineString([pts['C2.2'][0],p2,mid]))
assert en_all.covers(Point((p2[0]+p3[0])/2,p2[1]))
assert en_all.distance(Point(p1))>1.5
print('Ground via centred between U2.1 and U2.2. Direct L1 ground from C2 to U2.2 and the via.')
print('RF_EN on BCM5, header pin 29. One via. No overlap with the L3 Pi supply or either L1 power route.')
# The EEPROM bypass connects directly to pin 8 with no via in between.
assert pts['C4.1'][0][1] == pts['U1.8'][0][1]
assert {n for pt,n in (pts['C4.1'],pts['U1.8'])} == {'/3V3'}
assert any(v(l,'net')=='/3V3' and v(l,'layer')=='F.Cu' and v(l,'width')>=.45 and
           {tuple(g(l,k)[1:]) for k in ('start','end')}=={pts['C4.1'][0],pts['U1.8'][0]}
           for l in kids(pcb,'segment'))
assert {r for r,(_,n) in pts.items() if n=='/WP'}=={'TP1.1','R6.2','U1.7'}
assert any(t[1]=='Raspberry Pi 4B / 5  v0.1' and v(t,'layer')=='B.SilkS' for t in kids(pcb,'gr_text'))
print('Direct U1.8 supply bypass and WP probe net checked. Rear host marking present.')

# Check the intended L3 outline before antipads are cut. Testing only the
# filled polygon would hide a foreign via inside its own clearance opening.
five = next(z for z in kids(pcb,'zone') if v(z,'layer')=='In2.Cu' and v(z,'net')=='/PI_5V')
outline = Polygon([p[1:] for p in kids(g(g(five,'polygon'),'pts'),'xy')])
feeds = [t for t in kids(pcb,'via') if v(t,'net')=='/PI_5V']
assert len(feeds)==4 and all(v(t,'drill')==.30 and v(t,'size')==.65 for t in feeds)
# The two vertical and two horizontal vias form an L. The rightmost
# via shares the centreline of the switch input and the C3 supply pad.
upper, lower, left, right = sorted(tuple(g(t,'at')[1:3]) for t in feeds)
assert upper[0] == lower[0] < left[0] < right[0] == pts['U3.1'][0][0]
assert upper[1] < lower[1] < left[1] == right[1] < pts['C3.1'][0][1]
assert all(math.isclose(math.dist(a,b),.85) for a,b in [(upper,lower),(left,right)])
# Test the refilled polygon. The top is level with pin 1, including under
# the ground bridge. The lower leg meets C3 at the full width of its pad.
feed = plane('PI_5V','F.Cu')
assert feed.geom_type == 'Polygon'
assert feed.covers(Polygon([upper,lower,left,right,pts['U3.1'][0]]).convex_hull)
assert math.isclose(feed.bounds[1],84.375,abs_tol=1e-6)
assert feed.covers(box(136.63,84.375,138.86,85.42))
assert feed.covers(box(138.20,86.275,139.35,86.80))
tracks = [t for t in kids(pcb,'segment') if v(t,'net') in ('/PI_5V','/RF_5V')]
assert all(v(t,'layer')=='F.Cu' for t in tracks)
assert not any(v(t,'net')=='/RF_5V' for t in kids(pcb,'via'))
for t in kids(pcb,'via'):
 centre = Point(g(t,'at')[1:3])
 radius = v(t,'size')/2
 if t in feeds:
  assert rails['PI_5V'].covers(centre.buffer(radius))
  assert any(v(l,'net')=='/PI_5V' and tuple(centre.coords[0]) in
             (tuple(g(l,'start')[1:]),tuple(g(l,'end')[1:])) for l in tracks)
 else:
  assert outline.distance(centre) >= radius + v(g(five,'connect_pads'),'clearance'), s.dumps(t)
# Check lateral coverage at J1.6 and keep the entire Qwiic route off the PI_5V split.
section = rails['PI_5V'].intersection(LineString([(118.45,70),(118.45,75.84)]))
assert section.length > 1.06
for seg in kids(pcb,'segment'):
 if v(seg,'net') in ('/SDA','/SCL') and v(seg,'layer')=='B.Cu':
  path4=LineString([g(seg,'start')[1:],g(seg,'end')[1:]])
  assert path4.distance(outline)>v(seg,'width')/2+.26
print(f'L3 through J1.6 has {section.length:.3f} mm combined PI_5V copper across the two gaps.')
print('Four PI_5V vias in an L link L3 to U3 pin 1 and the full 1.15 mm width of the C3 pad. All other vias and their clearances are outside the L3 5 V outline.')
assert {pts[k][0][1] for k in ('C4.1','U1.8')}=={86.9}
assert pts['J2.2'][0]==(164.8,101.4)
# Check the common 3.3 V rail above the two vertical ID pull-ups.
assert all(g(fp[r],'at')[3]==-90 for r in ('R4','R5'))
assert math.isclose(pts['R4.1'][0][0]-pts['R5.1'][0][0],2.10)
assert pts['R4.2'][0][1]==pts['R5.2'][0][1]==pts['TP1.1'][0][1]
assert pts['R5.2'][0][0]==pts['U1.6'][0][0]
assert pts['TP1.1'][0][0]==pts['U1.8'][0][0]
wp, = [t for t in kids(pcb,'gr_text') if t[1]=='WP' and v(t,'layer')=='F.SilkS']
wx,wy,angle = g(wp,'at')[1:]
assert angle==90 and wx==pts['TP1.1'][0][0] and wy<pts['TP1.1'][0][1]
assert g(fp['R6'],'at')[3]==90 and g(fp['R6'],'at')[2]==g(fp['C4'],'at')[2]
assert g(fp['R6'],'at')[1]<g(fp['C4'],'at')[1]
rail = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in kids(pcb,'segment')
                   if v(t,'net')=='/3V3' and v(t,'layer')=='F.Cu' and v(t,'width')>=.4])
assert rail.covers(LineString([pts['R5.1'][0],pts['R4.1'][0]]))
assert rail.covers(LineString([pts['R6.1'][0],(157.575,88.675),(158.175,88.075),(159.35,86.9),pts['C4.1'][0]]))
assert any(g(t,'at')[1:3]==[158.175,88.075] and v(t,'net')=='/3V3' for t in kids(pcb,'via'))
# Check that the ID traces enter their signal pads diagonally from opposite sides.
id_signals = ('/ID_SC','/ID_SD','/WP')
assert all(v(t,'layer')=='F.Cu' for t in kids(pcb,'segment') if v(t,'net') in id_signals)
assert not any(v(t,'net') in id_signals for t in kids(pcb,'via'))
for part,side in [('R5',-1),('R4',1)]:
 (x,y),signal = pts[part+'.2']
 segments = [t for t in kids(pcb,'segment') if v(t,'net')==signal]
 assert any(tuple(g(t,'end')[1:])==(x,y) and g(t,'start')[2]<y and
            math.isclose(side*(g(t,'start')[1]-x),y-g(t,'start')[2]) for t in segments)
 if part=='R4':
  assert any(min(g(t,key)[1] for key in ('start','end')) > x+1 and
             min(g(t,key)[2] for key in ('start','end')) < pts['R4.1'][0][1] <
             max(g(t,key)[2] for key in ('start','end')) for t in segments)
print('ID_SD routes around the right of R4. ID_SC enters R5 at 45 degrees from the left.')
# The same via is the centre of the R4/R5 supply trace on the front layer.
left,right = (pts[k][0] for k in ('R5.1','R4.1'))
mid = (round((left[0]+right[0])/2,5),left[1])
assert left[1]==right[1]
shared, = [t for t in kids(pcb,'via') if v(t,'net')=='/3V3' and g(t,'at')[1]>161 and g(t,'at')[2]<86]
assert tuple(g(shared,'at')[1:3])==mid
for pin,point in [('J2.2',(163.1,101.4)),('R4.1',mid),('R5.1',mid)]:
 assert any(tuple(g(t,'at')[1:])==point and v(t,'net')=='/3V3' for t in kids(pcb,'via'))
 assert any(v(t,'net')=='/3V3' and v(t,'layer')=='F.Cu' and v(t,'width')>=.4 and
            {tuple(g(t,key)[1:]) for key in ('start','end')}=={point,pts[pin][0]} for t in kids(pcb,'segment'))
# Match the actual pad centres, including the rotated 0805 and the radio land.
bank = ('C6.1','C5.1','C2.1','U2.1')
assert {pts[k][0][0] for k in bank} == {146.7156}
assert {pts[k][1] for k in bank} == {'/RF_5V'}
assert all(pts[a][0][1]<pts[b][0][1] for a,b in zip(bank,bank[1:]))
assert g(fp['C1'],'at')[3] == 90 and pts['C1.2'][1]=='/GND'
assert pts['C1.2'][0][1]<pts['C1.1'][0][1] and pts['C1.2'][0][0]==pts['C1.1'][0][0]
assert pts['C1.1'][1]=='/RF_5V' and pts['C1.1'][0][0]>pts['C2.1'][0][0]
assert pts['C1.1'][0][1]==pts['C4.2'][0][1] and pts['C1.2'][0][1]==pts['C4.1'][0][1]
assert {g(fp[r],'at')[2] for r in ('C1','C2','C3','C4')}=={87.85}
assert g(fp['U3'],'at')[3]==90 and g(fp['U3'],'at')[2]==g(fp['C5'],'at')[2]
assert g(fp['C3'],'at')[3]==180 and pts['U3.1'][0][0]==pts['C3.1'][0][0]
inputs = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in tracks if v(t,'net')=='/PI_5V'])
assert inputs.covers(LineString([pts['U3.1'][0],pts['C3.1'][0]]))
print('The input to U3 lines up with C3. C3, C2, C1 and C4 sit 17.85 mm from the top edge.')
legends = [t for t in kids(pcb,'gr_text') if v(t,'layer')=='F.SilkS' and t[1] in ('47uF','0.1uF','SW')]
assert len(legends)==4 and all(g(t,'at')[3]==90 for t in legends)
for text,ref in [('47uF','C3'),('SW','U3')]:
 legend, = [t for t in legends if t[1]==text]
 x,y = g(legend,'at')[1:3]
 assert y==g(fp[ref],'at')[2] and x<min(pts[ref+'.1'][0][0],pts[ref+'.2'][0][0])
labels = [g(t,'at')[1:3] for t in legends if t[1]=='0.1uF']
assert all(y<pts['C1.2'][0][1] for x,y in labels)
assert len(labels)==2 and labels[0][1]==labels[1][1]
assert {x for x,y in labels}=={g(fp[c],'at')[1] for c in ('C1','C4')}
# A straight path through the bulk pads feeds VCC. C1 connects on a short branch.
supply = [t for t in tracks if v(t,'net')=='/RF_5V']
trunk = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in supply if v(t,'width')>=1.15])
assert trunk.covers(LineString([pts[r][0] for r in bank]))
# Pin 5 (QOD) joins pin 6 (OUT) in a masked copper fill, with separate paste apertures.
output=plane('RF_5V','F.Cu')
p6,p5=(pts[k][0] for k in ('U3.6','U3.5'))
out_mid=(round((p5[0]+p6[0])/2,6),p6[1])
assert output.geom_type=='Polygon' and ground.covers(output) and en_all.disjoint(output)
assert output.covers(box(out_mid[0]-.5,out_mid[1]-.40,out_mid[0]+.5,out_mid[1]+.40))
assert output.covers(LineString([p6,p5])) and output.intersects(trunk)
neck=unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in supply
                  if v(t,'width')>=1.0 and g(t,'start')[1]<pts['C6.2'][0][0]])
assert neck.covers(Point(out_mid)) and neck.intersects(trunk)
# Check the full-width grounded bridge through the 0.65 mm space between rows.
gnd_pin=pts['U3.2'][0]
feed_y=(out_mid[1]+gnd_pin[1])/2
bridge=LineString([(p6[0]-.53,feed_y),(gnd_pin[0],feed_y),gnd_pin]).buffer(.11)
gnd_top=plane('GND','F.Cu')
assert gnd_top.covers(Point(p6[0]-.53,feed_y))
assert routed('/GND','F.Cu').buffer(1e-6).covers(bridge)
assert min(output.distance(bridge),feed.distance(bridge))>=.20
print('U3 pins 5 and 6 joined across a 1.00 mm land. A 0.22 mm ground trace links pin 2 to the front pour.')
# Check a 0.50 mm connected ground path above C6, through both diagonal gaps.
corridor=LineString([(139.5,78.075),(141.34,78.075),(142.715,76.70),
                     (144.735,76.70),(146.11,78.075),(147.52,78.075)])
top_ground=plane('GND','F.Cu')
assert top_ground.covers(corridor.buffer(.25))
pin25=Point(pts['J1.25'][0])
local=top_ground.union(pin25.buffer(.85)).intersection(box(139,73,150.5,80))
assert any(p.covers(corridor) and p.covers(pin25) for p in getattr(local,'geoms',[local]))
assert not any(t[1]=='RF EN' and v(t,'layer')=='F.SilkS' for t in kids(pcb,'gr_text'))
print('Continuous 0.50 mm L1 ground path verified above C6, connected to J1.25.')
assert trunk.bounds[1] < pts['C6.1'][0][1]-1.35
branch = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in supply if v(t,'width')==1.0])
join = (pts['U2.1'][0][0],pts['U2.1'][0][1]-1.65)
assert trunk.covers(Point(join))
assert branch.covers(LineString([join,(round(join[0]+1.70,5),round(join[1]-1.70,5)),pts['C1.1'][0]]))
# The left stroke of the U3 outline is a rotated footprint line. Match its
# offset to the two capacitor boxes using the same font and line width.
sw, = [t for t in legends if t[1]=='SW']
u3edge = min(g(fp['U3'],'at')[1]+g(t,'start')[2] for t in kids(fp['U3'],'fp_line')
             if v(t,'layer')=='F.SilkS')
offset = u3edge - g(sw,'at')[1]
assert math.isclose(offset,.70)
label_x = set()
for cap in ('C2','C5','C6'):
 pad = next(p for p in kids(fp[cap],'pad') if p[1]=='1')
 assert (g(pad,'at')[3] % 360)==180
 assert pts[cap+'.1'][0][0] > pts[cap+'.2'][0][0]
 x,y=g(fp[cap],'at')[1:3]
 label, = [t for t in kids(pcb,'gr_text') if t[1]==cap and v(t,'layer')=='F.SilkS']
 lx,ly,rotation=g(label,'at')[1:]
 assert ly==y and rotation==90
 assert g(g(label,'effects'),'font')==g(g(sw,'effects'),'font')
 label_x.add(lx)
 boxes = [t for t in kids(pcb,'gr_rect') if v(t,'layer')=='F.SilkS'
          and g(t,'start')[1] < x < g(t,'end')[1] and g(t,'start')[2] < y < g(t,'end')[2]]
 assert len(boxes)==int(cap in ('C5','C6'))
 for frame in boxes:
  assert math.isclose(g(frame,'start')[1]-lx,offset)
  assert v(g(frame,'stroke'),'width')==.15
assert len(label_x)==1
print('C2, C5 and C6 labels form a vertical column. C5, C6 and SW have matching outline offsets.')
print('The 5 V pad centres of C6, C5 and C2 align with U2.1 at x = %.4f mm.' % (pts['U2.1'][0][0]-86.5))
print('C1 sits beside C2. C1 and C4 have matching pad rows and aligned legends.')
for r in ('C2','C3','C5','C6'):
 spare = r in ('C5','C6')
 val = '47 uF / 16 V' if r=='C3' else '100 uF / 10 V'
 assert next(t[2] for t in kids(fp[r],'property') if t[1]=='Value') == val
 assert pts[r+'.1'][1] == ('/PI_5V' if r=='C3' else '/RF_5V') and pts[r+'.2'][1]=='/GND'
 assert (s.Symbol('dnp') in g(fp[r],'attr'))==spare
 assert (r in {a['Ref'] for a in placements}) != spare
 for pad in kids(fp[r],'pad'):
  assert g(pad,'size')[1:]==[1.15,2.7]
  assert {'F.Cu','F.Mask'} <= set(g(pad,'layers')[1:])
  assert ('F.Paste' in g(pad,'layers')) != spare
print('C2 fitted 100 uF. C5 and C6 have parallel bare lands, no stencil apertures or placements. C3 stays 47 uF.')
