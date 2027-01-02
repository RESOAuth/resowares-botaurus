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
for f,nets in [('U1','GND GND GND GND ID_SD ID_SC WP 3V3'),('U3','SW_IN GND RF_EN - RF_VCC RF_VCC'),('J2','GND 3V3 SDA SCL'),('U2','RF_VCC GND GND GND CE GND GND GND - - GND SCK NSS BUSY MOSI MISO RESET IRQ')]:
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
assert tx==cx==g(ce,'at')[1] and ty==g(fp['C6'],'at')[2]
assert abs(g(ce,'at')[2] - ((ty+.7)+(cy-1.65))/2) < .05
assert {k for k,(_,n) in pts.items() if n=='/ID_SC'}=={'U1.6','J1.28','R5.2'}
assert {k for k,(_,n) in pts.items() if n=='/ID_SD'}=={'U1.5','J1.27','R4.2'}
# L3 joins the main ground plane to the strip through both snap tabs.
# L2 includes both tab bridges and the ground below the radio.
def plane(name, layer='In1.Cu'):
 parts = [z for z in kids(pcb,'zone') if v(z,'layer')==layer and v(z,'net')=='/'+name]
 assert parts
 return unary_union([Polygon([xy[1:] for xy in kids(g(poly,'pts'),'xy')]).buffer(0)
                     for part in parts for poly in kids(part,'filled_polygon')])
ground = plane('GND','In2.Cu')
radio_end = plane('GND')
assert ground.is_valid and ground.geom_type=='Polygon'
assert radio_end.is_valid and radio_end.geom_type=='Polygon'
assert {v(z,'net') for z in kids(pcb,'zone') if v(z,'layer')=='In2.Cu' and not g(z,'keepout')}=={'/GND'}
rails={n:plane(n) for n in ('3V3','PI_5V','SW_IN')}
assert all(q.geom_type=='Polygon' for q in rails.values())
assert radio_end.distance(rails['3V3'])>=.25999
assert radio_end.covers(box(117.58,94.85,132.58,109.85))
order=['BUSY','MOSI','MISO','NSS','SCK','RESET','IRQ']
row={}
for i,name in enumerate(order):
 via,=[t for t in kids(pcb,'via') if v(t,'net')=='/'+name]
 x,y=g(via,'at')[1:3]
 assert y==96.6 and math.isclose(x,151.47+(i-5)*(2.286 if i<5 else 2.54))
 row[name]=(x,y)
gs={tuple(g(t,'at')[1:3]) for t in kids(pcb,'via') if v(t,'net')=='/GND'}
for a,b in [('MOSI','MISO'),('NSS','SCK')]:
 mid=(round((row[a][0]+row[b][0])/2,4),96.6)
 assert mid in gs and all(pl.covers(Point(mid).buffer(.325)) for pl in (ground,radio_end))
print('Seven radio vias at y = 96.6 mm. Ground stitching midway between MOSI and MISO, and between NSS and SCK.')
x4,y4=pts['U2.4'][0]
x3,y3=pts['U2.3'][0]
lanes=[]
for name in ('NSS','SCK'):
 leg,=[t for t in kids(pcb,'segment') if v(t,'net')=='/'+name and v(t,'layer')=='F.Cu'
       and g(t,'start')[2]<112.85<g(t,'end')[2] and g(t,'start')[1]>138.86]
 assert g(leg,'start')[1]==g(leg,'end')[1] and v(leg,'width')==.25
 lanes.append(g(leg,'start')[1])
assert pts['U2.16'][0][0]+.8+.125+.50 <= lanes[0] < lanes[1] <= pts['U2.17'][0][0]-.8-.125-.50
assert lanes[1]-lanes[0] >= .25+.60
print(f'NSS and SCK between pads 16 and 17. Edge clearance {lanes[1]-lanes[0]-.25:.4f} mm.')
# The lower SPI runs go straight to the inner edges of pads 15 and 16.
mid=(x3+x4)/2
for net,num,sign in [('/MOSI','15',1),('/MISO','16',-1)]:
 px,py=pts['U2.'+num][0]
 pad,=[p for p in kids(fp['U2'],'pad') if p[1]==num]
 leg,=[t for t in kids(pcb,'segment') if v(t,'net')==net and v(t,'layer')=='F.Cu'
       and min(g(t,'start')[2],g(t,'end')[2])<104 and max(g(t,'start')[2],g(t,'end')[2])>=py]
 assert g(leg,'start')[1]==g(leg,'end')[1]
 assert math.isclose(g(leg,'start')[1],px+sign*(g(pad,'size')[2]-v(leg,'width'))/2)
