"""CLI entry point. Needs only Python 3.10+."""
import argparse
import sys
from pathlib import Path

from . import __version__
from .audit import audit, exit_code
from .output import read_json, save


def main(argv=None):
    p = argparse.ArgumentParser(description="Audit an editor snapshot and compare it with a baseline.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("snapshot", type=Path)
    p.add_argument("--profile", type=Path)
    p.add_argument("--baseline", type=Path)
    p.add_argument("--out", type=Path, default=Path("reports"))
    p.add_argument("--fail-on", choices=["none", "review", "regression"], default="none")
    args = p.parse_args(argv)
    try:
        inputs = {f.resolve() for f in (args.snapshot, args.profile, args.baseline) if f}
        if any((args.out / n).resolve() in inputs for n in ("index.html", "report.json", "findings.csv")):
            raise ValueError("Output would overwrite an input")
        if args.fail_on == "regression" and not args.baseline:
            raise ValueError("Regression gate needs --baseline")
        profile = read_json(args.profile) if args.profile else {}
        if not isinstance(profile, dict):
            raise ValueError("Profile must be a JSON object")
        report = audit(read_json(args.snapshot), profile, read_json(args.baseline) if args.baseline else None)
        if args.baseline and report["previous"] is None:
            raise ValueError("Baseline cannot be null")
        path = save(report, args.out)
        print(f"{len(report['findings'])} findings, {len(report['warnings'])} warnings | {path}")
        return exit_code(report, args.fail_on)
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(f"setscope: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
