"""Execute from Unreal's Tools menu, Python console, or PythonScript commandlet."""
import sys
from pathlib import Path

root = str(Path(__file__).resolve().parents[1])
if root not in sys.path:
    sys.path.insert(0, root)

from setscope.editor import run

run()