stitches=sorted(g(t,'at')[2] for t in kids(pcb,'via') if v(t,'net')=='/GND'
                and math.isclose(g(t,'at')[1],mid) and y4+4<g(t,'at')[2]<py-1.65)
assert len(stitches)==3 and math.isclose(stitches[2]-stitches[1],stitches[1]-stitches[0])
print(f'Straight SPI pad entries at U2.15 and U2.16. Three centred ground vias at {stitches[1]-stitches[0]:.2f} mm pitch.')
# GPIO 2 and 3 route directly on L4 with one via per signal at the side-entry socket.
assert g(fp['J2'],'at')[1:]==[166.8,106.7,90]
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
assert pts['J2.3'][0]==(164.8,106.2) and pts['J2.4'][0]==(164.8,105.2)
for signal in ('RESET','IRQ'):
 via, = [l for l in kids(pcb,'via') if v(l,'net')=='/'+signal]
 assert g(via,'at')[2]==96.6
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
 # The initial straight leg keeps both traces clear of the selector.
 corners=([(139,100.4),(160.5858,100.4),(162.1,101.9142),(162.1,105.7),(162.6,106.2)] if net=="SDA" else [(140.54,99.4),(161,99.4),(163.1,101.5)])
 assert rear.equals(LineString([start,(start[0],77.31),*corners,end])) and len(traces)==3+len(corners)
 for control in ('RESET','IRQ'):
  front_control=unary_union([LineString([g(t,k)[1:3] for k in ('start','end')]) for t in kids(pcb,'segment')
                             if v(t,'layer')=='F.Cu' and v(t,'net')=='/'+control])
  cross=rear.intersection(front_control)
  assert cross.geom_type=='Point' and not cross.is_empty and cross.y>96.6
 print(f'{net} {front.length+rear.length:.2f} mm total, {rear.length:.2f} mm on L4, {front.length:.2f} mm on L1.')
print('J2 faces right at 36.7 mm from the top. Both Qwiic lines pass below the RESET and IRQ vias.')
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
print('14 front placements match PCB centres. Physical and electrical behaviour require bench testing.')

# Project the entire trace width onto the closest inner layer. Exclude only
# the same net's header and via clearances. The short R1 leg is a separate
# branch at J1.24. RF_EN changes reference once near the switch control.
for signal in order+['RF_EN','ID_SC','ID_SD','SDA','SCL','WP','CE']:
 name = '/'+signal
 vias = [t for t in kids(pcb,'via') if v(t,'net')==name]
 excludes=[Point(pt).buffer(1.16) for r,(pt,n) in pts.items() if n==name and r.startswith('J1.')]
 excludes.extend(Point(g(t,'at')[1:3]).buffer(.60) for t in vias)
 total=0.
 sides=set()
 branch=0.
 for t in kids(pcb,'segment'):
  if v(t,'net')!=name:continue
  line=LineString([g(t,'start')[1:],g(t,'end')[1:]])
  side=v(t,'layer')
  sides.add(side)
  copper=line.buffer(v(t,'width')/2).difference(unary_union(excludes))
  total+=line.length
  base=ground if side=='B.Cu' else radio_end
  if side=='F.Cu':
   if signal in ('ID_SC','ID_SD','WP','SDA','SCL'):
    base=rails['3V3']
   if signal=='NSS' and line.bounds[3]<78:
    base=rails['3V3']
    branch+=line.length
   if signal=='RF_EN':
    base=radio_end.union(rails['3V3'])
    # Only the one known diagonal split at (151.44,90.877737) is allowed.
    base=base.union(Polygon([(x,x-off) for x,off in [(151.315,60.750001),(151.565,60.750001),(151.565,60.374525),(151.315,60.374525)]]))
  gap=copper.difference(base)
  assert gap.area<1e-6,(signal,side,gap.bounds,gap.area)
 if signal in order:assert sides=={'F.Cu','B.Cu'}
 assert total>0
 print(f'{signal:7s} {total-branch:6.2f} mm excluding pull-up branch, vias {len(vias)}')
