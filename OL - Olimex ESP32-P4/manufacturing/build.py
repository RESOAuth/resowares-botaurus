"""Build the Botaurus-OL v0.1 assembly review package."""
from pathlib import Path
import subprocess
import sys

script = Path(__file__).resolve().parents[2] / "tools/sma/packages.py"
subprocess.run([sys.executable, str(script), "OL"], check=True)
