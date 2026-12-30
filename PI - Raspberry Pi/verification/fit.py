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
 path=os.path.expandvars(model[1].replace("${KIPRJMOD}",str(root/"design")))
 assert child(child(model,'offset'),'xyz')[1:]==[0,0,0]
 obj=cq.Compound.makeCompound(cq.importers.importStep(path).vals())
 return obj.rotate((0,0,0),(0,0,1),a[0] if a else 0).translate((x-x0,y0-y,0))
u=body('U1')
j=body('J2')
# Use the rotated STEP envelope to check the package edge against both holes.
edge = u.BoundingBox().xmax
for hole in ('H2','H3'):
 assert abs(edge - (child(fp[hole],'at')[1] - x0)) < .001, (hole,edge)
base=cq.Compound.makeCompound(cq.importers.importStep(str(root/'docs/fit/Pi-5-envelope.step')).vals())
# The carrier's upper surface is z=0. Sweep 25 mm from the board edge in +X.
# The optional plug path is a design allowance, not a mating part model.
test=cq.Workplane('XY').box(25,8,4,centered=(False,True,False)).translate((child(fp['H2'],'at')[1]+3.5-x0,y0-child(fp['J2'],'at')[2],0)).val()
assert abs(test.BoundingBox().xmin-61.5)<1e-5 and abs(test.Center().y+27.4)<1e-5
print('v0.1 CAD check using nominal 16 mm spacing and the simplified Pi 5 reference.')
print('Right edge of the U1 body on the H2 and H3 centreline, %.2f mm from the left carrier edge.' % (edge + 3.5))
for n,a,b in [('J2 to U1, including leads',j,u),('U1 to C4',u,body('C4')),('U1 to R5',u,body('R5')),('U1 to R6',u,body('R6')),('R4 to R5',body('R4'),body('R5')),('C1 to R3',body('C1'),body('R3')),('R3 to R2',body('R3'),body('R2')),('R2 to R6',body('R2'),body('R6')),('R6 to C4',body('R6'),body('C4')),('J2 to Pi 5 model',j,base),('Straight 25 x 8 x 4 mm exit volume at carrier top height to Pi 5 model',test,base)]:
 dist=a.distance(b)
 assert dist>.1
 print(f'{n}   {dist:.2f} mm')
# Test the maximum population, including the two optional 1210 bodies.
from itertools import combinations
bank={ref:body(ref) for ref in ('U3','C1','C2','C3','C5','C6','U2')}
gap,r1,r2=min((a.distance(b),r,s) for (r,a),(s,b) in combinations(bank.items(),2))
assert gap > .1, (gap,r1,r2)
print(f'Minimum spacing across U3, C1, C2, C3, C5, C6 and U2 including optional bodies   {gap:.2f} mm ({r1} to {r2})')
print('Dimensions are nominal. Physical plug fit, cable bend and manufacturing tolerances remain unverified.')