print('All seven radio paths and both rear Qwiic tracks have ground coverage outside their own launches.')
print('ID, WP, the NSS pull-up and the short front Qwiic runs reference 3V3. RF_EN crosses the split on L1.')
assert {r for r in fp if r.startswith('R')}=={'R1','R2','R3','R4','R5','R6'}
for r,val,a,b in [('R1','4k7','3V3','NSS'),('R2','4k7','3V3','RF_EN'),('R3','100k','RF_EN','GND'),
                  ('R4','3k9','3V3','ID_SD'),('R5','3k9','3V3','ID_SC'),('R6','3k9','3V3','WP')]:
 assert next(t[2] for t in kids(fp[r],'property') if t[1]=='Value')==val
 assert [pts[r+'.'+i][1] for i in '12']==['/'+a,'/'+b]
# Confirm the three EEPROM pull-ups have matching front legends.
for r in ('R4','R5','R6'):
 x,y=g(fp[r],'at')[1:3]
 marks=[t[1] for t in kids(pcb,'gr_text') if v(t,'layer')=='F.SilkS'
        and abs(g(t,'at')[1]-x)<0.1 and 1.5<y-g(t,'at')[2]<4]
 assert marks==['3K9'],(r,marks)
for r in ['9','10']:
 antenna=pts['U2.'+r][1]
 assert antenna.startswith('unconnected-') and sum(n==antenna for xy,n in pts.values())==1
 assert all(v(t,'net')!=antenna for t in kids(pcb,'segment')+kids(pcb,'via'))
for a in placements:
 assert float(a['Rot'])==float((g(fp[a['Ref']],'at')[3:] or [0])[0]) and a['Side']=='top'
print('Bias resistors, separate ID bus, antenna isolation and front rotations checked.')

# RF_EN leads from BCM5 down L4 to a single via, then around the end of U2.1.
assert {k for k,(_,n) in pts.items() if n=='/RF_EN'}=={'J1.29','R2.2','R3.1','U3.3'}
# Read the mirrored table in physical left-to-right order. Check the GPIO
# numbers independently of the J1 nets and check both pins on each rail.
rear=[t for t in kids(pcb,'gr_text') if v(t,'layer')=='B.SilkS']
assert all(s.Symbol('mirror') in g(g(t,'effects'),'justify') for t in rear)
def rear_labels(y):
 return [t[1] for t in sorted(rear,key=lambda t:-g(t,'at')[1]) if g(t,'at')[2]==y]
assert rear_labels(88.82)==['PIN','GPIO','FUNC']
assert rear_labels(81.44)==['JP2','JP1']
assert [rear_labels(y) for y in (80.62,82.47,84.32)]==[['CUT JP1 (5V) TO'],['ISOLATE RADIO VCC'],['BEFORE BRIDGING JP2 (3V3)']]
assert sum(t[1]=='GND' and g(t,'at')[1]<111 for t in rear)==4
# Match the XQ and OL function order. RF EN occupies the CE row on PI.
gpio_labels={33:'13',24:'8',13:'27',23:'11',21:'9',19:'10',3:'2',5:'3',29:'5',31:'6',
             27:'ID ONLY',28:'ID ONLY'}
func_labels={'PI_5V':'VCC','RF_EN':'RF EN','SDA':'Qwiic SDA','SCL':'Qwiic SCL',
             'ID_SD':'EEPROM SDA','ID_SC':'EEPROM SCL'}
# R marks a pull-up on this carrier. Check the populated parts on each ID line.
for pin,pad,resistor in [(27,'U1.5','R4.2'),(28,'U1.6','R5.2')]:
 assert pts[f'J1.{pin}'][1]==pts[pad][1]==pts[resistor][1]
