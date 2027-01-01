"""Check the saved PI breakaway. Requires sexpdata and Shapely 2."""
import sexpdata as sx
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
from pathlib import Path
from strip import CENTRES, LAYERS, kids
HERE=Path(__file__).resolve().parents[2]/'design'
NAME='RESOWares-Botaurus-PI'
GROUPS=(12.76,43.24)
BULKHEADS=tuple(8+c for c in CENTRES)
WALL=-2
def get(n,k):return next(iter(kids(n,k)),[None,None])
def val(n,k):return get(n,k)[1]
from collections import Counter
from strip import TABS,SOCKET,HALF_PITCH,OUTER,INNER,GAP,DEPTH

def load(folder):
    return sx.loads((folder/(NAME+'.kicad_pcb')).read_text())
def layer_fill(b,layer,net):
    return unary_union([Polygon([t[1:3] for t in kids(get(p,'pts'),'xy')]).buffer(0)
                        for z in kids(b,'zone') if val(z,'net')==net
                        for p in kids(z,'filled_polygon') if val(p,'layer')==layer])
b=load(HERE)
by_layer={l:layer_fill(b,l,'/GND') for l in LAYERS}
for x in [105+WALL-SOCKET]:
    for y in BULKHEADS:
        centre=Point(x,70+y)
        ring=centre.buffer(5.22,quad_segs=128).difference(centre.buffer(3.82,quad_segs=128))
        for layer in ('F.Cu','B.Cu'):
            assert by_layer[layer].covers(ring),layer
print('Both washer contacts have solid GND under the front and rear mask openings.')
gap=box(105+WALL,70,105,126)
for layer in LAYERS:
    for n in {val(z,'net') for z in kids(b,'zone')}:
        if n!='/GND':assert layer_fill(b,layer,n).intersection(gap).area<1e-8
for v in kids(b,'via'):
    assert val(v,'at')-val(v,'size')/2>105
print('Signal and supply nets and vias clear both tabs.')
def fp(ref):
    return next(f for f in kids(b,'footprint') if get(f,'property')[2]==ref)

mount=fp('MH1')
hole=kids(mount,'pad')
assert len(hole)==1 and str(hole[0][2])=='np_thru_hole' and val(hole[0],'drill')==3.3
assert get(mount,'at')[1:3]==[105-GAP-DEPTH/2,98]
print('One centred M3 mounting hole, 3.3 mm unplated.')
def pos(f,pad):
    return tuple(round(a+c,5) for a,c in zip(get(f,'at')[1:3],get(pad,'at')[1:3]))

def segment(s):
    return LineString([get(s,k)[1:3] for k in ('start','end')])

links=[s for s in kids(b,'segment') if segment(s).intersects(gap) and segment(s).intersection(gap).length>0.01]
assert not links
assert len([s for s in kids(b,'zone') if get(s,'keepout')[1] is not None and str(val(s,'name')).endswith('centre clearance')])==2
for i,y in enumerate(GROUPS):
    yy=round(70+y,4)
    tab=78+TABS[i]
    mb=fp(f'MB{i+1}')
    assert len(kids(mb,'pad'))==4
    holes=[Point(pos(mb,p)).buffer(val(p,'drill')/2,quad_segs=64) for p in kids(mb,'pad')]
    assert all(str(p[2])=='np_thru_hole' for p in kids(mb,'pad'))
    assert not any(val(r,'layer') in ('B.Mask','F.Mask') and
                   gap.intersects(box(*get(r,'start')[1:3],*get(r,'end')[1:3])) for r in kids(b,'gr_rect'))
    for layer in LAYERS:
        plane=by_layer[layer]
        section=plane.intersection(LineString([(104,tab-2.25),(104,tab+2.25)]))
        assert section.geom_type=='LineString' and abs(section.length-.23)<1e-5
        assert plane.covers(box(101.8,tab-.11,106.2,tab+.11))
        assert min(plane.distance(h) for h in holes) >= .30999
    print(f'Tab {i+1}   Continuous GND on all four layers. 0.23 mm necks, 0.31 mm to drills. No cut windows.')
    # Ground eyes and straddle legs. No solder paste and no centre pad.
    for group,centre in ((i+1,109.6),(i+3,round(105-GAP-2.54,5))):
        obj=fp(f'MP{group}')
        pads=kids(obj,'pad')
        assert all(val(p,'net')=='/GND' and 'F.Paste' not in get(p,'layers') for p in pads)
        eyes=[p for p in pads if str(p[2])=='thru_hole']
        assert len(eyes)==2 and all(val(p,'drill')==1.05 for p in eyes)
        assert sorted(pos(obj,p) for p in eyes)==[(centre,round(yy+d*2.54,5)) for d in (-1,1)]
        if group>2:
            assert len(pads)==6
            for face in ('F','B'):
                feet=[p for p in pads if face+'.Cu' in get(p,'layers')]
                assert len(feet)==2 and {str(p[3]) for p in feet}=={'custom','roundrect'}
                assert all(face+'.Mask' in get(p,'layers') for p in feet)
            continue
        assert len(pads)==6
        for side in ('F.Cu','B.Cu'):
            feet=[p for p in pads if side in get(p,'layers')]
            assert sorted(pos(obj,p) for p in feet)==[(107.5,round(yy+d*2.825,5)) for d in (-1,1)]
            assert all(get(p,'size')[1:3]==[4.2,1.35] for p in feet)
    lane=box(105,yy-1.1999,110.6999,yy+1.1999)
    # The masked tab can touch the x=105 boundary, never enter the lane.
    assert all(layer_fill(b,'F.Cu',n).intersection(lane).area == 0 for n in ('/GND','/PI_5V','/RF_5V'))
    assert all(segment(t).distance(lane)>val(t,'width')/2 for t in kids(b,'segment') if val(t,'layer')=='F.Cu')
    assert all(Point(*get(t,'at')[1:3]).distance(lane)>val(t,'size')/2 for t in kids(b,'via'))
    print(f'Pair {i+1}   5.08 mm eye pitch, 5.65 mm land pitch, front centre lane clear.')
print('Four ground pins total after separation. No centre electrical connection.')

print(f"Trimmed strip 40 x 16.5 mm. Socket centres {2*HALF_PITCH:.2f} mm apart. Outer R{OUTER}, inner R{INNER}.")
