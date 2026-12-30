# Installation and operation · 安装与运行

**[Install the one-click Windows plugin · 安装一键扫描插件](plugin.md)** · [Artist trial · 美术试用](try-it.md)

The steps below are for the optional source workflow. 下文仅供选择源码脚本或自动化运行的用户参考。

## Editor · 编辑器

Use a trusted checkout. Keep `setscope/` (including `report.html`) beside `editor/`. Avoid copying the tool into a packaged game's content. In **Edit → Plugins**, enable **Python Editor Script Plugin** and **Editor Scripting Utilities**. Restart and open a saved level outside PIE. Load the relevant World Partition cells. Choose **Tools → Execute Python Script** and select `editor/scan.py` or `editor/selected.py`. UE menu labels vary. Alternatively, in the Output Log's **Cmd** input run the following, replacing the absolute path.

请保留完整目录，在“编辑 → 插件”中启用上述两个插件并重启。退出 PIE，打开已保存的地图并加载要检查的分区。找不到执行入口时，在输出日志的 **Cmd** 模式执行以下命令，替换为你的实际路径。

```text
py "D:/Tools/SetScope/editor/scan.py"
```

In **Python** mode after the first scan, these calls repeat the scan. Full-editor findings also display an `ss.pick` command with a session ID. Use it only from your latest local report, then press **F** in the viewport. It selects whole actors, including owners of instanced meshes. A stale session, missing actor or locked selection raises an error. Always rescan after level changes.

首次运行后可在 **Python** 模式使用以下命令。完整编辑器报告内的 `ss.pick` 命令只对应最近一次扫描。它选中持有组件的 Actor，无法逐个选中实例。若关卡有改动、选区被锁或命令已过期，请重新扫描。

```python
import setscope.editor as ss
ss.scan()
ss.scan(selected=True)
```

Under `<Project>/Saved/SetScope/<map>-loaded-<mode>/<UTC>/` or `<map>-selected-<mode>/<UTC>/`, open `index.html` manually if the browser does not launch. Keep `snapshot.json` for future comparisons, `report.json` for tool integration, and `findings.csv` for current findings. Each standard scan creates a new directory. Delete only historical runs you no longer need. Scans are synchronous, so start with a small selection on large maps.

报告在工程 `Saved/SetScope` 下按地图、范围和 UTC 时间分目录保存。浏览器没有自动打开时，手动打开 `index.html`。保留快照做后续对比，表格导出只列本次触发项。大型关卡建议先选小范围试扫，过程中编辑器可能暂时等待。

## Budgets and history · 预算与历史

Create `<Project>/Saved/SetScope/profile.json` for local overrides, for example `{"texture_side":4096,"slots":6}`. Other fields use built-in defaults. The latest snapshot in this map and scope folder is considered automatically. Mismatched map, engine version, capture mode, scope or selected actor paths prevent comparison. In those cases automatic history starts a fresh report and logs why. An explicit incompatible baseline fails. Both snapshots are evaluated under the current profile. Keep streaming cells, data layers, engine configuration and capture mode consistent.

在上述文件中只填写需要覆盖的预算项。自动对比采用同地图、同范围目录中最新的快照，两侧用当前预算重算。引擎版本、地图、采集模式、范围或选中 Actor 路径不一致时，自动历史会跳过并记录原因。手动指定不兼容基线会报错。请自行保持加载分区、数据层和采集模式一致。不同未保存地图可能共用临时路径。

## Sample project

`examples/Arcade/Arcade.uproject` is a blank, content-only project. The script builds 29 mesh actors, a camera and six movable lights, captures a baseline, changes six lantern meshes, narrows the lights and disables shadows on three. It uses transient materials, without saving a map or redistributing Epic assets. Close the sample before running these commands. Example PowerShell from the checkout root, using UE's bundled Python on Windows:

示例工程打开时是空场景。请在仓库根目录运行下面的脚本，由引擎临时生成廊道、抓取前后快照并执行断言。执行前关闭已打开的示例工程，替换 UE 路径。第二条测试会启动完整编辑器，验证选中 Actor 并自动退出。

```powershell
$ue = "D:\UE_5.4\Engine\Binaries"
$python = "$ue\ThirdParty\Python3\Win64\python.exe"
& $python tools/run_sample.py "$ue\Win64\UnrealEditor-Cmd.exe"
& $python tools/run_sample.py "$ue\Win64\UnrealEditor-Cmd.exe" --editor
```

Expect `SETSCOPE_ARCADE_OK` and `examples/Arcade/Saved/SetScope/index.html`. To inspect the geometry, open the blank Arcade project and run `examples/Arcade/arcade.py` manually from the editor. Do not save the transient content. Close without saving. The checked-in fixtures are from the 5.4.4 commandlet. Other engines can produce different mesh data.

成功标识为 `SETSCOPE_ARCADE_OK`。报告保存在上述目录。若要看几何布局，可打开空白 Arcade 工程，从编辑器手动执行 `examples/Arcade/arcade.py`，看完直接关闭，不保存临时资源。随附快照来自 5.4.4 命令模式。

## Commandlet · 无界面扫描

For a trusted project with the plugins enabled, set the package path without `.umap`. If specified, the output directory must be new. Use a fresh PowerShell session or clear the environment variables afterward. No browser or selection is used.

仅在可信工程中使用。地图使用包路径，省略扩展名。指定输出路径时必须是新目录。执行后关闭本次终端或清理环境变量。

```powershell
$env:SETSCOPE_MAP = "/Game/Maps/Town"
$env:SETSCOPE_OUT = "D:\Audits\Town-01"
$script = (Resolve-Path .\editor\scan.py).Path.Replace('\','/')
& "$ue\Win64\UnrealEditor-Cmd.exe" "D:\Art\Town.uproject" -run=pythonscript "-script=$script" -nullrhi -unattended -nop4 -nosound
```

Optional paths include `SETSCOPE_PROFILE` and `SETSCOPE_BASELINE`. A custom output disables automatic history. Use the following offline CLI to check a change. This example deliberately exits 1 for a real increase in the fixture despite a decrease in the total.

可用 `SETSCOPE_PROFILE` 和 `SETSCOPE_BASELINE` 指定预算及快照。自定义输出目录时不自动查找历史。以下离线示例因柱体总量上升，预期返回 1。

```sh
python -m setscope examples/after.json --baseline examples/before.json --profile profiles/arcade.json --out reports/review --fail-on regression
```

| Exit | Meaning / 含义 |
|---|---|
| 0 | Report written with no blocking condition / 默认只生成报告或已通过检查 |
| 1 | `review` priority found, or `regression` saw a new or higher finding at either priority / 命中选定条件 |
| 2 | Invalid input, incompatible baseline or I/O failure / 输入、对比或读写错误 |
| 3 | Explicit gate with incomplete fields in either snapshot / 开启检查时任一侧有采集缺失 |

The offline CLI overwrites its three generated files in `--out`. Keep unrelated files elsewhere. Do not enable `--fail-on` before agreeing on project budgets. If `import unreal` fails, use UE to capture and ordinary Python to analyse. If the wrong code version is loaded, restart the editor after updating. See [Epic's Python guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python).

离线命令会覆盖输出目录中同名的三个报告文件。先和团队校准预算。普通 Python 不提供 `unreal`，只用于快照分析。工具更新后重启编辑器，避免使用旧模块。
