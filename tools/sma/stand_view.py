"""Orthographic KiCad view of the XQ bare-post mounting study. Requires straight.py first."""
from views import *
from generate import g,ref
def scene(model):
    src=sources['XQ']
    b=sx.loads(src.read_text().replace('(color "Black")','(color "#092229F9")'))
    for f in b[:]:
        if not isinstance(f,list):continue
        tag=str(f[0])
        if tag=='footprint':
            if ref(f) in ['MP3','MP4','MB1','MB2','MH1']:
                b.remove(f)
                continue
            for p in kids(f,'pad'):
                layers=g(p,'layers')
                if 'F.Paste' in layers:layers.remove('F.Paste')
            for m in kids(f,'model'):
                if any(sx.Symbol('dnp') in a for a in kids(f,'attr')):f.remove(m)
                else:
                    m[1]=os.path.expandvars(m[1].replace('${KIPRJMOD}',str(src.parent)))
                    assert Path(m[1]).exists()
            if ref(f)=='U2':
                f.append(sx.loads(f'(model "{model.as_posix()}" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))'))
        elif tag=='zone' and min(q[2] for q in kids(g(g(f,'polygon'),'pts'),'xy'))>135:b.remove(f)
        elif tag.startswith('gr_') or tag=='segment':
            yy=[p[2] for k in ('start','end','mid','at','center') for p in kids(f,k)]
            if yy and max(yy)>135:b.remove(f)
    for start in (106.2,132.7):
        b.append(sx.loads(f'(gr_line (start {start} 135) (end {start+6.5} 135) (stroke (width 0.05)(type default)) (layer "Edge.Cuts"))'))
    return sx.dumps(b)
def draw(name,ang,zoom,pivot,mul=1):
    with tempfile.TemporaryDirectory() as d:
        board=Path(d)/'straight.kicad_pcb'
        board.write_text(scene((HERE/'XQ-straight.step').resolve()))
        with open(name+'.log','w') as log:
            subprocess.run(['kicad-cli','pcb','render','--side','top','-w',str(int(1200*mul)),'-h',str(int(940*mul)),'--background','transparent','--quality','basic','--use-board-stackup-colors','--rotate',ang,'--zoom',str(zoom),'--pivot',pivot,'--light-camera','.14','--light-top','.40','--light-bottom','.40','--light-side','.32','-o',name+'.png',str(board)],stdout=log,stderr=log,check=True)
    a=Image.open(name+'.png').convert('RGBA')
    a.putalpha(a.getchannel('A').point(lambda v:255 if v>=230 else 0))
    bb=a.getchannel('A').getbbox()
    assert min(bb[0],bb[1],a.width-bb[2],a.height-bb[3])>4
    return a.crop(bb)
if __name__=='__main__':
    from compose import export
    back=draw('rear-joint','-63,0,151',.82,'0,0,0',3.6)
    front=draw('front-joint','-53,0,-41',.82,'0,0,0',3.6)
    w=max(front.width,back.width)
    h=max(front.height,back.height)
    sheet=Image.new('RGB',(w*2+520,h+465),'white')
    for i,(im,title) in enumerate([(back,'Pin side'),(front,'SMA side')]):
        x=170+w//2+i*(w+180)
        ImageDraw.Draw(sheet).text((x,146),title,font=font(105),fill='#152f3b',anchor='mm')
        paste(sheet,im,x-im.width//2,292+(h-im.height)//2)
    export(sheet,'XQ-upright')
