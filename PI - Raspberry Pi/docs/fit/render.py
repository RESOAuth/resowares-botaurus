"""Create photos of the KiCad assembly and illustrative Raspberry Pi 5 envelope with KiCad 10."""
import os,sys,subprocess,tempfile
import sexpdata as s
from pathlib import Path
here=Path(__file__).resolve().parent
docs=here.parent
design=docs.parent/'design'
board=next(design.glob('*.kicad_pcb'))
def kids(x,k):return [v for v in x if type(v)==list and v and str(v[0])==k]
quick='--quick' in sys.argv
def render(path,fn,w,h,angle,zoom,side='top'):
 img=(Path.cwd() if quick else docs)/(fn+'.png')
 subprocess.run(['kicad-cli','pcb','render','--side',side,'-w',str(w//3 if quick else w),'-h',str(h//3 if quick else h),'--rotate',angle,'--zoom',zoom,'--use-board-stackup-colors','--quality','basic','--light-camera','.11','--light-top','.40','--light-bottom','.40','--light-side','.28','-o',str(img),str(path)],check=True)
with tempfile.TemporaryDirectory() as folder:
 for name in ['mounted','front','rear','bare']:
  if any(t in sys.argv for t in ['mounted','front','rear','bare']) and name not in sys.argv: continue
  scene=s.loads(board.read_text().replace('(color "Black")', '(color "#092229F9")'))
  for fp in kids(scene,'footprint'):
   for pad in kids(fp,'pad'):
    layers=kids(pad,'layers')[0]
    if 'F.Paste' in layers:layers.remove('F.Paste')
   if name=='mounted' and any(p[1:3]==['Reference','H1'] for p in kids(fp,'property')):
    fp.append(s.loads('(model "envelope" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))'))
    fp[-1][1]=(here/'Pi-5-envelope.step').as_posix()
   for m in kids(fp,'model'):
    m[1]=m[1].replace('${KIPRJMOD}',design.as_posix())
    if name=='bare':fp.remove(m)
  mock=Path(folder)/'mock.kicad_pcb'
  mock.write_text(s.dumps(scene))
  if name=='mounted': render(mock,name,3300,2340,'-29,-31,-18','.65')
  else:render(mock,name,2250,1980,'0,0,0','.91','bottom' if name=='rear' else 'top')
