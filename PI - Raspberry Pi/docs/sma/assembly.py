"""Local SMA mounting study. CadQuery, units in mm relative to PI H1."""
import cadquery as cq
from pathlib import Path
from strip import INNER, OUTER, SOCKET, HALF_PITCH, DEPTH, MOUNT_DRILL, GAP, END_PROFILE, LAND_WIDTH, LAND_START, LAND_PITCH
import os,sys,math,warnings
warnings.filterwarnings('ignore')
from cadquery import Workplane as WP
here=Path(__file__).resolve().parent
E=here.parents[1]
gold='#e2b754';brass='#c68d33';mask='#172a31';steel='#bec3c5';black='#252930'
component={name:cq.Assembly(name=name) for name in ('flat','up','edge','flat-ants','up-ants','edge-ants')}
stripholes=(-15.24,15.24)
def cyl(x,y,r,z,h):return WP('XY').circle(r).extrude(h).translate((x,y,z))
def block(x,y,dx,dy,z,h):return WP('XY').box(dx,dy,h,centered=(True,True,False)).translate((x,y,z))
def flat(x,y):return cyl(x,y,3.25,-1,4).cut(block(x-5.75,y,6,10,-1,4))
def tube(x,y,R,r,z,h):return WP('XY').circle(R).circle(r).extrude(h).translate((x,y,z))
def hexbody(x,y,z,h):return WP('XY').polygon(6,16/math.sqrt(3)).extrude(h).edges('not |Z').chamfer(.145).translate((x,y,z))
def put(target,obj,col):
 component[target].add(obj,color=cq.Color(col))
def erect(obj):
 # local X is distance from the trimmed edge. Local Z points away from the Pi.
 return obj.rotate((0,0,0),(0,1,0),-90).translate((-4.1,-24.5,-1.27))
def hardware(obj,col):
 # Flip X without inverting Z. Y also flips, swapping identical sockets.
 put('up',erect(obj),col)
 put('flat',obj.rotate((0,0,0),(0,0,1),180).translate((-3.5-GAP,-24.5,-1.6)),col)
plate=block(8.25,0,16.5,40,0,1.6).edges('|Z and >X').fillet(OUTER).edges('|Z and <X').fillet(INNER)
plate=plate.cut(cyl(DEPTH/2,0,MOUNT_DRILL/2,-1,4))
def finger(y,k,z):
 # The same two hand-solder lands as the shared KiCad footprint.
 if y*k>0:
  side=1 if y>0 else -1
  part=WP('XY').polyline([(d,side*(20-t)) for d,t in END_PROFILE]).close().extrude(.035).translate((0,0,z))
 else:
  length=2.54-LAND_START
  part=block(LAND_START+length/2,y+math.copysign(LAND_PITCH/2,k),length,LAND_WIDTH,z,.035).edges('|Z').fillet(LAND_WIDTH*.07)
 return part.union(tube(2.54,y+k,.925,.525,z,.035)).cut(cyl(2.54,y+k,.525,-1,4))
for y in stripholes:
 for k in (-2.54,2.54):
  plate=plate.cut(cyl(2.54,y+k,.525,-1,4))
  for z in (-.035,1.6):put('up',erect(finger(y,k,z)),gold)
  put('up',erect(tube(2.54,y+k,.525,.49,0,1.6)),gold)
for y in (-HALF_PITCH,HALF_PITCH):plate=plate.cut(flat(SOCKET,y))
assert plate.val().isValid()
cq.exporters.export(plate,str(here/'SMA-strip-trimmed.step'))
put('up',erect(plate),mask)
header=[]
for v in stripholes:
 y=-24.5+v
 # Centre pin removed from 1x03 right-angle header, 1.50 mm to moulding and 1.27 mm horizontal centre.
 ins=block(-1.67,y,2.54,7.62,0,2.54).edges('|X').chamfer(.20)
 for d in (-2.54,2.54):
  pos=y+d
  ins=ins.cut(block(-1.67,pos,3,.65,.945,.65))
  pin=block(1.10,pos,.64,.64,-3,4.59).union(block(-2.64,pos,8.12,.64,.95,.64))
  # Trim the 6 mm mating tail, leaving 1 mm through the strip.
  put('up',pin,gold)
  put('up',cyl(1.10,pos,.79,0,.2),steel)
  put('up',erect(cyl(2.54,v+d,.77,1.62,.26)),steel)
  header.append(pin.val())
 header.append(ins.val())
 put('up',ins,black)
