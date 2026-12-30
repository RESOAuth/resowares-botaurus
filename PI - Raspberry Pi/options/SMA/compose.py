"""Assemble clean review sheets from native KiCad views. Pillow and Arial or DejaVu Sans."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
out=Path(__file__).resolve().parent
fonts=('/System/Library/Fonts/Supplemental/Arial Bold.ttf','arialbd.ttf','DejaVuSans-Bold.ttf')
def font(sz):
    for f in fonts:
        try:return ImageFont.truetype(f,sz)
        except OSError:pass
    raise ValueError('Install Arial or DejaVu Sans')
def load(n,trim=True):
    a=Image.open(n+'.png').convert('RGBA')
    alpha=a.getchannel('A').point(lambda c:255 if c>=248 else 0)
    a.putalpha(alpha)
    return a.crop(alpha.getbbox()) if trim else a
def save(i,n):
    i.save(out/(n+'.png'),dpi=(300,300))
    i.thumbnail((1280,940),Image.Resampling.LANCZOS)
    i.save(n+'-check.png')
def mount(canvas,part,cx,bottom,w,h):
    im=part.copy()
    im.thumbnail((w,h),Image.Resampling.LANCZOS)
    canvas.paste(im,(cx-im.width//2,bottom-im.height),im)
def caption(page,text,x,y,sz=60):
    ImageDraw.Draw(page).text((x,y),text,font=font(sz),fill='#172f37',anchor='mm')
def pair(parts,words,n,width):
    margin=72
    h=round(parts[0].height*width/parts[0].width)
    page=Image.new('RGB',(2*width+margin*3,h+224),'white')
    for k,(part,word) in enumerate(zip(parts,words)):
        x=margin+width//2+k*(width+margin)
        caption(page,word,x,76)
        mount(page,part,x,h+152,width,h)
    save(page,n)
def detail(n,rev):
    a=load(n,False)
    # Include the entire tab, with the board's pin 1 legend outside the frame.
    u=(.096,.864) if not rev else (.136,.904)
    return a.crop((round(u[0]*a.width),round(.077*a.height),round(u[1]*a.width),round(.825*a.height)))
pair([detail('tab',False),detail('tab-rear',True)],['Front','Rear ground link'],'Snap-detail',1430)
pair([load('plan'),load('rear')],['Front','Rear'],'PI-SMA-board',1960)
kinds=['edge','flat','up']
if all(Path(k+'-jack.png').is_file() for k in kinds):
    page=Image.new('RGB',(4330,3420),'white')
    for i,(k,label) in enumerate(zip(kinds,['Edge mount','Flat strip','Upright strip'])):
        x=765+1400*i
        caption(page,label,x,107,78)
        mount(page,load(k+'-jack'),x,1290,1310,1030)
        mount(page,load(k+'-fitted-ants'),x,3325,1320 if k!='flat' else 1250,1810)
    d=ImageDraw.Draw(page)
    d.line((143,1415,4187,1415),fill='#d5dfe3',width=4)
    save(page,'Snap-assembly')
    for kind in kinds:
        a=load(kind+'-fitted-ants')
        sheet=Image.new('RGB',(a.width+160,a.height+160),'white')
        sheet.paste(a,(80,80),a)
        sheet.save(out/(kind+'-antennas.png'),dpi=(300,300))
