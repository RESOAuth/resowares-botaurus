"""Upright alternative. Four straight pins sit against the inner strip face.
Dimensions in mm. Run in a scratch folder with CadQuery. External cables omitted.
"""
import os,sys
from pathlib import Path
import cadquery as cq
from cadquery import Workplane as WP
root=Path(os.environ.get('R',Path(__file__).resolve().parents[2]))
s=next(root.glob('PI - *'))/'docs/sma'
sys.path.insert(0,str(s))
from strip import PINS,SOCKET,HALF_PITCH
# Same trimmed board, contacts and bulkheads as the right-angle model, in strip coordinates.
source=(s/'assembly.py').read_text()
preamble=source.split('def erect(')[0]
core=source[source.index('plate=block('):source.index('header=[]')]
core=core.replace("cq.exporters.export(plate,str(here/'SMA-strip-trimmed.step'))","")
sockets=source[source.index('metal=[]'):source.index('# Keep components')]
def erect(part): return part
def hardware(part,colour): put('up',part,colour)
exec(compile(preamble+core+sockets,"strip_parts","exec"))
def read(f): return cq.Compound.makeCompound(cq.importers.importStep(str(f)).vals())
lift=5.0
row=3.25
post=.64
top=lift+3.5
bottom=-2.6
def place(obj,d,l):
    return obj.rotate((0,0,0),(0,1,0),-90).rotate((0,0,0),(0,0,1),90).translate((0,d-post/2-.035,l))
def model(d):
    ass=cq.Assembly()
    tr=cq.Location(cq.Vector(0,d-post/2-.035,lift),cq.Vector(0,0,1),90)*cq.Location(cq.Vector(0,0,0),cq.Vector(0,1,0),-90)
    ass.add(component['up'],loc=tr)
    for x in PINS:
        a=x-20
        pin=block(a,d,post,post,bottom,top-bottom).edges('>Z or <Z').chamfer(.07)
        ass.add(pin,color=cq.Color('#d8a03c'))
        annulus=tube(a,d,.78,.49,-1.86,.26)
        ass.add(annulus,color=cq.Color(steel))
        # Small side fillets above the PTH and along the wider margin of the land.
        sign=1 if (a<0)==(abs(a)>15) else -1
        fillet=WP('XY').polyline([(a-sign*.32,d-.32),(a-sign*.32,d+.04),(a-sign*.58,d-.32)]).close().extrude(.91).translate((0,0,lift+1.05))
        ass.add(fillet,color=cq.Color(steel))
    return ass
def report():
    print('Straight 0.64 mm square pins, nominal length %.2f mm, %.2f mm from carrier top to trimmed strip edge.'%(top-bottom,lift))
    print('Nominal CAD with generic 17 mm backs. No coax, plugs, antenna load or tolerances included.')
    for name in ['XQ','OL','PI']:
        pi=name=='PI'; base=next(root.glob(name+' - *'))
        d=4.60 if pi else row
        md=26 if pi else 21.87
        radio=read(base/'design/3D/NiceRF-39x21.step').translate((0,md,0))
        ass=model(d)
        body=ass.toCompound()
        hardware=place(cq.Compound.makeCompound(metal),d,lift)
        for x in PINS:
            pt=cq.Vector(x-20,d,2.5)
            assert any(solid.isInside(pt) for solid in body.Solids())
        low=place(plate.val(),d,0)
        overlap=low.intersect(radio).Volume()
        clearance=body.distance(radio)
        assert clearance>.4
        print(name,'strip at zero lift intersects radio by %.3f mm3. Raised assembly to bare radio %.3f mm.'%(overlap,clearance))
        if not pi:
            assert overlap>0
            library=Path(os.environ['KICAD10_3DMODEL_DIR'])/'Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x08_P2.54mm_Vertical.step'
            h=read(library)
            hdr=cq.Compound.makeCompound([h.translate((x,34.44 if name=='XQ' else 31.27,0)) for x in [-13.97,13.97]])
            screw=cq.Compound.makeCompound([cyl(x,8.2,3.5,-4,7.25).val() for x in [-16.5,16.5]])
            print('  Assembly to M3 courtyard envelope %.3f mm. Bulkheads to optional upright headers %.3f mm.'%(body.distance(screw),hardware.distance(hdr)))
            assert body.distance(screw)>.2 and hardware.distance(hdr)>.2
        if name=='XQ':
            step=cq.Assembly()
            step.add(ass,loc=cq.Location(cq.Vector(0,-md,0)))
            step.save('XQ-straight.step')
if __name__=='__main__':report()
