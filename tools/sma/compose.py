"""KiCad orthographic views. Common scale within each row. Run after views.py."""
from views import *
sys.path.insert(0,str(next(ROOT.glob('PI - *'))/'options/SMA'))
from strip import CENTRES,SOCKET,OUTER,INNER,DEPTH,WIDTH,HALF_PITCH
ink='#152f3b'
muted='#486571'
teal='#00776f'
names=['XQ','OL','PI']
X=[3,48,93]
widths=[40,40,56]
def txt(page,x,y,t,s=1.92,colour=ink,anchor='mm'):
    ImageDraw.Draw(page).text((mm(x),mm(y)),t,font=font(mm(s)),fill=colour,anchor=anchor)
def export(im,n):
    im.save(OUT/(n+'.png'),dpi=(914.4,914.4))
    im.thumbnail((1860,1400),Image.Resampling.LANCZOS)
    im.save(OUT/(n+'-preview.png'))
    im.thumbnail((1170,900),Image.Resampling.LANCZOS)
    im.save(HERE/(n+'-sm.png'))
def vertical(n,view):
    a=img(n+view)
    if n=='PI':
        a=a.transpose(Image.Transpose.ROTATE_270 if view.endswith('rear') else Image.Transpose.ROTATE_90)
    width=mm(56 if n=='PI' else 40)
    return a.resize((width,round(width*a.height/a.width)),Image.Resampling.LANCZOS)
def panel(views,titles,filename):
    top=6.6
    h=30.76
    page=Image.new('RGB',(mm(152),mm(top+len(views)*h+(len(views)-1)*6.4+3.0)),'white')
    for i,n in enumerate(names):
        x=X[i]
        txt(page,x+widths[i]/2,3.3,'Botaurus-'+n,2.55)
        for j,view in enumerate(views):
            a=vertical(n,view)
            y=top+j*(h+6.4)
            cut=a.crop((0,a.height-mm(h),a.width,a.height))
            paste(page,cut,mm(x),mm(y))
    if len(titles)>1:
        txt(page,76,top+h+3.2,titles[1],1.9,muted)
    export(page,filename)
def full():
    p=Image.new('RGB',(mm(171),mm(158)),'white')
    for n,y,lab in [('XQ',8,'40 × 88.50 mm'),('OL',57,'40 × 154.62 mm'),('PI',99,'83.50 × 56 mm')]:
        a=vertical(n,'').transpose(Image.Transpose.ROTATE_270)
        if n=='PI':
            x=3
            txt(p,94,113,'Botaurus-PI',2.6,ink,'lm')
            txt(p,94,117,lab,1.95,muted,'lm')
            txt(p,94,127,'Shared SMA strip',2.6,ink,'lm')
            txt(p,94,131,'40 × 16.50 mm',1.95,muted,'lm')
            txt(p,94,139,f'SMA centres {2*HALF_PITCH:.2f} mm apart',1.95,muted,'lm')
            txt(p,94,143,'Four GND holes on a 2.54 mm grid',1.95,muted,'lm')
            txt(p,94,147,'One central M2.5 mounting hole',1.95,muted,'lm')
        else:
            x=3
            txt(p,3,y-3.7,'Botaurus-'+n,2.6,ink,'lm')
            txt(p,24,y-3.7,lab,1.95,muted,'lm')
        paste(p,a,mm(x),mm(y))
    export(p,'Full-boards')