assert pts['J1.3'][1]==pts['J2.3'][1]=='/SDA'
assert pts['J1.5'][1]==pts['J2.4'][1]=='/SCL'
assert pts['R1.1'][1]=='/3V3' and pts['R1.2'][1]==pts['J1.24'][1]==pts['U2.13'][1]
assert pts['U3.1'][1]==pts['JP1.2'][1]==pts['JP2.2'][1] and pts['U3.5'][1]==pts['U2.1'][1]
assert pts['U3.3'][1]==pts['J1.29'][1] and pts['J2.2'][1]==pts['J1.1'][1]
lines=[t for t in kids(pcb,'gr_line') if v(t,'layer')=='B.SilkS']
for i,pins in enumerate([(2,4),(1,17)]+[(n,) for n in gpio_labels]):
 y=round(91.38+1.52*i,3)
 netname,={pinmap[n] for n in pins}
 func=func_labels.get(netname,netname)
 markers={'PI_5V':['JP1','SW'],'3V3':['JP2'],'RF_EN':['SW'],'NSS':['R'],'ID_SD':['R'],'ID_SC':['R']}.get(netname,[])
 source=('5V','3V3')[i] if i<2 else gpio_labels[pins[0]]
 row=['/'.join(map(str,pins)),source]
 assert rear_labels(y)==row+markers+([] if netname=='3V3' else [func])
 assert [t[1] for t in rear if 137<g(t,'at')[1]<139 and g(t,'at')[2]==y]==[source]
 strokes=sorted((g(t,'start')[1],g(t,'end')[1]) for t in lines if g(t,'start')[2]==g(t,'end')[2]==y)
 if netname=='PI_5V':
  assert strokes==[(126.72,127.85),(130.15,131.50),(134.18,135.42)]
 elif netname=='3V3':
  assert strokes==[(130.825,131.50),(134.18,135.42)]
 elif netname=='RF_EN':
  assert strokes==[(126.72,129.77),(132.37,135.42)]
 elif netname in ('NSS','ID_SD','ID_SC'):
  assert strokes==[(126.72,130.195),(131.945,135.42)]
 else:
  assert strokes==[(126.72,135.42)]
# Viewed from the back, JP2 rises to the centre of the JP1-to-SW stroke.
tee=[(g(t,'start')[1:],g(t,'end')[1:]) for t in lines if g(t,'start')[2]!=g(t,'end')[2]]
assert tee==[([130.825,91.38],[130.825,92.9])]
assert len(rear)==60 and len(lines)==25
rules=[t for t in lines if g(t,'start')[1]==115.692 and g(t,'end')[1]==148.882]
assert sorted(g(t,'start')[2] for t in rules)==[87.37,90.27,112.34]
assert not any('*' in t[1] for t in rear)
assert not any(v(t,'layer')=='B.SilkS' for f in fp.values() for t in kids(f,'fp_circle'))
print('All 14 rear rows checked against J1, Qwiic J2, the ID EEPROM, pull-ups and JP1/JP2 before the VCC switch.')
assert len({g(fp[r],'at')[2] for r in ['C4','R3','R2','R6','C5']})==1
assert math.isclose(g(fp['R2'],'at')[1]-g(fp['R3'],'at')[1],g(fp['R6'],'at')[1]-g(fp['R2'],'at')[1])
assert pts['R2.1'][0][1]==pts['R6.1'][0][1]
en_via,=[t for t in kids(pcb,'via') if v(t,'net')=='/RF_EN']
def routed(net,side):
 return unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]).buffer(v(t,'width')/2)
                     for t in kids(pcb,'segment') if v(t,'layer')==side and v(t,'net')==net])
en_back=routed('/RF_EN','B.Cu')
en_all=unary_union([routed('/RF_EN','F.Cu'),en_back,Point(g(en_via,'at')[1:3]).buffer(.325)])
assert en_all.disjoint(rails['PI_5V'])
for n in ['/PI_5V','/RF_VCC']:
 assert en_all.disjoint(routed(n,'F.Cu'))
