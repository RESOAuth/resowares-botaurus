"""Render the fitted breadboard using KiCad 10 and sexpdata. Run with --quick for a preview."""
from pathlib import Path
import subprocess,sys,tempfile
import sexpdata as sp
folder=Path(__file__).resolve().parent
design=folder.parents[1]/'design'
board=sp.loads(next(design.glob('*.kicad_pcb')).read_text().replace('(color "Black")', '(color "#092229F9")'))
def children(d,key):
 return [t for t in d if isinstance(t,list) and str(t[0])==key]
q='--quick' in sys.argv
for fp in children(board,'footprint'):
 for pad in children(fp,'pad'):
  layers=children(pad,'layers')[0]
  if 'F.Paste' in layers:layers.remove('F.Paste')
 if any(sp.Symbol('dnp') in a for a in children(fp,'attr')):
  for m in children(fp,'model'):fp.remove(m)
 if any(prop[1:3]==['Reference','U1'] for prop in children(fp,'property')):
  for name in ([] if '--boards' in sys.argv else ['bench.wrl','plug.step']):
   fp.append([sp.Symbol('model'),(folder/name).as_posix(),sp.loads('(offset(xyz -2.54 0 0))' if name=='bench.wrl' else '(offset(xyz 0 0 0))'),sp.loads('(scale(xyz 1 1 1))'),sp.loads('(rotate(xyz 0 0 0))')])
 for model in children(fp,'model'):
  model[1]=model[1].replace('${KIPRJMOD}',design.as_posix())
with tempfile.TemporaryDirectory() as tmp:
 mock=Path(tmp)/'fit.kicad_pcb'
 mock.write_text(sp.dumps(board))
 if '--boards' in sys.argv:
  macro = Path(tmp)/"expander-render.png"
  subprocess.run(["kicad-cli","pcb","render","--side","top","--background","transparent",
                  "--quality","basic","--use-board-stackup-colors","--zoom","8.5","--pan","1.231,1.045,0",
                  "-w","1904","-h","1904","--light-camera",".11","--light-top",".40","--light-bottom",".40",
                  "--light-side",".28","-o",str(macro),str(mock)],check=True)
  subprocess.run([sys.executable,str(folder/"expander.py"),str(macro)],check=True)
  for fn,side in [('assembly','top'),('rear','bottom')]:
   subprocess.run(['kicad-cli','pcb','render','-w','1250','-h','3620','--zoom','.83','--use-board-stackup-colors','--quality','basic','--light-camera','.11','--light-top','.40','--light-bottom','.40','--light-side','.28','--side',side,'-o',str(folder.parent/(fn+'.png')),str(mock)], check=True)
  sys.exit(0)
 for image,rotation,zoom in [('breadboard','-15,2,-8','.68'),('clearance','0,0,0','.708')]:
  target=folder.parent/(image+('-preview' if q else '')+'.png')
  subprocess.run(['kicad-cli','pcb','render','-w','810' if q else '1610','-h','1350' if q else '2700','--rotate',rotation,'--zoom',zoom,'--use-board-stackup-colors','--quality','basic','--light-camera','.11','--light-top','.40','--light-bottom','.40','--light-side','.28','--side','top','-o',str(target),str(mock)],check=True)