def dimensioned():
    # Dimension guide enlarged to 72 pixels per mm. Datum is the trimmed edge.
    s=2
    def point(x,y):return (mm(x*s),mm(y*s))
    p=Image.new('RGB',point(56,28.5),'white')
    a=img('PI-loose').transpose(Image.Transpose.ROTATE_90).resize(point(WIDTH,DEPTH),Image.Resampling.LANCZOS)
    paste(p,a,*point(8,4.85))
    d=ImageDraw.Draw(p)
    def line(a,b,colour=teal,width=.052):
        d.line([point(*a),point(*b)],fill=colour,width=mm(width*s))
    def tick(x,y):
        line((x-.18,y+.18),(x+.18,y-.18),teal,.085)
    def note(x,y,text,size=.93):
        d.text(point(x,y),text,fill=teal,font=font(mm(size*s)),anchor='mm')
    txt(p,56,4.05,'Shared SMA strip',2.55)
    # Outer projection and dimensions. Short centre marks within the holes.
    left,right=8,8+WIDTH
    c1,c2=[left+t for t in CENTRES]
    axis=4.85+SOCKET
    base=4.85+DEPTH
    for cx in [c1,c2]:
        line((cx-.48,axis),(cx+.48,axis))
        line((cx,axis-.48),(cx,axis+.48))
        line((cx,base+.13),(cx,24.28))
    for cx in [left,right]:line((cx,axis+.44),(cx,24.28))
    for x1,x2 in [(left,c1),(c1,c2),(c2,right)]:
        line((x1,23.86),(x2,23.86))
        note((x1+x2)/2,23,f'{x2-x1:.2f}',1.04)
        tick(x1,23.86);tick(x2,23.86)
    for y in [axis,base]:
        line((right+.15 if y==axis else c2+.34,y),(51.45,y))
        tick(51,y)
    line((51,axis),(51,base))
    note(52.9,(axis+base)/2,f'{base-axis:.2f}',1.04)
    txt(p,56,52.7,f'{WIDTH:g} × {DEPTH:g} mm     /     M2.5 at centre     /     Outer R{OUTER:.2f}     /     Inner R{INNER:.2f}',1.91,muted)
    export(p,'Strip-dimensions')
def top_down(bare=False,rear=False):
    # The attached strips point to the left on all boards, as viewed from the front.
    # Apply the same physical scale, including all overhanging sockets.
    suffix='-bare' if bare else ''
    if rear:suffix+='-rear'
    boards={n:vertical(n,suffix).transpose(Image.Transpose.ROTATE_270) for n in names}
    a,b,c=boards['XQ'],boards['OL'],boards['PI']
    margin=mm(4.75)
    gutter=mm(7.25)
    w=margin*2+a.width+c.width+gutter
    top=mm(10.5)
    middle=top+max(a.height,c.height)
    low=middle+mm(12)
    sheet=Image.new('RGB',(w,low+b.height+margin),'white')
    draw=ImageDraw.Draw(sheet)
    def place(name,image,x,y,label_y):
        paste(sheet,image,x,y)
        draw.text((x+image.width//2,label_y),'Botaurus-'+name,font=font(106),fill=ink,anchor='mm')
    place('XQ',a,margin,top+(c.height-a.height)//2,mm(5.35))
    place('PI',c,w-margin-c.width,top,mm(5.35))
    place('OL',b,(w-b.width)//2,low,middle+mm(6.7))
    export(sheet,('Underside' if rear else 'Top-down')+('-bare' if bare else ''))

def breakaway_labels():
    h=30.5
    page=Image.new('RGB',(mm(89),mm(h+8.25)),'white')
    for i,face in enumerate(('-bare','-bare-rear')):
        pic=vertical('XQ',face)
        x=3+i*43
        txt(page,x+20,2.95,['Front','Rear'][i],2.14)
        paste(page,pic.crop((0,pic.height-mm(h),pic.width,pic.height)),mm(x),mm(5.8))
    export(page,'Breakaway-labels')

def readable(bare):
    suffix='-bare-rear' if bare else '-rear'
    a,b,c=[vertical(n,suffix) for n in names]
    c=c.transpose(Image.Transpose.ROTATE_90)
    margin,gap,top=mm(5),mm(7),mm(9)
    lower=top+a.height+mm(10)
    h=max(lower+c.height,top+b.height)+margin
    w=2*margin+c.width+gap+b.width
    page=Image.new('RGB',(w,h),'white')
    draw=ImageDraw.Draw(page)
    for n,im,x,y in [('XQ',a,margin+(c.width-a.width)//2,top),
                     ('PI',c,margin,lower),
                     ('OL',b,margin+c.width+gap,top)]:
        paste(page,im,x,y)
        draw.text((x+im.width//2,y-mm(4.2)),'Botaurus-'+n,font=font(101),fill=ink,anchor='mm')
    print('Upright',page.size)
    export(page,'Underside-upright'+('-bare' if bare else ''))

if __name__=='__main__':
    for bare in (True,False):
        top_down(bare)
        top_down(bare,True)
        readable(bare)
    breakaway_labels()
    panel([''],[''],'Breakaways')
    panel(['-bare','-bare-rear'],['Front','Rear ground links'],'Bare-ends')
    full()
    dimensioned()
