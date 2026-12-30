"""The only bridge between editor actions, the modeless panel and Slate."""
import os
import traceback
import webbrowser
from pathlib import Path

import unreal as ue

from . import editor

TOOLS = "LevelEditor.MainMenu.Tools"
BAR = "LevelEditor.LevelEditorToolBar.User"
_panel = None
_tick_handle = None
_shutdown_handle = None
_in_tick = False
_commands = {}


def chinese():
    try:
        return ue.InternationalizationLibrary.get_current_language().lower().startswith("zh")
    except AttributeError:
        return False


def install():
    global _shutdown_handle
    menus = ue.ToolMenus.get()
    zh = chinese()
    for name, text, selected, toolbar in [
        ("SetScope.Scan", "SetScope · 扫描关卡" if zh else "SetScope · Scan level", False, False),
        ("SetScope.Selection", "SetScope · 扫描选中对象" if zh else "SetScope · Scan selection", True, False),
        ("SetScope.Toolbar", "SetScope", False, True),
    ]:
        menu_name = BAR if toolbar else TOOLS
        menu = menus.extend_menu(menu_name)
        menus.remove_entry(menu_name, "SetScope", name)
        kind = ue.MultiBlockType.TOOL_BAR_BUTTON if toolbar else ue.MultiBlockType.MENU_ENTRY
        entry = ue.ToolMenuEntry(name=name, type=kind)
        entry.set_label(text)
        tip = (("扫描选中对象" if selected else "扫描已加载关卡并查看场景报告") if zh else
               ("Audit the selected actors" if selected else "Scan loaded actors and review art budgets"))
        entry.set_tool_tip("SetScope · " + tip)
        entry.set_icon("EditorStyle", "Icons.Search")
        # Constant commands only. No paths, actor labels or report content are executable.
        command = f"import setscope.plugin as _ss; _ss.show({selected})"
        entry.set_string_command(ue.ToolMenuStringCommandType.PYTHON, "", command)
        menu.add_menu_entry("SetScope", entry)
        _commands[name] = command
    menus.refresh_all_widgets()
    if _shutdown_handle is None:
        _shutdown_handle = ue.register_python_shutdown_callback(close)
    ue.log("SetScope | Tools menu and level toolbar installed")


def check_editor():
    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    if levels.is_in_play_in_editor():
        raise RuntimeError("Stop Play or Simulate first / 请先退出运行或模拟")


class Actions:
    def scan(self, selected):
        check_editor()
        message = "SetScope · 扫描场景" if chinese() else "SetScope · Scanning actors"
        with ue.ScopedSlowTask(100.0, message) as task:
            task.make_dialog_delayed(0.65, True)
            last = 0.0

            def progress(index, total):
                nonlocal last
                if task.should_cancel():
                    raise InterruptedError("Scan cancelled / 已取消扫描")
                current = 95.0 * index / max(total, 1)
                task.enter_progress_frame(current - last, f"{message}  {index} / {total}")
                last = current

            page = editor.scan(selected, open_browser=False, progress=progress)
            task.enter_progress_frame(100.0 - last)
        return editor.latest(), page

    def select(self, group, number, session, owner=None):
        check_editor()
        return editor.select_row(group, number, session, owner)

    def browse(self, group, number, session):
        check_editor()
        row = editor.live_row(group, number, session)
        path = row["target"]
        if row.get("kind") == "light" or row.get("rule", "").startswith("L"):
            raise ValueError("Use actor selection for lights / 灯光请使用选中对象")
        assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
        if not assets.does_asset_exist(path):
            raise ValueError("Asset unavailable. Rescan / 资源不可用，请重新扫描")
        ue.EditorAssetLibrary.sync_browser_to_objects([path])

    def open_report(self, page, folder=False):
        if not page or not Path(page).is_file():
            raise ValueError("Report unavailable / 请重新扫描")
        if folder:
            os.startfile(str(page.parent))
        elif not webbrowser.open(page.resolve().as_uri()):
            raise RuntimeError("Open index.html from the report folder / 请从报告目录打开 index.html")


def show(selected=False):
    global _panel, _tick_handle
    try:
        if _panel is None:
            from .panel import Panel
            panel = Panel(Actions(), chinese(), close)
            _panel = panel
            # wm_frame is the decorated top-level HWND. winfo_id is Tk's child.
            ue.parent_external_window_to_slate(int(panel.root.wm_frame(), 0),
                                               ue.SlateParentWindowSearchMethod.MAIN_WINDOW)
            _tick_handle = ue.register_slate_post_tick_callback(_tick)
        _panel.present()
        _panel.scan(selected)
        return _panel
    except Exception as exc:
        ue.log_error(traceback.format_exc())
        close()
        ue.EditorDialog.show_message("SetScope", str(exc), ue.AppMsgType.OK)
        return None


def _tick(_delta):
    global _in_tick
    if _in_tick or _panel is None:
        return
    _in_tick = True
    try:
        _panel.pump()
    except Exception:
        ue.log_error(traceback.format_exc())
        close()
    finally:
        _in_tick = False


def close():
    global _panel, _tick_handle
    if _tick_handle is not None:
        ue.unregister_slate_post_tick_callback(_tick_handle)
        _tick_handle = None
    if _panel is not None:
        panel, _panel = _panel, None
        panel.destroy()
