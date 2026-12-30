"""Install the release ZIP in a fresh, disposable UE project and exercise the UI."""
import argparse
import json
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

from package_plugin import ROOT, build


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("editor", type=Path, help="UnrealEditor-Cmd.exe")
    parser.add_argument("--zip", type=Path, help="Trusted local SetScope plugin ZIP")
    parser.add_argument("--nullrhi", action="store_true", help="Skip Content Browser readback on a headless machine")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="SetScope Smoke ") as td:
        folder = Path(td)
        project = folder / "Arcade.uproject"
        (folder / "Content").mkdir()
        (folder / "Config").mkdir()
        original = ROOT / "examples/Arcade"
        desc = json.loads((original / "Arcade.uproject").read_text(encoding="utf8"))
        # Verify editor dependencies are enabled by SetScope itself.
        desc["Plugins"] = [p for p in desc["Plugins"] if not p["Enabled"]]
        project.write_text(json.dumps(desc), encoding="utf8")
        (folder / "Config/DefaultEngine.ini").write_bytes((original / "Config/DefaultEngine.ini").read_bytes())
        with zipfile.ZipFile(args.zip or build(folder)) as package:
            package.extractall(folder / "Plugins")
        script = (ROOT / "tools/editor_check.py").as_posix()
        log = folder / "integration.log"
        args = [str(args.editor.resolve()), str(project), f"-ExecutePythonScript={script}",
                "-nullrhi" if args.nullrhi else "-d3d11",
                "-nosound", "-unattended", "-nop4", "-nosplash", "-NoAnalytics", f"-abslog={log.as_posix()}"]
        proc = subprocess.run(args, env=dict(os.environ, SETSCOPE_TEST_SOURCE=str(ROOT)),
                              stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, timeout=160)
        lines = log.read_text(encoding="utf8", errors="replace").splitlines() if log.is_file() else []
        for line in lines:
            if any(term in line for term in ("SETSCOPE_", "LogPython: Error", "SetScope | Tools", "Fatal error")):
                print(line)
        if proc.returncode or not any("SETSCOPE_PLUGIN_OK" in line for line in lines):
            for line in lines[-8:]:
                print(line)
            raise SystemExit("Plugin check failed")


if __name__ == "__main__":
    main()
