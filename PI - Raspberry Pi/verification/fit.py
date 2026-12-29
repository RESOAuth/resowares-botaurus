"""Optional CadQuery check of J2, U1 and the nominal cable exit above the illustrative Pi 5."""
from pathlib import Path
import os, math
import cadquery as cq
import sexpdata as s
root=Path(__file__).resolve().parents[1]
pcb=s.loads(next((root/'design').glob('*.kicad_pcb')).read_text())
def kids(o,k):
 return [x for x in o if isinstance(x,list) and x and str(x[0])==k]
def child(o,k):
 return next(iter(kids(o,k)))
fp={next(p[2] for p in kids(o,'property') if p[1]=='Reference'):o for o in kids(pcb,'footprint')}
x0,y0=child(fp['H1'],'at')[1:3]
def body(ref):
 item=fp[ref]
 x,y,*a=child(item,'at')[1:]
 model=child(item,'model')
 path=os.path.expandvars(model[1])
 assert child(child(model,'offset'),'xyz')[1:]==[0,0,0]
 obj=cq.Compound.makeCompound(cq.importers.importStep(path).vals())
 return obj.rotate((0,0,0),(0,0,1),a[0] if a else 0).translate((x-x0,y0-y,0))
u=body('U1')
j=body('J2')
base=cq.Compound.makeCompound(cq.importers.importStep(str(root/'docs/fit/Pi-5-envelope.step')).vals())
# The carrier's upper surface is z=0. Sweep 25 mm from the board edge in +X.
# The optional plug path is a design allowance, not a mating part model.
test=cq.Workplane('XY').box(25,8,4,centered=(False,True,False)).translate((child(fp['H2'],'at')[1]+3.5-x0,y0-child(fp['J2'],'at')[2],0)).val()
assert abs(test.BoundingBox().xmin-61.5)<1e-5 and abs(test.Center().y+14.5)<1e-5
print('v0.1 CAD check using nominal 16 mm spacing and the simplified Pi 5 reference.')
for n,a,b in [('J2 to U1, including leads',j,u),('J2 to Pi 5 model',j,base),('Straight 25 x 8 x 4 mm exit volume at carrier top height to Pi 5 model',test,base)]:
 dist=a.distance(b)
 assert dist>.1
 print(f'{n}   {dist:.2f} mm')
print('Dimensions are nominal. Physical plug fit, cable bend and manufacturing tolerances remain unverified.')
