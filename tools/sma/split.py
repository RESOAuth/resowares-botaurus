"""Same-scale XQ views. Separate a KiCad orthographic render at the drilled centreline."""
from views import *
from statistics import median
from compose import txt,ink,muted,export
sys.path.insert(0,str(next(ROOT.glob('PI - *'))/'options/SMA'))
from strip import WIDTH,TABS,DEPTH,GAP
def apart(a):
    px=a.width/WIDTH
    # Check all eight drill centres in the actual image, including the anti-aliasing edge.
    mid=round(a.height-px*(DEPTH+GAP/2))
    centres=[]
    for t in TABS:
        for offset in [-1.60,-.70,.70,1.60]:
            column=int((t+offset)*px)
            bore=[y for y in range(mid-16,mid+17) if a.getpixel((column,y))[3]==0]
            assert abs(len(bore)/px-.55)<.05
            centres.append((min(bore)+max(bore)+1)/2)
    assert max(centres)-min(centres)<1.1
    # Align the cut to a pixel boundary by resampling around the drill centre.
    y=median(centres)
    assert abs(y-mid)<1.5
    h=round(y/px*36)
    lower=mm(DEPTH+GAP/2)
    w=mm(WIDTH)
    def portion(start,end,height):
        return a.resize((w,height),Image.Resampling.LANCZOS,box=(0,start,a.width,end))
    top=portion(0,y,h)
    foot=portion(y,a.height,lower)
    def layout(gap):
        out=Image.new('RGBA',(w,h+lower+mm(gap)),(255,255,255,0))
        out.paste(top,(0,0))
        out.paste(foot,(0,h+mm(gap)))
        return out
    return [layout(0),layout(1)],h
if __name__=='__main__':
    boards,y=apart(img('XQ'))
    labels=['Attached','Separated · 1 mm gap']
    full=Image.new('RGB',(mm(93),mm(10)+boards[1].height),'white')
    for i,(board,name) in enumerate(zip(boards,labels)):
        x=4+45*i
        txt(full,x+20,3.25,name,2.25)
        paste(full,board,mm(x),mm(6.5))
    export(full,'XQ-side-by-side')
    # Crop each view at the same physical position on the left tab.
    zoom=4
    w=mm(9.18)
    close=Image.new('RGB',(mm(85.44),mm(53.9)),'white')
    for i,(board,name) in enumerate(zip(boards,labels)):
        x=3+42.72*i
        txt(close,x+18.36,3.45,name,2.15)
        b=board.crop((0,y-mm(5.62),w,y+mm(5.77)))
        b=b.resize((zoom*w,zoom*b.height),Image.Resampling.LANCZOS)
        paste(close,b,mm(x),mm(6))
    export(close,'XQ-tab-detail')
