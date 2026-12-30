"""Rebuild the v0.1 SMA review sheets and nominal fit report."""
from pathlib import Path
import subprocess, tempfile, sys
folder=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as work:
    def run(script,report=False):
        return subprocess.run([sys.executable,str(folder/(script+'.py'))],cwd=work,
                    check=True,text=True,stdout=subprocess.PIPE if report else None).stdout
    checks=run('verify',True)+run('assembly',True)
    print(checks,flush=True)
    (folder/'checks.txt').write_text(checks)
    run('views')
    run('compose')
