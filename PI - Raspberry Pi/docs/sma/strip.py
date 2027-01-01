"""Shared 40 x 16.50 mm, four-layer grounded strip for the three v0.1 KiCad boards.
u is distance inwards from the carrier edge. t runs along the strip from 0 to 40.
"""
from pathlib import Path
import math,uuid
import sexpdata as sx

# PCBWay tab-route default. The pin grid and strip hole setback stay at 2.54 mm.
WIDTH,DEPTH,GAP=40.0,16.5,2.00
OUTER=6.50                           # centre setback from the free long edge and nearest short end
SOCKET=round(DEPTH-OUTER,2)            # from the trimmed edge with the plated holes
INNER=3.5
MOUNT_DRILL=3.3
HALF_PITCH=round(WIDTH/2-OUTER,2)
CENTRES=(OUTER,round(WIDTH-OUTER,2))
GROUPS=(4.76,35.24)
PINS=(2.22,7.30,32.70,37.78)
TABS=(6.75,33.25)
ROOT=3.25
BACK=-GAP-DEPTH
LAYERS=('F.Cu','In1.Cu','In2.Cu','B.Cu')

# (depth from trimmed strip edge, distance from its nearest short side).
# Same toe and 5.65 mm contact spacing as XQ/OL, shortened to the 2.54 mm row.
# The bends clear the R3.5 corner. There is no centre pad.
END_PROFILE=((1.42,1.26),(1.10,1.60),(.86,1.98),(.64,2.41),(.60,2.61),(2.54,2.61),(2.54,1.26))
LAND_WIDTH=1.35
LAND_START=.40
LAND_PITCH=5.65

def kids(n,k):
    return [item for item in n if isinstance(item,list) and item and str(item[0])==k]