assert en_all.disjoint(plane('SW_IN','F.Cu'))
# Keep the enable trace clear of the ground connection from C3 to U2.2.
p1,p2,p3=(pts['U2.'+str(i)][0] for i in (1,2,3))
mid=((p1[0]+p2[0])/2,p2[1])
stitch,=[t for t in kids(pcb,'via') if v(t,'net')=='/GND' and math.dist(g(t,'at')[1:3],mid)<.001]
assert ground.covers(Point(mid).buffer(v(stitch,'size')/2))
assert plane('GND','F.Cu').covers(LineString([pts['C3.2'][0],p2,mid]))
assert en_all.covers(Point((p2[0]+p3[0])/2,p2[1]))
assert en_all.distance(Point(p1))>1.5
print('Ground via centred between U2.1 and U2.2. Direct L1 ground from C3 to U2.2 and the via.')
print('RF_EN on BCM5, header pin 29. One via. No overlap with the L2 Pi supply or either L1 power route.')
# The EEPROM bypass connects directly to pin 8 with no via in between.
assert pts['C5.1'][0][1] == pts['U1.8'][0][1]
assert {n for pt,n in (pts['C5.1'],pts['U1.8'])} == {'/3V3'}
assert any(v(l,'net')=='/3V3' and v(l,'layer')=='F.Cu' and v(l,'width')>=.45 and
           {tuple(g(l,k)[1:]) for k in ('start','end')}=={pts['C5.1'][0],pts['U1.8'][0]}
           for l in kids(pcb,'segment'))
assert {r for r,(_,n) in pts.items() if n=='/WP'}=={'TP1.1','R6.2','U1.7'}
print('Direct U1.8 supply bypass and WP probe net checked.')

# Check both supply choices before the switch, including the cut channel.
assert pts['J1.2'][1]==pts['JP1.1'][1] and pts['J1.17'][1]==pts['JP2.1'][1]
assert v(fp['JP1'],'net_tie_pad_groups')=='1, 2' and not g(fp['JP2'],'net_tie_pad_groups')
assert not any('B.Paste' in g(p,'layers') for r in ['JP1','JP2'] for p in kids(fp[r],'pad'))
assert rails['3V3'].disjoint(Point(pts['J1.1'][0]).buffer(1))
rail1=routed('/3V3','F.Cu').union(plane('3V3','F.Cu'))
assert any(all(q.covers(Point(pt)) for pt in (pts['J1.1'][0],pts['J1.17'][0],pts['R1.1'][0],(137,82.25),(137,81.35),(137.9,82.25)))
           for q in getattr(rail1,'geoms',[rail1]))
for net,count in [('PI_5V',4),('SW_IN',5)]:
 group=[t for t in kids(pcb,'via') if v(t,'net')=='/'+net]
 assert len(group)==count
 for t in group:
  assert v(t,'drill')==.30 and v(t,'size')==.65
  pt=Point(g(t,'at')[1:3])
  for layer in ['In1.Cu','B.Cu']:assert plane(net,layer).covers(pt.buffer(.325))
  if net=='SW_IN' and pt.x>136:assert plane(net,'F.Cu').covers(pt.buffer(.325))
for z in kids(pcb,'zone'):
 for poly in kids(z,'filled_polygon'):
  assert Polygon([xy[1:3] for xy in kids(g(poly,'pts'),'xy')]).buffer(0).disjoint(box(130.10,82.48,130.70,84.40))
for signal in ('SDA','SCL'):
 pair=routed('/'+signal,'B.Cu')
 assert pair.distance(rails['PI_5V'])>.65
feed=plane('SW_IN','F.Cu')
assert feed.covers(box(138.20,86.275,139.35,86.80))
tracks=[t for t in kids(pcb,'segment') if v(t,'net') in ('/SW_IN','/RF_VCC')]
assert all(v(t,'layer')=='F.Cu' for t in tracks)
assert not any(v(t,'net')=='/RF_VCC' for t in kids(pcb,'via'))
print('J1.1 and J1.17 tied on L1. Four PI_5V vias, five SW_IN vias, cut channel and JP2 checked.')
assert {pts[k][0][1] for k in ('C5.1','U1.8')}=={86.9}
assert pts['J2.2'][0]==(164.8,107.2)
# Check the common 3.3 V rail above the two vertical ID pull-ups.
assert all(g(fp[r],'at')[3]==-90 for r in ('R4','R5'))
assert math.isclose(pts['R4.1'][0][0]-pts['R5.1'][0][0],2.10)
assert pts['R4.2'][0][1]==pts['R5.2'][0][1]==pts['TP1.1'][0][1]
assert pts['R5.2'][0][0]==pts['U1.6'][0][0]
assert pts['TP1.1'][0][0]==pts['U1.8'][0][0]
wp, = [t for t in kids(pcb,'gr_text') if t[1]=='WP' and v(t,'layer')=='F.SilkS']
wx,wy,angle = g(wp,'at')[1:]
assert angle==90 and wx==pts['TP1.1'][0][0] and wy<pts['TP1.1'][0][1]
assert g(fp['R6'],'at')[3]==90 and g(fp['R6'],'at')[2]==g(fp['C5'],'at')[2]
assert g(fp['R6'],'at')[1]<g(fp['C5'],'at')[1]
rail = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in kids(pcb,'segment')
                   if v(t,'net')=='/3V3' and v(t,'layer')=='F.Cu' and v(t,'width')>=.4])
