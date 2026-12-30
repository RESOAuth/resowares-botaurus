"""Check the filled option against the stock board. Requires sexpdata and Shapely 2."""
import sexpdata as sx
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
from generate import HERE, BASE, NAME, GROUPS, BULKHEADS, WALL, LAYERS, kids, get, val
from collections import Counter
from strip import TABS,SOCKET,HALF_PITCH,OUTER,INNER,GAP,DEPTH

def load(folder):
    return sx.loads((folder/(NAME+'.kicad_pcb')).read_text())
def layer_fill(b,layer,net):
    return unary_union([Polygon([t[1:3] for t in kids(get(p,'pts'),'xy')]).buffer(0)
                        for z in kids(b,'zone') if val(z,'net')==net
                        for p in kids(z,'filled_polygon') if val(p,'layer')==layer])
def signatures(b,k):
    return Counter(sx.dumps(item) for item in kids(b,k) if val(item,'net')!='/GND')

b=load(HERE)
base=load(BASE)
for name in ['segment','via','arc']:
    assert signatures(b,name)==signatures(base,name)
print('All signal and supply tracks and vias match the stock PI.')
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
        assert layer_fill(b,layer,n).intersection(gap).area<1e-8
for v in kids(b,'via'):
    assert val(v,'at')-val(v,'size')/2>105
print('All plane fills and vias clear both bridges.')
def fp(ref):
    return next(f for f in kids(b,'footprint') if get(f,'property')[2]==ref)

mount=fp('MH1')
hole=kids(mount,'pad')
assert len(hole)==1 and str(hole[0][2])=='np_thru_hole' and val(hole[0],'drill')==2.75
assert get(mount,'at')[1:3]==[105-GAP-DEPTH/2,98]
print('One centred M2.5 mounting hole, 2.75 mm unplated.')
def pos(f,pad):
    return tuple(round(a+c,5) for a,c in zip(get(f,'at')[1:3],get(pad,'at')[1:3]))

def segment(s):
    return LineString([get(s,k)[1:3] for k in ('start','end')])

links=[s for s in kids(b,'segment') if segment(s).intersects(gap) and segment(s).intersection(gap).length>0.01]
assert len(links)==2
assert len([s for s in kids(b,'zone') if get(s,'keepout')[1] is not None and str(val(s,'name')).endswith('centre clearance')])==2
for i,y in enumerate(GROUPS):
    yy=round(70+y,4)
    tab=78+TABS[i]
    s=next(s for s in links if abs(get(s,'start')[2]-tab)<.001)
    assert (val(s,'layer'),val(s,'net'),val(s,'width'))==('B.Cu','/GND',.2)
    path=segment(s)
    assert abs(path.intersection(gap).length-GAP)<.001
    mb=fp(f'MB{i+1}')
    assert len(kids(mb,'pad'))==4
    holes=[Point(pos(mb,p)).buffer(val(p,'drill')/2,quad_segs=64) for p in kids(mb,'pad')]
    bridge=path.buffer(val(s,'width')/2)
    drill=min(bridge.distance(h) for h in holes)
    assert abs(drill-.325)<.001
    assert all(str(p[2])=='np_thru_hole' for p in kids(mb,'pad'))
    mask=next(r for r in kids(b,'gr_rect') if val(r,'layer')=='B.Mask' and abs(get(r,'start')[2]-tab)<.23)
    cut=box(*get(mask,'start')[1:3],*get(mask,'end')[1:3])
    assert abs(cut.intersection(bridge).area-.152)<.0001
    assert min(cut.distance(h) for h in holes)>.20
    print(f'Tab {i+1}   GND only on L4, {drill:.3f} mm to drill, 0.76 x 0.20 mm exposed.')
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
    assert all(not layer_fill(b,'F.Cu',n).intersects(lane) for n in ('/GND','/PI_5V','/RF_5V'))
    assert all(segment(t).distance(lane)>val(t,'width')/2 for t in kids(b,'segment') if val(t,'layer')=='F.Cu')
    assert all(Point(*get(t,'at')[1:3]).distance(lane)>val(t,'size')/2 for t in kids(b,'via'))
    print(f'Pair {i+1}   5.08 mm eye pitch, 5.65 mm land pitch, front centre lane clear.')
print('Four ground pins total after separation. No centre electrical connection.')

print(f"Trimmed strip 40 x 16.5 mm. Socket centres {2*HALF_PITCH:.2f} mm apart. Outer R{OUTER}, inner R{INNER}.")