def add_strip(board,folder,variant,x0,y0):
    pi=variant=='PI'
    angle=0 if pi else 90
    carrier=4.6 if pi else 3.25
    def uid(key):
        return str(uuid.uuid5(uuid.NAMESPACE_URL,'RESOWares/Botaurus/'+variant+'/Breakaway/'+key))
    def xy(p):
        u,t=p
        x,y=(x0+u,y0+t) if pi else (x0+t,y0-u)
        return f'{x:.6f} {y:.6f}'
    def add(spec):
        item=sx.loads(spec)
        item.append([sx.Symbol('uuid'),uid(spec)])
        board.append(item)
    def line(a,b):
        add(f'(gr_line (start {xy(a)}) (end {xy(b)}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts"))')
    def arc(a,m,b):
        add(f'(gr_arc (start {xy(a)}) (mid {xy(m)}) (end {xy(b)}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts"))')
    def bend(a,c,b):
        m=tuple(p+(q+r-2*p)/math.sqrt(2) for p,q,r in zip(c,a,b))
        arc(a,m,b)
    def footprint(ref,name,p,offsets,ground):
        size,drill,kind,number=(1.85,1.05,'thru_hole','1') if ground else (.55,.55,'np_thru_hole','')
        extra='(remove_unused_layers no) (zone_connect 2)' if ground else ''
        pads=' '.join(f'(pad "{number}" {kind} circle (at 0 {y}) (size {size} {size}) (drill {drill}) (layers "*.Cu" "*.Mask") {extra})' for y in offsets)
        if ground:
            direction=1 if p[1]<WIDTH/2 else -1
            for face in ('F','B'):
                layers=f'(layers "{face}.Cu" "{face}.Mask")'
                # Local +x points back at the break. Both faces are hand solder only.
                pts=' '.join(f'(xy {2.05-d:.5f} {direction*(t-1.935):.5f})' for d,t in END_PROFILE)
                pads+=f' (pad "1" smd custom (at 0.49 {-direction*LAND_PITCH/2}) (size 0.70 0.70) {layers} (zone_connect 2) (options (clearance outline) (anchor circle)) (primitives (gr_poly (pts {pts}) (width 0) (fill yes))))'
                length=2.54-LAND_START
                pads+=f' (pad "1" smd roundrect (at {length/2} {direction*LAND_PITCH/2}) (size {length} {LAND_WIDTH}) {layers} (roundrect_rratio 0.07) (zone_connect 2))'
        def prop(k,t):return f'(property "{k}" "{t}" (at 0 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.15))))'
        body=f'(layer "F.Cu") {prop("Reference","REF**")} {prop("Value",name)} (attr board_only exclude_from_pos_files exclude_from_bom) {pads}'
        (folder/'SMA.pretty'/(name+'.kicad_mod')).write_text(f'(footprint "{name}" (version 20240108) (generator "pcbnew") {body})\n')
        fp=sx.loads(f'(footprint "SMA:{name}" (at {xy(p)} {angle}) {body})')
        fp.append([sx.Symbol('uuid'),uid(ref)])
        kids(fp,'property')[0][2]=ref
        for i,pad in enumerate(kids(fp,'pad')):
            if angle:kids(pad,'at')[0].append(angle)
            pad.append([sx.Symbol('uuid'),uid(ref+'-'+str(i))])
            if ground:pad.append([sx.Symbol('net'),'/GND'])
        board.append(fp)
    # Reuse the strip M3 hole, clearances and white legends in all three local libraries.
    library=Path(__file__).resolve().parents[2]/'design/library/SMA.pretty/Mount_M3.kicad_mod'
    data=library.read_text()
    (folder/'SMA.pretty'/library.name).write_text(data)
    mount=sx.loads(data)
    mount[1]='SMA:Mount_M3'
    mount[:]=[it for it in mount if not (isinstance(it,list) and str(it[0]) in ('version','generator'))]
    mount.insert(3,sx.loads(f'(at {xy((-GAP-DEPTH/2,WIDTH/2))})'))
    mount.append([sx.Symbol('uuid'),uid('MH1')])
    kids(mount,'property')[0][2]='MH1'
    for i,part in enumerate(kids(mount,'pad')+kids(mount,'fp_circle')):
        part.append([sx.Symbol('uuid'),uid('MH1-'+str(i))])
    assert len(kids(mount,'pad'))==1 and kids(kids(mount,'pad')[0],'drill')[0][1]==MOUNT_DRILL
    board.append(mount)
    # The tab roots are tangent to the inner R3.5 corners. The same roots
    # terminate at the PI notch, leaving its clear opening unchanged.
    if pi:
        line((0,-4.5),(0,INNER))
        line((0,WIDTH-INNER),(0,WIDTH+4.5))
    else:
        line((0,TABS[0]+ROOT),(0,TABS[1]-ROOT))
    line((-GAP,TABS[0]+ROOT),(-GAP,TABS[1]-ROOT))
    for i,(group,t,direction) in enumerate(zip(GROUPS,TABS,(1,-1))):
        for d in (-1,1):
            radius=GAP/2
            y=t+d*(2.25+radius)
            stop=t+d*ROOT
            if abs(stop-y)>.001:
                line((0,stop),(0,y))
                line((-GAP,stop),(-GAP,y))
            bend((0,y),(-radius,y),(-radius,y-d*radius))
            bend((-radius,y-d*radius),(-radius,y),(-GAP,y))
        footprint(f'MB{i+1}','Snap_4x055',(-GAP/2,t),(-1.60,-.70,.70,1.60),False)
        footprint(f'MP{i+3}',('Bond_Outer_R' if i else 'Bond_Outer_L'),(-GAP-2.54,group),(-2.54,2.54),True)
        # Twin 0.50 mm strokes run just inside the routed opening. The closest
        # plated toes are at least 0.29 mm away.
        for face in ('F','B'):
            for u in (-GAP/2-.86,-GAP/2+.86):
                add(f'(gr_line (start {xy((u,t-1.625))}) (end {xy((u,t+1.625))}) (stroke (width 0.50) (type default)) (layer "{face}.SilkS"))')
        # Masked ground connections with a 0.23 mm waist and 45 degree shoulders.
        # Keep 0.31 mm to the nearest unplated hole on every layer.
        profile=((-2.25,-1.85),(2.25,-1.85),(2.25,-.625),(.44,-.625),(.115,-.30),
                 (.115,.30),(.44,.625),(2.25,.625),(2.25,1.85),(-2.25,1.85),
                 (-2.25,.625),(-.44,.625),(-.115,.30),(-.115,-.30),(-.44,-.625),(-2.25,-.625))
        pts=' '.join(f'(xy {xy((-GAP/2-y,t+x))})' for x,y in profile)
        for layer in LAYERS:
            add(f'(zone (net "/GND") (layer "{layer}") (name "SMA MB{i+1} ground") (priority 1) (hatch edge 0.5) (connect_pads yes (clearance 0.31)) (min_thickness 0.20) (fill yes (thermal_gap 0.30) (thermal_bridge_width 0.38) (island_removal_mode 0)) (polygon (pts {pts})))')
    for end,sgn in ((0,1),(WIDTH,-1)):
        bend((-GAP,end+sgn*INNER),(-GAP-INNER,end+sgn*INNER),(-GAP-INNER,end))
        line((-GAP-INNER,end),(-GAP-SOCKET,end))
        bend((-GAP-SOCKET,end),(-GAP-SOCKET,end+sgn*OUTER),(BACK,end+sgn*OUTER))
    line((BACK,CENTRES[0]),(BACK,CENTRES[1]))
    # Both keyed openings face the bond holes. The washer seats are mask only.
    x=-GAP-SOCKET
    for y in CENTRES:
        delta=math.sqrt(3.25**2-2.75**2)
        a=(x+2.75,y-delta)
        b=(x+2.75,y+delta)
        line(a,b)
        arc(b,(x-3.25,y),a)
        for side in ('F','B'):
            add(f'(gr_circle (center {xy((x,y))}) (end {xy((x+4.52,y))}) (stroke (width 1.40) (type default)) (fill none) (layer "{side}.Mask"))')
    # Centre the ground legend between each pair of plated holes, rear only.
    # The local artwork is identical when each carrier is turned strip end down.
    rotation=-90 if pi else 0
    for group in GROUPS:
        for u in (carrier,-GAP-2.54):
            add(f'(gr_text "GND" (at {xy((u,group))} {rotation}) (layer "B.SilkS") (effects (font (size 0.83 0.68) (thickness 0.15)) (justify mirror)))')
    # Use the physical drill edge as the gap boundary on both sides.
    # Centre the printed strokes in each gap, allowing for the y descender.
    gap_centre=(DEPTH-MOUNT_DRILL)/4
    for label,depth in (("RESOWares Botaurus",gap_centre+.057),
                        ("SMA Breakaway",DEPTH-gap_centre-.1515)):
        at=xy((-GAP-depth,WIDTH/2-.025))
        add(f'(gr_text "{label}" (at {at} {rotation}) (layer "F.SilkS") (effects (font (size 1.25 1.05) (thickness 0.195))))')
    for layer in LAYERS:
        pts=' '.join(f'(xy {xy(p)})' for p in [(BACK,0),(-GAP-.6,0),(-GAP-.6,40),(BACK,40)])
        add(f'(zone (net "/GND") (layer "{layer}") (hatch edge 0.5) (connect_pads (clearance 0.25)) (min_thickness 0.20) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.38) (island_removal_mode 0)) (polygon (pts {pts})))')