metal=[]
for y in (-HALF_PITCH,HALF_PITCH):
 x=SOCKET
 for z in (-.035,1.60):put('up',erect(tube(x,y,5.22,3.82,z,.035)),gold)
 def fitting(s,col):
  hardware(s,col)
  metal.append(s.val())
 fitting(hexbody(x,y,-2.635,2.60),brass)
 fitting(tube(x,y,5.1,3.17,1.635,.48),gold)
 fitting(hexbody(x,y,2.115,2).cut(cyl(x,y,3.14,2,2.4)),gold)
 fitting(cyl(x,y,2.87,1.6,9.8).cut(cyl(x,y,2.34,8.55,3.3)),brass)
 for k in range(10):
  z=4.05+k*(25.4/36)
  ridge=WP('XZ').polyline([(2.865,z),(3.175,z+.20),(3.175,z+.335),(2.865,z+.54)]).close().revolve()
  hardware(ridge.translate((x,y,0)),gold)
 fitting(tube(x,y,2.32,.72,8.55,.9),'#fcf8e8')
 fitting(tube(x,y,.695,.49,8.55,.96),gold)
 fitting(cyl(x,y,.49,8.55,.03),black)
 # Conservative illustrative straight stem and heat-shrink. No flexible lead.
 fitting(cyl(x,y,1.56,-9.2,6.565),gold)
 fitting(cyl(x,y,1.35,-17,7.8),black)
 fitting(cyl(x,y,1.45,-10.1,.9),black)
# Keep components and aerials as separate STEP assemblies for matching renders.
from aerials import make_edge, make_antennas
make_edge(component['edge'])
for variant in ('edge','up','flat'):
 make_antennas(component[variant+'-ants'],variant)
for name,ass in component.items():
 ass.save(name+'.step')
def compound(objs): return cq.Compound.makeCompound(objs)
def read(path):return compound(cq.importers.importStep(str(path)).vals())
radio=read(E/'design/3D/NiceRF-39x21.step').rotate((0,0,0),(0,0,1),-90).translate((22.5,-29,0))
pi=read(E/'docs/fit/Pi-5-envelope.step')
upright=erect(WP(obj=compound(metal))).val()
lay=compound(metal).rotate((0,0,0),(0,0,1),180).translate((-3.5-GAP,-24.5,-1.6))
print('Nominal distances in mm, using approximate hardware and 17 mm straight rear allowance.')
for label,a,b in [('Upright fittings to headers',upright,compound(header)),('Upright fittings to module',upright,radio),('Upright strip to module',erect(plate).val(),radio),('Upright assembly to Pi model',component['up'].toCompound(),pi),('Flat fittings to Pi model',lay,pi),('Flat fittings to module',lay,radio)]:
 distance=a.distance(b)
 print(label,round(distance,3))
 assert distance>.15

print('Outer header centre spacing 5.08 mm. Inboard carrier drill centres 4.60 mm from edge.')
print('Edge-mount geometry is illustrative, based on the 1.6 mm MLD drawing.')
for name in ['edge','flat','up']:
 parts=component[name].toCompound()
 aerials=component[name+'-ants'].toCompound()
 for what,other in [('Pi',pi),('radio',radio)]:
  d=aerials.distance(other)
  assert d>.20
  print(f'{name} antenna pair to {what}   {d:.2f} mm')
 if name=='edge':
  print('Edge sockets to NiceRF   %.3f mm'%parts.distance(radio))
  assert parts.distance(radio)>1.8
