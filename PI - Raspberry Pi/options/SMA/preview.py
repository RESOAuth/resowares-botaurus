"""Render the flat assembly and the trimmed upright fit study. Requires KiCad 10."""
import os,sys,subprocess,tempfile
from pathlib import Path
import sexpdata as sx
here=Path(__file__).resolve().parent
E=here.parents[1]
design=E/'options/SMA'
board=next(design.glob('*.kicad_pcb'))
def kids(a,k):return [s for s in a if isinstance(s,list) and s and str(s[0])==k]
def key(a,k):return next(iter(kids(a,k)),[None,None])[1]
def main(name,ang,zoom,mul=1,quality='basic',pivot='0,0,0'):
 m=sx.loads(board.read_text().replace('(color "Black")','(color "#092229F9")'))
 style=name.split('-')[0]
 up=style in ('up','edge')
 aerial='ants' in name
 models=[]
 if up or style=='flat':
  models=[E/'docs/fit/Pi-5-envelope.step',Path.cwd()/(style+'.step')]
  if aerial:models.append(Path.cwd()/(style+'-ants.step'))
 for f in m[:]:
  if not isinstance(f,list):continue
  tag=str(f[0])
  if tag=='footprint':
   if up and key(f,'at')<105: m.remove(f);continue
   for pad in kids(f,'pad'):
    layers=kids(pad,'layers')[0]
    if 'F.Paste' in layers:layers.remove('F.Paste')
   if any(p[1:3]==['Reference','H1'] for p in kids(f,'property')):
    for src in models:
     f.append(sx.loads(f'(model "{src.resolve().as_posix()}" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))'))
   for md in kids(f,'model'):
    md[1]=md[1].replace('${KIPRJMOD}',design.as_posix())
    if name.startswith('pads') or any(sx.Symbol('dnp') in a for a in kids(f,'attr')): f.remove(md)
  elif up:
   if tag=='zone' and min(q[1] for q in kids(kids(kids(f,'polygon')[0],'pts')[0],'xy'))<105:m.remove(f)
   if tag in ('gr_arc','gr_line','gr_text','segment','gr_circle','gr_rect'):
    coords=[q[1] for k in ('start','end','mid','center','at') for q in kids(f,k)]
    if min(coords)<105 or (tag=='gr_line' and key(f,'layer')=='Edge.Cuts' and max(coords)==105):m.remove(f)
 if up:
  for a,b in [(73.5,88),(108,122.5)]:
   m.append(sx.loads(f'(gr_line (start 105 {a})(end 105 {b})(stroke (width 0.05)(type default))(layer "Edge.Cuts"))'))
 with tempfile.TemporaryDirectory() as folder:
  p=Path(folder)/'temporary.kicad_pcb';p.write_text(sx.dumps(m))
  with open(name+'.log','w') as f:
   subprocess.run(['kicad-cli','pcb','render','--side',('bottom' if 'rear' in name else 'top'),'-w',str(int((1340 if aerial else 1650)*float(mul))),'-h',str(int((1680 if aerial else 1200)*float(mul))),'--rotate',ang,'--zoom',zoom,'--pivot','-2.308,1.451,0' if name=='tab' else pivot,'--use-board-stackup-colors','--quality',quality,'--light-camera','.14','--light-top','.40','--light-bottom','.40','--light-side','.30','-o',name+'.png',str(p)],check=True,stdout=f,stderr=f)
if __name__=='__main__': main(*sys.argv[1:])