assert rail.covers(LineString([pts['R5.1'][0],pts['R4.1'][0]]))
assert rail.covers(LineString([pts['R6.1'][0],(157.575,88.675),(158.175,88.075),(159.35,86.9),pts['C5.1'][0]]))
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
for pin,point in [('J2.2',(163.1,107.2)),('R4.1',mid),('R5.1',mid)]:
 assert any(tuple(g(t,'at')[1:])==point and v(t,'net')=='/3V3' for t in kids(pcb,'via'))
 assert any(v(t,'net')=='/3V3' and v(t,'layer')=='F.Cu' and v(t,'width')>=.4 and
            {tuple(g(t,key)[1:]) for key in ('start','end')}=={point,pts[pin][0]} for t in kids(pcb,'segment'))
# Match the actual pad centres, including the rotated 0805 and the radio land.
bank = ('C1.1','C2.1','C3.1','U2.1')
assert {pts[k][0][0] for k in bank} == {146.7156}
assert {pts[k][1] for k in bank} == {'/RF_VCC'}
assert all(pts[a][0][1]<pts[b][0][1] for a,b in zip(bank,bank[1:]))
assert g(fp['C4'],'at')[3] == 90 and pts['C4.2'][1]=='/GND'
assert pts['C4.2'][0][1]<pts['C4.1'][0][1] and pts['C4.2'][0][0]==pts['C4.1'][0][0]
assert pts['C4.1'][1]=='/RF_VCC' and pts['C4.1'][0][0]>pts['C3.1'][0][0]
assert pts['C4.1'][0][1]==pts['C5.2'][0][1] and pts['C4.2'][0][1]==pts['C5.1'][0][1]
assert {g(fp[r],'at')[2] for r in ('C4','C3','C6','C5')}=={87.85}
assert g(fp['U3'],'at')[3]==90 and g(fp['U3'],'at')[2]==g(fp['C2'],'at')[2]
assert g(fp['C6'],'at')[3]==180 and pts['U3.1'][0][0]==pts['C6.1'][0][0]
inputs = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in tracks if v(t,'net')=='/SW_IN'])
assert inputs.covers(LineString([pts['U3.1'][0],pts['C6.1'][0]]))
print('The input to U3 lines up with C6. C6, C3, C4 and C5 sit 17.85 mm from the top edge.')
legends = [t for t in kids(pcb,'gr_text') if v(t,'layer')=='F.SilkS' and t[1] in ('47uF','0.1uF','SW')]
assert len(legends)==4 and all(g(t,'at')[3]==90 for t in legends)
bulk_label, = [t for t in legends if t[1]=='47uF']
x,y = g(bulk_label,'at')[1:3]
assert y==g(fp['C6'],'at')[2] and x<min(pts['C6.1'][0][0],pts['C6.2'][0][0])
sw, = [t for t in legends if t[1]=='SW']
sx,sy = g(sw,'at')[1:3]
assert sx==g(fp['U3'],'at')[1] and sy<min(pts['U3.'+str(n)][0][1] for n in range(1,7))
assert math.isclose(g(fp['U3'],'at')[2]-sy,2.34)
print('SW centred above U3 at 90 degrees. Both rear switch rows marked SW.')
labels = [g(t,'at')[1:3] for t in legends if t[1]=='0.1uF']
assert all(y<pts['C4.2'][0][1] for x,y in labels)
assert len(labels)==2 and labels[0][1]==labels[1][1]
assert {x for x,y in labels}=={g(fp[c],'at')[1] for c in ('C4','C5')}
# A straight path through the bulk pads feeds VCC. C4 connects on a short branch.
supply = [t for t in tracks if v(t,'net')=='/RF_VCC']
trunk = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in supply if v(t,'width')>=1.15])
assert trunk.covers(LineString([pts[r][0] for r in bank]))
# Pin 5 (QOD) joins pin 6 (OUT) in a masked copper fill, with separate paste apertures.
output=plane('RF_VCC','F.Cu')
p6,p5=(pts[k][0] for k in ('U3.6','U3.5'))
out_mid=(round((p5[0]+p6[0])/2,6),p6[1])
assert output.geom_type=='Polygon' and rails['3V3'].covers(output) and en_all.disjoint(output)
# Take the actual inner rectangles of the two rounded pads, excluding the corners.
def pad_centre_strip(pad):
 assert g(pad,'at')[-1] == 90
 length,width=g(pad,'size')[1:]
 x,y=pts['U3.'+pad[1]][0]
 inset=width*v(pad,'roundrect_rratio')
 return box(x-width/2,y-length/2+inset,x+width/2,y+length/2-inset)
