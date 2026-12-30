import cadquery as cq
import os
from pathlib import Path
fp=Path(os.environ['KICAD10_3DMODEL_DIR'])/'Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x08_P2.54mm_Vertical.step'
def load(src): return cq.Compound.makeCompound(cq.importers.importStep(str(src)).vals())
h=load(fp)
print('Radio header aligned to drilled positions, Y range',h.BoundingBox().ymin,h.BoundingBox().ymax,'Z max',h.BoundingBox().zmax,flush=True)
# Flip the actual through-hole headers to the rear of 1.6 mm boards.
rear=h.rotate((0,0,0),(0,1,0),180).translate((0,0,-1.6))
for n,d,t in [('XQ',21.87,34.44),('OL',21.87,31.27)]:
    assembly=load(n+'-up.step').translate((20,d,0))
    for part,facing,offset in [(rear,'Breadboard',0),(h,'Optional front',0),(h,'Optional front',1.55)]:
        headers=cq.Compound.makeCompound([part.translate((x,t,0)) for x in [6.03,33.97]])
        u=assembly.translate((0,-offset,0))
        print(n,facing,'at',2.6+offset,'mm. Gap',round(u.distance(headers),3),'mm, overlap volume',round(u.intersect(headers).Volume(),4),'mm3',flush=True)
        if part is rear or offset: assert u.distance(headers)>.2
