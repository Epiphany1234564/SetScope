"""Run the standalone UE integration test using the user's editor installation."""
import argparse
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path, help="Path to UnrealEditor-Cmd.exe or UnrealEditor")
    parser.add_argument("--editor", action="store_true", help="Exercise the full editor and actor selection")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "examples" / "Arcade"
    # UE decodes backslash escapes in quoted script names, including octal paths.
    script = (root / "arcade.py").as_posix()
    log = root / "Saved" / ("setscope-editor.log" if args.editor else "setscope-commandlet.log")
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("", encoding="utf-8")
    mode = [f"-ExecutePythonScript={script}"] if args.editor else ["-run=pythonscript", f"-script={script}"]
    cmd = [str(args.binary.resolve()), str(root / "Arcade.uproject"), *mode, "-nullrhi", "-nosound",
           "-unattended", "-nop4", "-nosplash", "-NoAnalytics", "-NoRestoreOpenAssetTabs", f"-abslog={log}"]
    result = subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    content = log.read_text(encoding="utf-8", errors="replace")
    markers = [line for line in content.splitlines() if "SETSCOPE_ARCADE_OK |" in line]
    if result.returncode != 0 or not markers or (args.editor and "N/A" in markers[-1]):
        print(f"Sample failed. See {log}")
        return 1
    print(markers[-1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
