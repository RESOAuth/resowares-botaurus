"""Check the saved options. Run after copper refill with Python, sexpdata and Shapely 2."""
from pathlib import Path
import math,sys,os
from collections import Counter
import sexpdata as sx
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
from generate import kids,g,v,ref
ROOT=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[2])
sys.path.insert(0,str(next(ROOT.glob('PI - *'))/'options/SMA'))
from strip import INNER,TABS,CENTRES,SOCKET,GAP,DEPTH,WIDTH,PINS,LAYERS
def load(d):return sx.loads(next(d.glob('*.kicad_pcb')).read_text())
def fp(b,name):return next(t for t in kids(b,'footprint') if ref(t)==name)
def coord(f,p):
    X,Y=g(f,'at')[1:3]
    x,y=g(p,'at')[1:3]
    angle=math.radians((g(f,'at')[3:]+[0])[0])
    return (X+x*math.cos(angle)+y*math.sin(angle),Y-x*math.sin(angle)+y*math.cos(angle))
def outline(p):
    return Polygon([q[1:3] for q in kids(g(p,'pts'),'xy')]).buffer(0)
def measure(name):
    base=next(ROOT.glob(name+' -*'))
    project=base/'options/SMA'
    a,b=load(base/'design'),load(project)
    pi=name=='PI'
    for k in ['segment','via','arc']:
        def signature(objects):
            return Counter(sx.dumps(t) for t in objects if v(t,'net')!='/GND')
        assert signature(kids(b,k))==signature(kids(a,k))
        if not pi and k=='via':assert Counter(map(sx.dumps,kids(b,k)))==Counter(map(sx.dumps,kids(a,k)))
    for f in kids(a,'footprint'):
        h=fp(b,ref(f))
        if not (not pi and f[1]=='Botaurus:Mount_M3'):
            assert g(f,'at')==g(h,'at'),ref(f)
        assert kids(f,'pad')==kids(h,'pad'),ref(f)
    x0,y0={'PI':(105,78),'XQ':(102.7,135),'OL':(120,162.12)}[name]
    def frame(pt):
        x,y=pt[:2]
        u,t=(x-x0,y-y0) if pi else (y0-y,x-x0)
        return round(u,6),round(t,6)
    def pos(f,p):return frame(coord(f,p))
    def global_xy(u,t):
        return (x0+u,y0+t) if pi else (x0+t,y0-u)
    edges=[t for t in b if isinstance(t,list) and v(t,'layer')=='Edge.Cuts']
    # Inspect both faces in the frame where the carrier is above the strip.
    def silk(obj):
        return v(obj,'layer') in ('F.SilkS','B.SilkS')
    legends=[q for q in kids(b,'gr_text') if silk(q) and (frame(g(q,'at')[1:])[0]<0 or
             (q[1]=='GND' and frame(g(q,'at')[1:])[0]==(4.60 if pi else 3.25)))]
    positions=Counter((q[1],v(q,'layer'),frame(g(q,'at')[1:]),g(q,'at')[3]) for q in legends)
    ang=-90 if pi else 0
    expected=[('GND','B.SilkS',(u,t),ang) for u in (-GAP-2.54,4.60 if pi else 3.25) for t in (4.76,35.24)]
    titles=[q for q in legends if v(q,'layer')=='F.SilkS']
    assert len(titles)==2
    for label in titles:
        font=g(g(label,'effects'),'font')
        assert g(font,'size')[1:]==[1.25,1.05] and v(font,'thickness')==.195
    # The title coordinates compensate for the measured ink bounds in the plotted legend.
    expected += [('RESOWares Botaurus','F.SilkS',(-5.4945,19.975),ang),('SMA Breakaway','F.SilkS',(-14.911,19.975),ang)]
    assert positions==Counter(expected),(name,positions)
    assert all(('mirror' in [str(x) for x in g(g(q,'effects'),'justify')])==(q[1]=='GND') for q in legends)
    marks=[q for q in kids(b,'gr_line') if silk(q) and -GAP<frame(g(q,'start')[1:])[0]<0]
    assert len(marks)==8
    for side in ('F.SilkS','B.SilkS'):
        for tab in TABS:
            for u in (-GAP/2-.86,-GAP/2+.86):
                begin,finish=(round(u,3),tab-1.625),(round(u,3),tab+1.625)
                assert sum(v(q,'layer')==side and v(g(q,'stroke'),'width')==.50 and
                    {frame(g(q,k)[1:]) for k in ('start','end')}=={begin,finish} for q in marks)==1
    print('  Matching titles centred either side of the M2.5 drill on front and four rear GND legends. Paired 0.50 mm marks on both faces of both tabs.')
    contour=[]
    for t in edges:
        points=tuple(frame(q[1:]) for tag in ['start','mid','end'] for q in kids(t,tag))
        if max(q[0] for q in points)<=-GAP:contour.append(points)
    assert len(contour)==12,len(contour)
    assert min(pt[0] for row in contour for pt in row)==-18.5
    assert {pt[1] for row in contour for pt in row}.issuperset({0.,40.,6.50,33.50})
    extents=[q[1:3] for t in edges for k in ['start','end'] for q in kids(t,k)]
    size=tuple(round(max(r)-min(r),4) for r in zip(*extents))
    assert size=={'XQ':(40,88.5),'OL':(40,154.62),'PI':(83.5,56)}[name]
    if not pi:
        mounts=sorted(frame(g(f,'at')[1:3]) for f in kids(b,'footprint') if f[1]=='Botaurus:Mount_M3')[:2]
        assert mounts==[(8.2,3.5),(8.2,36.5)]
        assert frame(g(fp(b,'U2'),'at')[1:])==(21.87,20)
    gap=box(*global_xy(-GAP,0),*global_xy(0,40))
    ground={}
    for layer in LAYERS:
        fills=[(v(z,'net'),outline(t)) for z in kids(b,'zone') for t in kids(z,'filled_polygon') if v(t,'layer')==layer]
        assert all(q.intersection(gap).area<1.e-8 for _,q in fills)
        ground[layer]=unary_union([q for net,q in fills if net=='/GND'])
    def track(s):return LineString([g(s,k)[1:3] for k in ('start','end')])
    bridges=[s for s in kids(b,'segment') if track(s).intersection(gap).length>.0001]
    assert len(bridges)==2
    assert all(v(t,'layer')=='B.Cu' and v(t,'net')=='/GND' and v(t,'width')==.2 for t in bridges)
    if not pi:
        base=Counter(sx.dumps(s) for s in kids(a,'segment'))
        assert not (base-Counter(sx.dumps(s) for s in kids(b,'segment')))
        assert len(kids(b,'segment'))==len(kids(a,'segment'))+8
    central=fp(b,'MH1')
    assert len(kids(central,'pad'))==1
    bore=kids(central,'pad')[0]
    assert str(bore[2])=='np_thru_hole' and v(bore,'drill')==2.75
    assert pos(central,bore)==(round(-GAP-DEPTH/2,6),WIDTH/2)
    assert sum(1 for f in kids(b,'footprint') for p in kids(f,'pad')
               if pos(f,p)[0] < -GAP and str(p[2])=='np_thru_hole')==1
    empty=Point(coord(central,bore)).buffer(2.80)
    for layer in LAYERS:assert ground[layer].disjoint(empty)
    print('  One central M2.5 mounting hole, 2.75 mm unplated at 20.00 x 8.25 mm.')
    holes=[];carrier=[];breaks=[]
    for i,tab in enumerate(TABS):
        mb=fp(b,'MB'+str(i+1))
        drills=[]
        for p in kids(mb,'pad'):
            assert str(p[2])=='np_thru_hole' and v(p,'drill')==.55
            u,t=pos(mb,p)
            assert u==-1.0
            drills.append(Point(coord(mb,p)).buffer(.275,quad_segs=48))
            breaks.append((u,t))
        assert len(drills)==4
        assert min(a.distance(b) for j,a in enumerate(drills) for b in drills[j+1:])>=.34999
        mid=Point(global_xy(-GAP/2,tab))
        s=next(t for t in bridges if track(t).distance(mid)<1e-6)
        link=track(s).buffer(.10)
        assert abs(track(s).intersection(gap).length-GAP)<1e-6
        assert abs(min(link.distance(d) for d in drills)-.325)<.0001
        window=next(box(*g(m,'start')[1:3],*g(m,'end')[1:3]) for m in kids(b,'gr_rect') if v(m,'layer')=='B.Mask' and box(*g(m,'start')[1:3],*g(m,'end')[1:3]).covers(mid))
        assert abs(window.intersection(link).area-.152)<.0001
        for num,holder in [(i+1,carrier),(i+3,holes)]:
            f=fp(b,'MP'+str(num))
            for pad in kids(f,'pad'):
                assert v(pad,'net')=='/GND' and not any('Paste' in s for s in g(pad,'layers')[1:])
                if str(pad[2])!='thru_hole':continue
                assert v(pad,'drill')==1.05
                u,t=pos(f,pad)
                assert u==(-4.54 if num>2 else (4.6 if pi else 3.25))
                holder.append(t)
                if num>2:
                    assert all(ground[L].covers(Point(coord(f,pad))) for L in LAYERS)
    # Check the actual saved copper against the 0.64 mm square posts on the hole axes.
    # Coordinates below are depth from dressed edge and distance from either short end.
    shell=box(INNER,INNER,DEPTH-INNER,WIDTH-INNER).buffer(INNER,quad_segs=192)
    allfeet=[]
    for j in range(2):
        mount=fp(b,'MP'+str(3+j))
        row=sorted(t for u,t in [pos(mount,q) for q in kids(mount,'pad') if str(q[2])=='thru_hole'])
        assert len(row)==2
        sides=[]
        for face in ['F','B']:
            feet=[p for p in kids(mount,'pad') if str(p[2])=='smd' and face+'.Cu' in g(p,'layers')]
            assert len(feet)==2
            regions=[]
            for pad in feet:
                assert set(g(pad,'layers')[1:])=={face+'.Cu',face+'.Mask'}
                assert (g(pad,'at')[3:]+[0])[0]==(0 if pi else 90)
                u,t=pos(mount,pad)
                d=-GAP-u
                if str(pad[3])=='custom':
                    poly=g(g(pad,'primitives'),'gr_poly')
                    region=Polygon([(d-x,t+y) for _,x,y in kids(g(poly,'pts'),'xy')])
                    assert region.covers(Point(d,t).buffer(.35))
                else:
                    assert str(pad[3])=='roundrect'
                    a,c=g(pad,'size')[1:3]
                    assert (a,c)==(2.14,1.35)
                    r=min(a,c)*v(pad,'roundrect_rratio')
                    region=box(d-a/2+r,t-c/2+r,d+a/2-r,t+c/2-r).buffer(r)
                assert shell.contains(region) and shell.boundary.distance(region)>.3999
                idx=min(row,key=lambda y:abs(y-t))
                # From 1.1 mm up to the lower drill tangent the full post width sits on land.
                assert region.covers(box(1.10,idx-.32,2.54-.525,idx+.32))
                assert region.intersection(Point(2.54,idx).buffer(.925)).area>.25
                regions.append(region)
            sides.append(unary_union(regions))
        assert sides[0].equals(sides[1])
        allfeet.append(sides[0])
    from shapely.affinity import scale
    assert scale(allfeet[0],xfact=1,yfact=-1,origin=(0,20)).hausdorff_distance(allfeet[1])<.00001
    print('  Four mirrored strip lands per face. At least 0.40 mm to dressed edges. Full 0.64 mm post width supported below each drill.')
    assert CENTRES==(6.50,33.50) and SOCKET==10.00
    assert CENTRES[1]-CENTRES[0]==27.00 and DEPTH-SOCKET==6.50
    rings=[]
    for t in CENTRES:
        centre=Point(global_xy(-GAP-SOCKET,t))
        ring=centre.buffer(5.22,quad_segs=96).difference(centre.buffer(3.82,quad_segs=96))
        for layer in ['F','B']:
            assert ground[layer+'.Cu'].covers(ring)
            c=next(c for c in kids(b,'gr_circle') if v(c,'layer')==layer+'.Mask' and Point(g(c,'center')[1:3]).distance(centre)<1e-6)
            assert abs(Point(g(c,'end')[1:3]).distance(centre)-4.52)<1e-5
            assert v(g(c,'stroke'),'width')==1.4
            rings.append(frame(g(c,'center')[1:3]))
        assert abs(min(t,WIDTH-t)-(DEPTH-SOCKET))<1e-6
        # Recover the actual drill centre from the flat and the opposite arc vertex.
        bore=next(row for row in contour if len(row)==3 and row[1]==(-15.25,t))
        assert all(pt[0]==-9.25 and abs(math.hypot(pt[0]+12,pt[1]-t)-3.25)<2e-6 for pt in bore[::2])
        assert any(len(line)==2 and set(line)=={bore[0],bore[2]} for line in contour)
        end=0.0 if t<20 else WIDTH
        corner=next(row for row in contour if len(row)==3 and {row[0],row[-1]}=={(-12.,end),(-18.5,t)})
        assert all(abs(math.hypot(u+12,vv-t)-6.50)<2e-6 for u,vv in corner)
    assert tuple(sorted(holes))==tuple(sorted(carrier))==PINS
    assert 'Found 0 DRC violations' in (project/'drc.rpt').read_text()
    assert 'Found 0 unconnected pads' in (project/'drc.rpt').read_text()
    print(f'{name}   {size[0]:g} x {size[1]:g} mm assembled blank. Copper fills clear both bridges on all four layers.')
    print('  Two rear 0.20 mm GND links, 0.325 mm clearance to perforations, two accessible cut windows.')
    print('  Washer rings have solid GND on both sides. Signal and supply routing matches the standard board.')
    return tuple(sorted(holes)),tuple(sorted(carrier)),(sorted(contour),sorted(breaks),sorted(rings))

if __name__=='__main__':
    data={n:measure(n) for n in ['PI','XQ','OL']}
    for a,(holes,_,outline) in data.items():
        for b,(_,carrier,profile) in data.items():
            assert holes==carrier and outline==profile
    assert GAP==2.00
    print('PCBWay tab-route default 2.00 mm, tool radius 1.00 mm. Four 0.55 mm NPTH per tab, minimum drill edge gap 0.35 mm.')
    print('All nine strip-to-carrier combinations match. Identical profile, perforations, washers and four plated GND holes.')
    print('Strip 40 x 16.5 mm, outer R6.50, inner R3.50. Centres 6.50 mm from short and free edges. SMA pitch 27.00 mm.')
    print('Hole centres along the strip (mm) 2.22, 7.30, 32.70, 37.78. Strip row 2.54 mm inboard. Nominal CAD checks only.')
