"""Orthographic, equal-scale KiCad views from the three v0.1 boards.
Run from the workspace with KiCad 10, Pillow and sexpdata. Writes only previews.
"""
from pathlib import Path
import os,subprocess,sys,tempfile,hashlib
from PIL import Image, ImageFont, ImageDraw
import sexpdata as sx
HERE=Path.cwd()
ROOT=Path(os.environ.get('R', Path(__file__).resolve().parents[2]))
OUT=Path(os.environ.get('OUT',ROOT.parent/'Botaurus-SMA-PCBWay'))
OUT.mkdir(exist_ok=True)
sources={k:next((next(ROOT.glob(k+' - *'))/'design').glob('*.kicad_pcb')) for k in ('XQ','OL','PI')}
def kids(a,k):return [t for t in a if isinstance(t,list) and t and str(t[0])==k]
def val(a,k):return next(iter(kids(a,k)),[None,None])[1]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
start={k:digest(f) for k,f in sources.items()}
def strip(a):
    # Isolate the PI strip with its ground holes, lettering, D-cuts and filled copper.
    # Replace the two cut tabs by flush edges in an in-memory display scene.
    for t in a[:]:
        if not isinstance(t,list):continue
        tag=str(t[0])
        if tag=='footprint': keep=kids(t,'property')[0][2] in ('MP3','MP4','MH1')
        elif tag in ('via','segment','arc','group'):keep=False
        elif tag=='zone':
            keep=max(p[1] for p in kids(kids(kids(t,'polygon')[0],'pts')[0],'xy'))<103
        elif tag.startswith('gr_'):
            x=[q[1] for k in ('start','end','at','mid','center') for q in kids(t,k)]
            keep=bool(x and max(x)<=103.00)
        else:continue
        if not keep:a.remove(t)
    for y in (84.75,111.25):
        a.append(sx.loads(f'(gr_line (start 103.00 {y-3.25:.3f})(end 103.00 {y+3.25:.3f})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))'))
    assert len(kids(a,'footprint'))==3 and len(kids(a,'gr_circle'))==4
    return a
def render(name,cache):
    key=name.split('-')[0];src=sources[key]
    scene=sx.loads(src.read_text().replace('(color "Black")','(color "#092229F9")'))
    if name=='PI-loose':scene=strip(scene)
    with_pi=name in {'PI-mounted','PI-angle'}
    if name=='XQ-qtpy':
        for fp in kids(scene,'footprint'):
            for m in kids(fp,'model'):
                m[1]=m[1].replace('XIAO-socketed.step','QTPy-S3-socketed.step')
    for fp in kids(scene,'footprint'):
        ref=kids(fp,'property')[0][2]
        extras=[]
        if with_pi and ref=='H1':extras=[('Pi-5-envelope.step','0 0 0')]
        if name=='OL-bench' and ref=='U1':extras=[('bench.wrl','-2.54 0 0'),('plug.step','0 0 0')]
        for filename,offset in extras:
            model=src.parents[1]/'docs'/'fit'/filename
            fp.append([sx.Symbol('model'),str(model),sx.loads(f'(offset(xyz {offset}))'),
                       sx.loads('(scale(xyz 1 1 1))'),sx.loads('(rotate(xyz 0 0 0))')])
    points=[kids(p,k)[0][1:3] for tag in ('gr_line','gr_arc') for p in kids(scene,tag) if val(p,'layer')=='Edge.Cuts' for k in ('start','end')]
    span=tuple(round(max(c)-min(c),4) for c in zip(*points))
    assert span==((16.5,40) if name=='PI-loose' else {'XQ':(40,88.50),'OL':(40,154.62),'PI':(83.50,56)}[key]),span
    for f in kids(scene,'footprint'):
        pads = kids(f, 'pad')
        # Read the stencil layers before stripping paste from the preview.
        fitted = any('F.Paste' in kids(p, 'layers')[0] for p in pads)
        radio = kids(f, 'property')[0][2] == 'U2'
        hide = name.endswith('-smt') and (not fitted or radio)
        for pad in pads:
            layers=kids(pad,'layers')[0]
            if 'F.Paste' in layers:layers.remove('F.Paste')
        for model in kids(f,'model'):
            if '-bare' in name or hide or any(sx.Symbol('dnp') in q for q in kids(f,'attr')):
                f.remove(model)
            else:
                model[1]=os.path.expandvars(model[1].replace('${KIPRJMOD}',str(src.parent)))
                assert Path(model[1]).exists(),model[1]
    with tempfile.TemporaryDirectory() as temp:
        mock=Path(temp)/'scene.kicad_pcb'
        mock.write_text(sx.dumps(scene))
        args={'XQ':(1800,3900,.858),'OL':(1620,5910,.835),'PI':(3200,2230,.875)}
        if name=='PI-loose':args['PI']=(1360,3060,.868)
        if with_pi or name=='PI-reference-bare':args['PI']=(4450,2510,.755)
        if name=='OL-bench':args['OL']=(1820,3540,.72)
        rot='0,0,0'
        if name.endswith('-angle'):
            args={'PI':(3400,2650,.62),'OL':(2300,4100,.73),'XQ':(2400,3150,.69)}
            rot='-37,0,28' if key=='PI' else '-38,0,-24'
        w,h,z=args[key]
        log=cache/(name+'.log')
        with log.open('w') as stream:
            subprocess.run(['kicad-cli','pcb','render','--rotate',rot,'--side',('bottom' if name.endswith('rear') else 'top'),'--background','transparent','--quality','basic','--use-board-stackup-colors','--zoom',str(z),'-w',str(w),'-h',str(h),'--light-camera','.11','--light-top','.40','--light-bottom','.40','--light-side','.28','-o',str(cache/(name+'.png')),str(mock)],check=True,stdout=stream,stderr=stream)
    print(name,span,flush=True)
def img(k):
    a=Image.open(HERE/(k+'.png')).convert('RGBA')
    alpha=a.getchannel('A').point(lambda v:255 if v>=235 else 0)
    bb=alpha.getbbox()
    assert min(bb[0],bb[1],a.width-bb[2],a.height-bb[3])>4
    a.putalpha(alpha)
    return a.crop(bb)
def font(sz):
    for p in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf'):
        try:return ImageFont.truetype(p,sz)
        except OSError:pass
    raise RuntimeError('Need Arial or DejaVu Sans')
def mm(n):return round(n*36)
def scale(a):
    return a.resize((mm(40),round(mm(40)*a.height/a.width)),Image.Resampling.LANCZOS)
def paste(p,a,x,y):
    p.paste(a,(x,y),a)
def label(p,x,y,s):
    ImageDraw.Draw(p).text((x,y),s,fill='#172f37',font=font(71),anchor='mm')
def save(a,name):
    a.save(OUT/(name+'.png'),dpi=(914.4,914.4))
    a.thumbnail((1170,900),Image.Resampling.LANCZOS)
    a.save(HERE/(name+'-sm.png'))

if __name__=='__main__':
    for name in (sys.argv[1:] or ['PI-mounted','PI-reference-bare','XQ-smt','XQ-qtpy','OL-bench','XQ-angle','OL-angle','PI-angle','PI-loose','XQ','OL','PI','XQ-bare','OL-bare','PI-bare','XQ-bare-rear','OL-bare-rear','PI-bare-rear','XQ-rear','OL-rear','PI-rear']):
        render(name,HERE)
        print('cropped',img(name).size,flush=True)
    assert start=={k:digest(f) for k,f in sources.items()}