output_pads=unary_union([pad_centre_strip(pad) for pad in kids(fp['U3'],'pad') if pad[1] in ('5','6')])
assert output.union(output_pads).covers(box(out_mid[0]-.5,out_mid[1]-.40,out_mid[0]+.5,out_mid[1]+.40))
assert output.covers(LineString([p6,p5])) and output.intersects(trunk)
neck=unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in supply
                  if v(t,'width')>=1.0 and g(t,'start')[1]<pts['C1.2'][0][0]])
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
# Check a 0.50 mm connected ground path above C1, through both diagonal gaps.
corridor=LineString([(140.8,78.4),(141.015,78.4),(142.715,76.70),
                     (144.735,76.70),(146.11,78.075),(147.52,78.075)])
top_ground=plane('GND','F.Cu')
assert top_ground.covers(corridor.buffer(.25))
pin25=Point(pts['J1.25'][0])
local=top_ground.union(pin25.buffer(.85)).intersection(box(139,73,150.5,80))
assert any(p.covers(corridor) and p.covers(pin25) for p in getattr(local,'geoms',[local]))
assert not any(t[1]=='RF EN' and v(t,'layer')=='F.SilkS' for t in kids(pcb,'gr_text'))
print('Continuous 0.50 mm L1 ground path verified above C1, connected to J1.25.')
assert trunk.bounds[1] < pts['C1.1'][0][1]-1.35
branch = unary_union([LineString([g(t,'start')[1:],g(t,'end')[1:]]) for t in supply if v(t,'width')==1.0])
join = (pts['U2.1'][0][0],pts['U2.1'][0][1]-1.65)
assert trunk.covers(Point(join))
assert branch.covers(LineString([join,(round(join[0]+1.70,5),round(join[1]-1.70,5)),pts['C4.1'][0]]))
# The two spare capacitor boxes share the same vertical label offset.
offset = .70
label_x = set()
for cap in ('C3','C2','C1'):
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
 assert len(boxes)==int(cap in ('C2','C1'))
 for frame in boxes:
  assert math.isclose(g(frame,'start')[1]-lx,offset)
  assert v(g(frame,'stroke'),'width')==.15
assert len(label_x)==1
print('C3, C2 and C1 labels form a vertical column. C2 and C1 have matching outline offsets.')
print('The 5 V pad centres of C1, C2 and C3 align with U2.1 at x = %.4f mm.' % (pts['U2.1'][0][0]-86.5))
print('C4 sits beside C3. C4 and C5 have matching pad rows and aligned legends.')
for r in ('C3','C6','C2','C1'):
 spare = r in ('C2','C1')
 val = '47 uF / 16 V'
 assert next(t[2] for t in kids(fp[r],'property') if t[1]=='Value') == val
 assert pts[r+'.1'][1] == ('/SW_IN' if r=='C6' else '/RF_VCC') and pts[r+'.2'][1]=='/GND'
 assert (s.Symbol('dnp') in g(fp[r],'attr'))==spare
 assert (r in {a['Ref'] for a in placements}) != spare
 for pad in kids(fp[r],'pad'):
  assert g(pad,'size')[1:]==[1.15,2.7]
  assert {'F.Cu','F.Mask'} <= set(g(pad,'layers')[1:])
  assert ('F.Paste' in g(pad,'layers')) != spare
print('C3 and C6 fitted with 47 uF. C1 and C2 have parallel bare lands, no stencil apertures or placements.')
