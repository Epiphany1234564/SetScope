"""Run from Unreal with one or more actors selected."""
import sys
from pathlib import Path

root = str(Path(__file__).resolve().parents[1])
if root not in sys.path:
    sys.path.insert(0, root)

from setscope.editor import scan

scan(selected=True)
