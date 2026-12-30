"""Rebuild the XQ and OL ground-only SMA trials from their v0.1 boards.
Run from the repo root with KiCad 10 and sexpdata. Replaces both trial PCBs.
"""
from pathlib import Path
import os, uuid, shutil, subprocess, sys
import sexpdata as sx

def kids(a,k): return [q for q in a if isinstance(q,list) and q and str(q[0])==k]
def g(a,k): return next(iter(kids(a,k)),[None,None])
def v(a,k):return g(a,k)[1]
def ref(f):return g(f,'property')[2]

def build(root, variant):
    base = next(root.glob(variant+' - *'))/'design'
    source = next(base.glob('*.kicad_pcb'))
    dest = base.parent/'options'/'SMA'
    (dest/'SMA.pretty').mkdir(parents=True, exist_ok=True)
    for ext in ['.kicad_sch','.kicad_pro']:
        shutil.copyfile(source.with_suffix(ext), dest/source.with_suffix(ext).name)
    for lib in ('sym-lib-table','fp-lib-table'):
        text=(base/lib).read_text().replace('${KIPRJMOD}/library','${KIPRJMOD}/../../design/library')
        if lib=='fp-lib-table':
            text=text.rstrip()[:-1]+'  (lib (name "SMA")(type "KiCad")(uri "${KIPRJMOD}/SMA.pretty")(options "")(descr "Ground lands for the PI strip"))\n)\n'
        (dest/lib).write_text(text)
    board=sx.loads(source.read_text().replace('${KIPRJMOD}/3D/','${KIPRJMOD}/../../design/3D/'))
    edges=[f for f in board if type(f)==list and v(f,'layer')=='Edge.Cuts']
    x0=min(v(f,'start') for f in edges)
    y0=max(g(f,'start')[2] for f in edges)
    sys.path.insert(0,str(next(root.glob('PI - *'))/'options'/'SMA'))
    from strip import add_strip
    old_end=y0
    diff={'XQ':1.00,'OL':-1.88}[variant]
    y0=round(old_end+diff,6)
    # Extend or trim along the straight flanks and preserve the R3.5 corners.
    for edge in edges:
        for key in ('start','mid','end'):
            for pt in kids(edge,key):
                if pt[2]>=old_end-3.5:
                    pt[2]=round(pt[2]+diff,6)
    for zone in kids(board,'zone'):
        for pt in kids(g(g(zone,'polygon'),'pts'),'xy'):
            if pt[2]==old_end:
                pt[2]=y0
    bottom=[line for line in kids(board,'gr_line') if v(line,'layer')=='Edge.Cuts' and g(line,'start')[2]==g(line,'end')[2]==y0]
    assert len(bottom)==1
    board.remove(bottom[0])
    # Set back the four planes from the trimmed edge on the carrier too.
    for zone in kids(board,'zone'):
        for pt in kids(g(g(zone,'polygon'),'pts'),'xy'):
            if pt[2]==y0:
                pt[2]=round(y0-.60,6)
    depth=3.25
    def uid(s):
        return str(uuid.uuid5(uuid.NAMESPACE_URL,'RESOWares/Botaurus/'+variant+'/SMA/'+s))
    def xy(x,d):
        return f'{x0+x:.5f} {y0-d:.5f}'
    def add(st,key):
        obj=sx.loads(st)
        obj.append([sx.Symbol('uuid'),uid(key)])
        board.append(obj)
        return obj
    g(g(board,'title_block'),'title')[1]=f'RESOWares Botaurus-{variant} - SMA option'
    # The stock rectangle includes the empty regions beyond ANT and ANT-2G4.
    # Follow the final pads with >=0.25 mm clearance, then the module body.
    # Only this option uses the contoured courtyard. Preserve all physical U2 data.
    libbase='NiceRF_39x21'
    libfit=libbase+'_SMA'
    u=next(f for f in kids(board,'footprint') if ref(f)=='U2')
    assert u[1]=='Botaurus:'+libbase
    orig=base/'library'/'Botaurus.pretty'/(libbase+'.kicad_mod')
    mod=sx.loads(orig.read_text().replace('${KIPRJMOD}/3D/','${KIPRJMOD}/../../design/3D/'))
    mod[1]=libfit
    u[1]='SMA:'+libfit
    outline=[(-12.25,-19.75),(12.25,-19.75),(12.25,16.55),(12.0,16.80),(10.75,16.80),(10.75,19.75),(-10.75,19.75),(-10.75,16.8),(-12,16.8),(-12.25,16.55)]
    for fp in (mod,u):
        old=next(f for f in kids(fp,'fp_rect') if v(f,'layer')=='F.CrtYd')
        assert g(old,'start')[1:]==[-12.25,-19.75] and g(old,'end')[1:]==[12.25,19.75]
        fp.remove(old)
        for j,((a,b),(c,d)) in enumerate(zip(outline,outline[1:]+outline[:1])):
            l=sx.loads(f'(fp_line (start {a} {b}) (end {c} {d}) (stroke (width 0.05) (type default)) (layer "F.CrtYd"))')
            if fp is u: l.append([sx.Symbol('uuid'),uid('courtyard'+str(j))])
            fp.append(l)
    (dest/'SMA.pretty'/(libfit+'.kicad_mod')).write_text(sx.dumps(mod)+'\n')
    sch=dest/source.with_suffix('.kicad_sch').name
    schtext=sch.read_text()
    sym=schtext.index('(symbol (lib_id "Botaurus:LoRa2021F33_2G4")')
    assert 'Botaurus:'+libbase in schtext[sym:]
    sch.write_text(schtext[:sym]+schtext[sym:].replace('Botaurus:'+libbase,u[1],1))
    moved=[]
    for f in kids(board,'footprint'):
        if f[1]=='Botaurus:Mount_M3' and abs(g(f,'at')[2]-(old_end-3.5))<1e-6:
            g(f,'at')[2]=round(y0-8.2,6)
            moved.append(ref(f))
    assert sorted(moved)==({'XQ':['H3','H4'],'OL':['H5','H6']}[variant])
    # Match the rear WEEE mark to the one on OL and centre it on the new end.
    def mark(trial,origin):
        return [t for t in kids(trial,'gr_poly') if v(t,'layer')=='B.SilkS' and
                all(pt[2]>origin-14 for pt in kids(g(t,'pts'),'xy'))]
    before=mark(board,old_end)
    donor=sx.loads(next((next(root.glob('OL - *'))/'design').glob('*.kicad_pcb')).read_text())
    shapes=mark(donor,164)
    assert len(before)==len(shapes)==6
    for t in before: board.remove(t)
    pts=[pt for t in shapes for pt in kids(g(t,'pts'),'xy')]
    for i,goal in [(1,x0+20),(2,y0-5.5)]:
        delta=goal-(min(pt[i] for pt in pts)+max(pt[i] for pt in pts))/2
        for pt in pts: pt[i]=round(pt[i]+delta,6)
    for n,t in enumerate(shapes):
        g(t,'uuid')[1]=uid('bin'+str(n))
        board.append(t)
    for z in kids(board,'zone'):
        for p in kids(z,'filled_polygon'): z.remove(p)
    # Leave the PI strip pitch intact. Relieve only the toe at the R3.5 corners.
    for i,cx in enumerate((4.76,35.24)):
        lib='Edge_SMA_GND_'+variant+'_'+('R' if i else 'L')
        refname='MP'+str(i+1)
        pads=[]
        for sign in (-1,1):
            pads.append(f'(pad "1" thru_hole circle (at {sign*2.54} 0) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (zone_connect 2))')
            for side in ('F','B'):
                layers=f'(layers "{side}.Cu" "{side}.Mask")'
                end=depth
                if (i==0)==(sign==-1):
                    # Piecewise tangent relief, 0.4 mm nominal edge margin.
                    path=[(1.26,1.42),(1.60,1.10),(1.98,.86),(2.41,.64),(2.61,.60),(2.61,end),(1.26,end)]
                    ax=sign*2.825
                    ay=depth-2.5
                    pts=' '.join(f'(xy {sign*(1.935-x):.5f} {2.5-y:.5f})' for x,y in path)
                    pads.append(f'(pad "1" smd custom (at {ax} {ay:.5f}) (size 0.7 0.7) {layers} (zone_connect 2) (options (clearance outline) (anchor circle)) (primitives (gr_poly (pts {pts}) (width 0) (fill yes))))')
                else:
                    pads.append(f'(pad "1" smd roundrect (at {sign*2.825} {depth-(end+.4)/2:.5f}) (size 1.35 {end-.4:.5f}) {layers} (roundrect_rratio 0.07) (zone_connect 2))')
        prop=lambda k,t:f'(property "{k}" "{t}" (at 0 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.15))))'
        body=f'(layer "F.Cu") {prop("Reference","REF**")} {prop("Value",lib)} (attr board_only exclude_from_pos_files exclude_from_bom) '+' '.join(pads)
        (dest/'SMA.pretty'/(lib+'.kicad_mod')).write_text(f'(footprint "{lib}" (version 20240108) (generator "pcbnew") {body})\n')
        fp=add(f'(footprint "SMA:{lib}" (at {xy(cx,depth)}) {body})',refname)
        g(fp,'property')[2]=refname
        for j,p in enumerate(kids(fp,'pad')):
            p.extend([[sx.Symbol('uuid'),uid(f'{refname}-{j}')],[sx.Symbol('net'),'/GND']])
        pts=' '.join(f'(xy {xy(cx+dx,d)})' for dx,d in [(-1.2,0),(-1.2,5.70),(1.2,5.70),(1.2,0)])
        add(f'(zone (net "") (layer "F.Cu") (name "SMA{i+1} centre clearance") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.20) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.3) (thermal_bridge_width 0.3)) (polygon (pts {pts})))',refname+'-keep')
    add_strip(board,dest,variant,x0,y0)
    (dest/source.name).write_text(sx.dumps(board))
    tests=[['pcb','drc','--refill-zones','--save-board','--schematic-parity','--all-track-errors','--exit-code-violations','-o','drc.rpt',source.name],
           ['sch','erc','--exit-code-violations','-o','erc.rpt',source.with_suffix('.kicad_sch').name]]
    return sum(subprocess.run(['kicad-cli']+args,cwd=dest).returncode for args in tests)

if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[2]).resolve()
    sys.exit(sum(build(root,variant) for variant in ('XQ','OL')))
