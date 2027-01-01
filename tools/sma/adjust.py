"""Reuse the PI metalwork in the nominal mounting positions, transforming to XQ and OL coordinates."""
import os,sys
from pathlib import Path
from math import hypot
root=Path(os.environ.get('R',Path(__file__).resolve().parents[2]))
pi=next(root.glob('PI - *'))/'docs'/'sma'
sys.path.insert(0,str(pi))
# Load just the component definition section. No writes to the original PI project.
src=(pi/'assembly.py').read_text().split("make_edge(component['edge'])")[0]
src=src.replace("cq.exporters.export(plate,str(here/'SMA-strip-trimmed.step'))","")
# Keep the upright inner face at 2.60 mm outside the carrier, retaining 1 mm of pin for solder.
src=src.replace('(-4.1,-24.5,-1.27)', '(-4.1-extra,-24.5,-1.27)').replace('block(-2.64,pos,8.12,', 'block(-2.64-extra/2,pos,8.12+extra,')
for name,depth,md in [('XQ',3.25,21.87),('OL',3.25,21.87)]:
    extra=2.60-(.60+4.60-depth)
    exec(compile(src,'pi_parts','exec'))
    make_edge(component['edge'])
    base=next(root.glob(name+' - *'))
    radio=cq.Compound.makeCompound(cq.importers.importStep(str(base/'design/3D/NiceRF-39x21.step')).vals()).translate((20,md,0))
    screws=cq.Compound.makeCompound([cyl(x,8.2,3.5,-4,7.25).val() for x in (3.5,36.5)])
    def fit(obj,mode='up'):
        offset=0 if mode=='edge' else depth-4.6
        return obj.rotate((0,0,0),(0,0,1),90).translate((-4.5,3.5+offset,0))
    up=fit(component['up'].toCompound())
    edge=fit(component['edge'].toCompound(),'edge')
    hardware=fit(erect(WP(obj=cq.Compound.makeCompound(metal))).val())
    pins=fit(cq.Compound.makeCompound(header))
    print(name,flush=True)
    for label,a,b in [('Strip headers to radio',pins,radio),('Upright metal to radio',hardware,radio),('Upright hardware to M3 courtyard envelopes',up,screws),('Edge jacks to radio',edge,radio),('Edge jacks to M3 courtyard envelopes',edge,screws)]:
        dist=a.distance(b)
        print(' ',label,round(dist,3),'mm',flush=True)
        assert dist>.15
    print('  Inner strip face beyond board edge',round(.6+4.6-depth+extra,3),'mm')
    print('  4 mm ground legs to drill, signed',round(depth-.525-4,3),'mm',flush=True)
    for mode in ['edge','up']:
        ass=component[mode]
        # Convert PI hardware to the carrier radio-centre datum for temporary render scenes.
        loc=cq.Location(cq.Vector(-24.5,3.5-md+(0 if mode=='edge' else depth-4.6),0),cq.Vector(0,0,1),90)
        out=cq.Assembly()
        out.add(ass,loc=loc)
        out.save(name+'-'+mode+'.step')
