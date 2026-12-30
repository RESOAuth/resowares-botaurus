"""Derive the PI SMA option from the stock PI board. KiCad 10 and sexpdata.
Coordinates are relative to the top left of the unmodified 65 x 56 carrier.
Two sacrificial rear GND traces join the strip until it is cut free.
"""
from pathlib import Path
import subprocess, uuid, shutil
from strip import add_strip, CENTRES, GAP, DEPTH, LAYERS
import sexpdata as sx

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]/'design'
NAME = 'RESOWares-Botaurus-PI'
WALL = -GAP
BACK = WALL - DEPTH
GROUPS = (12.76, 43.24)
BULKHEADS = tuple(8+c for c in CENTRES)
# Ground prongs on 5.65 mm centres. Shift each drill 0.285 mm inwards
# across the connector to match the outside pins of a 2.54 mm strip.
EYE = 4.60
OFFSET = 2.54
LEG = 2.825
MARGIN = 0.4


def kids(n, k):
    return [x for x in n if isinstance(x, list) and x and str(x[0])==k]

def get(n, k):
    return next(iter(kids(n,k)), [None, None])

def val(n,k):
    return get(n,k)[1]

def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'RESOWares/Botaurus/PI/SMA/'+key))

def xy(p):
    return f'{105+p[0]:.6f} {70+p[1]:.6f}'

def add(st):
    board.append(sx.loads(st[:-1]+' (uuid "' + uid(st)+'"))'))

def footprint(ref,lib,x,y,pads,net=''):
    # Passive mounting/grounding points, no purchased components or placements.
    prop = lambda k,t: f'(property "{k}" "{t}" (at 0 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.15))))'
    body = f'(layer "F.Cu") {prop("Reference","REF**")} {prop("Value",lib)} (attr board_only exclude_from_pos_files exclude_from_bom) {pads}'
    (HERE/'SMA.pretty'/f'{lib}.kicad_mod').write_text(
        f'(footprint "{lib}" (version 20240108) (generator "pcbnew") {body})\n')
    fp = sx.loads(f'(footprint "SMA:{lib}" (at {xy((x,y))}) {body})')
    get(fp,'property')[2]=ref
    fp.append([sx.Symbol('uuid'),uid(ref)])
    for i,p in enumerate(kids(fp,'pad')):
        p.append([sx.Symbol('uuid'),uid(ref+'-'+str(i))])
        if net:
            n=net.get(p[1]) if isinstance(net,dict) else net
            if n: p.append([sx.Symbol('net'),n])
    board.append(fp)

def contacts(i, y):
    """Mirrored front and back feet. The entire centre lane is unpopulated."""
    def eye(number,d):
        return (f'(pad "{number}" thru_hole circle (at 0 {d*OFFSET:.3f}) '
                '(size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (zone_connect 2))')
    def land(number,x,dy,w,h,face='F'):
        return (f'(pad "{number}" smd roundrect (at {x-EYE:.4f} {dy:.4f}) '
                f'(size {w:.4f} {h:.4f}) (layers "{face}.Cu" "{face}.Mask") '
                '(roundrect_rratio 0.07) (zone_connect 2))')
    # Through holes at the rounded inboard ends on the carrier only.
    # The detachable board keeps its 2.54 mm setback so the panel sits at the same height.
    contacts=[]
    for d in (-1,1):
        contacts.append(eye(1,d))
        for face in ('F','B'):
            contacts.append(land(1,(MARGIN+EYE)/2,d*LEG,EYE-MARGIN,1.35,face))
    # Neither centre contact nor braid pad. Even the masked top plane and
    # any future front tracks must stay clear of the edge jack centre pin.
    window=[(0,y-1.20),(5.70,y-1.20),(5.70,y+1.20),(0,y+1.20)]
    pts=' '.join(f'(xy {xy(p)})' for p in window)
    add(f'(zone (net "") (layer "F.Cu") (name "SMA{i+1} centre clearance") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.20) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.3) (thermal_bridge_width 0.3)) (polygon (pts {pts})))')
    footprint(f'MP{i+1}','Edge_SMA_GND',EYE,y,' '.join(contacts),'/GND')

def derive(b):
    original=0
    for ob in b[:]:
        if not isinstance(ob,list): continue
        tag=str(ob[0])
        if tag=='gr_line' and val(ob,'layer')=='Edge.Cuts' and val(ob,'start')==val(ob,'end')==105:
            b.remove(ob)
            original+=1
        if tag=='gr_poly' and val(ob,'layer')=='F.SilkS':
            pts=kids(get(ob,'pts'),'xy')
            # The extended outline has not been qualified as a HAT+.
            if pts and all(113.8<p[1]<123.3 and 118.9<p[2]<122.7 for p in pts):
                b.remove(ob)
        if tag=='via':
            old=tuple(get(ob,'at')[1:3])
            moved={(111.6,81.8):(111.95,81.5), (106.65,86.55):(110.9,87.1),(107.05,117):(110.9,117.6),
                   (106.65,79.07):(110.9,78.5),(108.3,109):(110.9,108.9)}
            if old in moved:
                assert val(ob,'net')=='/GND'
                get(ob,'at')[1:3]=moved[old]
        if tag=='zone':
            for pt in kids(get(get(ob,'polygon'),'pts'),'xy'):
                if pt[1]==105: pt[1]=105.6
            for poly in kids(ob,'filled_polygon'): ob.remove(poly)
    assert original==2
    get(get(b,'title_block'),'title')[1]='RESOWares Botaurus-PI - SMA option'
    for i,y in enumerate(GROUPS):contacts(i,y)
    add_strip(board,HERE,'PI',105,78)

if __name__=='__main__':
    (HERE/'SMA.pretty').mkdir(exist_ok=True)
    for ext in ('kicad_pro','kicad_sch'):
        shutil.copyfile(BASE/(NAME+'.'+ext),HERE/(NAME+'.'+ext))
    for lib in ('sym-lib-table','fp-lib-table'):
        text=(BASE/lib).read_text().replace('${KIPRJMOD}/library','${KIPRJMOD}/../../design/library')
        if lib=='fp-lib-table':
            text=text.rstrip()[:-1]+'  (lib (name "SMA")(type "KiCad")(uri "${KIPRJMOD}/SMA.pretty")(options "")(descr "SMA strip and snap tabs"))\n)\n'
        (HERE/lib).write_text(text)
    dest=HERE/(NAME+'.kicad_pcb')
    board=sx.loads((BASE/dest.name).read_text().replace('${KIPRJMOD}/3D/','${KIPRJMOD}/../../design/3D/'))
    derive(board)
    dest.write_text(sx.dumps(board))
    subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--save-board','--schematic-parity','--all-track-errors','--exit-code-violations','-o','drc.rpt',dest.name],cwd=HERE,check=True)
    subprocess.run(['kicad-cli','sch','erc','--exit-code-violations','-o','erc.rpt',NAME+'.kicad_sch'],cwd=HERE,check=True)
