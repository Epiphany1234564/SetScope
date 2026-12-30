"""Executed by UnrealEditor, using only the installed plugin and a local test level."""
import os
import runpy
from pathlib import Path

import unreal as ue

from setscope import editor, plugin
from setscope.capture import editor_actors
from setscope.output import read_json

project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
assert Path(plugin.__file__).resolve().is_relative_to(project / "Plugins/SetScope")
assert set(plugin._commands) == {"SetScope.Toolbar", "SetScope.Scan", "SetScope.Selection"}
assert ue.ToolMenus.get().find_menu(plugin.BAR)
assert ue.ToolMenus.get().find_menu(plugin.TOOLS)
assert ue.SystemLibrary.get_game_name() == "Arcade"
source = Path(os.environ["SETSCOPE_TEST_SOURCE"])
fixture = runpy.run_path(str(source / "examples/Arcade/arcade.py"))
before, after = fixture["build"]()
base = project / "Saved/SetScope"
base.mkdir(parents=True, exist_ok=True)
(base / "profile.json").write_bytes((source / "profiles/arcade.json").read_bytes())
assert ue.PythonScriptLibrary.execute_python_command(plugin._commands["SetScope.Toolbar"])
window = plugin._panel
assert window is not None and plugin._tick_handle is not None
window.root.update_idletasks()
plugin._tick(0.016)
assert window.report, window.status.get()
assert window.report["totals"]["actors"] == 35
assert window.page.is_file() and read_json(window.page.with_name("report.json"))["session"] == window.report["session"]
assert len(window.tree.get_children()) == len(window.report["findings"]) > 0
initial = window.report["session"]
window.locale.invoke()
window.query.set("T01")
assert len(window.tree.get_children()) == 1
window.pick_all.invoke()
assert len(editor_actors().get_selected_level_actors()) == 29, window.status.get()
window.owners.selection_set(0)
window.select_one()
assert len(editor_actors().get_selected_level_actors()) == 1
window.scan_selection.invoke()
assert window.report["totals"]["actors"] == 1 and window.report["scope"] == "selected", window.status.get()
window.scan_level.invoke()
assert window.report["previous"] and window.report["scope"] == "loaded", window.status.get()
assert all(f["status"] == "same" for f in window.report["findings"])
window.tabs["inventory"].invoke()
window.filters["mesh"].invoke()
window.query.set("Sphere")
assert len(window.tree.get_children()) == 1
assert str(window.browse_button['state']) == 'normal'
window.pick_all.invoke()
assert len(editor_actors().get_selected_level_actors()) == 6
window.query.set("")
window.filters["light"].invoke()
assert str(window.browse_button["state"]) == "disabled"
window.pick_all.invoke()
assert len(editor_actors().get_selected_level_actors()) == 1
window.filters["material"].invoke()
assert str(window.browse_button["state"]) == "disabled"  # transient demo material
window.filters["all"].invoke()
window.query.set("NoSuchSetScopeActor")
assert not window.tree.get_children() and str(window.pick_all["state"]) == "disabled"
editor_actors().clear_actor_selection_set()
prior = window.report
window.scan_selection.invoke()
assert window.report is prior and window.status.get()
try:
    editor.pick(1, initial)
except ValueError:
    pass
else:
    raise RuntimeError("Stale session accepted")
window.root.update_idletasks()
plugin.close()
assert plugin._panel is None and plugin._tick_handle is None
assert ue.PythonScriptLibrary.execute_python_command(plugin._commands["SetScope.Scan"])
assert plugin._panel.report is not None
window = plugin._panel
window.tabs["inventory"].invoke()
window.filters["mesh"].invoke()
window.query.set("Sphere")
counter = 0
keep = getattr(ue, "EditorPythonScripting", None) or ue.EditorPythonScriptingLibrary


def verify_after_slate_tick(delta):
    global counter
    counter += 1
    if counter == 5:
        window.browse_button.invoke()
    if counter < 6:
        return
    assets = [str(a.package_name) for a in ue.EditorUtilityLibrary.get_selected_asset_data()]
    headless = "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    if "/Engine/BasicShapes/Sphere" in assets or headless or counter >= 120:
        ue.unregister_slate_post_tick_callback(handle)
        keep.set_keep_python_script_alive(False)
        ue.log("SETSCOPE_BROWSER_READBACK " + str(assets) + " ticks " + str(counter))
        plugin.close()
        if headless:
            ue.log("SETSCOPE_BROWSER_ASSERTION_SKIPPED_NULLRHI")
        else:
            assert "/Engine/BasicShapes/Sphere" in assets
        ue.log("SETSCOPE_PLUGIN_OK " + ue.SystemLibrary.get_engine_version())


handle = ue.register_slate_post_tick_callback(verify_after_slate_tick)
keep.set_keep_python_script_alive(True)
