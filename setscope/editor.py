"""Entry points for the editor. Saved history is local to the current project."""
import os
import re
import webbrowser
import uuid
from datetime import datetime, timezone
from pathlib import Path

import unreal as ue

from .audit import audit
from .capture import capture, editor_actors, world_name
from .output import dump, read_json, save

_latest = None


def scan(selected=False, *, out=None, profile=None, baseline=None, open_browser=True, progress=None):
    """Save one immutable run. Explicit baselines take precedence over auto-history."""
    global _latest
    snap = capture(selected, progress)
    saved = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))
    base = saved / "SetScope"
    if profile is None and (base / "profile.json").is_file():
        profile = base / "profile.json"
    limits = read_json(profile) if profile else {}
    if not isinstance(limits, dict):
        raise ValueError("Profile must be a JSON object")
    if out is None:
        folder = re.sub(r"[^\w.-]", "_", snap["scene"])[-72:]
        history = base / (folder + "-" + snap["scope"] + "-" + snap["mode"])
        last = sorted(history.glob("*/snapshot.json")) if history.is_dir() else []
        if baseline is None and last:
            try:
                candidate = read_json(last[-1])
                audit(snap, limits, candidate)
                baseline = last[-1]
            except (ValueError, OSError, OverflowError) as exc:
                ue.log_warning(f"SetScope: skipped previous scan ({exc})")
        out = history / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    report = audit(snap, limits, read_json(baseline) if baseline else None)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    if snap["mode"] == "editor":
        report["session"] = uuid.uuid4().hex[:12]
    page = save(report, out)
    (out / "snapshot.json").write_text(dump(snap), encoding="utf-8")
    if baseline:
        (out / "compared-with.txt").write_text(str(Path(baseline).resolve()), encoding="utf-8")
    _latest = report
    ue.log(f"SetScope | {len(report['findings'])} findings | {page}")
    if open_browser:
        webbrowser.open(page.resolve().as_uri())
    return page


def pick(number, session):
    """Select affected actors from the latest in-memory report (1-based, original order)."""
    return select_row("findings", number, session)


def latest():
    """Return in-memory data, never rehydrate actionable controls from a disk report."""
    return _latest


def live_row(group, number, session):
    if _latest is None or not session or session != _latest.get("session") or world_name() != _latest["scene"]:
        raise ValueError("Scan the current world first")
    if group not in ("findings", "inventory") or type(number) is not int or not 1 <= number <= len(_latest[group]):
        raise ValueError("Use a row number from the latest editor report")
    return _latest[group][number - 1]


def select_row(group, number, session, owner=None):
    row = live_row(group, number, session)
    wanted = set(row["actors"])
    if owner is not None:
        if owner not in wanted:
            raise ValueError("Actor does not belong to this result")
        wanted = {owner}
    system = editor_actors()
    found = [a for a in system.get_all_level_actors() if a.get_path_name() in wanted]
    if not found or len(found) != len(wanted):
        raise ValueError("Scene changed. Run a fresh scan")
    system.set_selected_level_actors(found)
    if {a.get_path_name() for a in system.get_selected_level_actors()} != wanted:
        raise RuntimeError("Selection was blocked. Use the interactive editor and check hidden or locked layers")
    return len(found)


def run():
    """Commandlet settings are explicit to avoid accidentally loading over an open map."""
    args = ue.SystemLibrary.get_command_line().lower()
    if "-run=pythonscript" not in args:
        return scan()
    level = os.environ.get("SETSCOPE_MAP", "")
    if not level.startswith("/Game/"):
        raise ValueError("Set SETSCOPE_MAP to a /Game/ map package, e.g. /Game/Maps/Demo")
    if not ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level(level) or world_name() != level:
        raise ValueError(f"Could not open {level}")
    return scan(out=os.environ.get("SETSCOPE_OUT"), profile=os.environ.get("SETSCOPE_PROFILE"),
                baseline=os.environ.get("SETSCOPE_BASELINE"), open_browser=False)
