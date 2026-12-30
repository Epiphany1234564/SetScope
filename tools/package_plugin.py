"""Build a reproducible, self-contained, content-only Windows editor plugin."""
import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from setscope import __version__


def build(folder):
    descriptor = ROOT / "plugin/SetScope"
    manifest = descriptor / "SetScope.uplugin"
    if json.loads(manifest.read_text(encoding="utf8"))["VersionName"] != __version__:
        raise ValueError("Plugin and audit core versions differ")
    sources = {"SetScope.uplugin": manifest, "LICENSE": ROOT / "LICENSE",
               "Content/Python/init_unreal.py": descriptor / "Content/Python/init_unreal.py"}
    for name in ("__init__.py", "audit.py", "capture.py", "editor.py", "output.py", "plugin.py",
                 "panel.py", "ui_model.py", "rules.py", "schema.py", "report.html"):
        sources["Content/Python/setscope/" + name] = ROOT / "setscope" / name
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"SetScope-UE5-Win64-{__version__}.zip"
    with zipfile.ZipFile(dest, "w") as archive:
        for name, path in sorted(sources.items()):
            info = zipfile.ZipInfo("SetScope/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_text(encoding="utf-8").encode("utf-8"),
                             compress_type=zipfile.ZIP_DEFLATED)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="dist")
    print(build(parser.parse_args().out))
