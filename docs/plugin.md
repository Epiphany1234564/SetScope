# SetScope · Windows editor plugin / 编辑器插件

**[Download v0.2.0 · 下载插件 ZIP](https://github.com/Epiphany1234564/SetScope/releases/download/v0.2.0/SetScope-UE5-Win64-0.2.0.zip)** · [Release and checksums / 发布页](https://github.com/Epiphany1234564/SetScope/releases/tag/v0.2.0) · [5-minute trial / 试用任务](try-it.md)

## 美术快速安装

1. 保存工作并关闭 UE。初次试用可选一个空白项目，打开 `.uproject` 所在目录，找到或新建 `Plugins`。
2. 下载 `SetScope-UE5-Win64-0.2.0.zip`。把里面的 **SetScope** 整个文件夹拖进 `Plugins`。安装包已包含检查代码。源码压缩包和仓库中的 `plugin/` 目录需要另行构建。
3. 重开工程，在 **编辑 → 插件** 搜索 SetScope。若未启用，启用后重启。常规 Windows 编辑器安装不需要自行安装 Python、编译或输入命令。
4. 打开关卡，退出运行或模拟，加载要检查的分区。点关卡工具栏的 **SetScope** 放大镜图标（悬停可见名称），或点 **工具 → SetScope · 扫描关卡**。大关卡可先在视口选几个物件，点 **工具 → SetScope · 扫描选中对象**。

```text
MyProject/
├── MyProject.uproject
└── Plugins/
    └── SetScope/
        ├── SetScope.uplugin
        ├── LICENSE
        └── Content/
            └── Python/
                ├── init_unreal.py
                └── setscope/
```

![中文界面，选中 T01 共享纹理](panel-zh.png)

- **问题清单** 显示超出预算的项目。点一行读右侧建议。**资源清单** 可以查没有超标的对象。按 **Ctrl+F** 搜资源名、路径、Actor 名、文件夹或规则编号。右上角可以切换语言。
- **在内容浏览器定位** 高亮网格、材质或纹理。灯光和临时材质请用 **在关卡选中**。该按钮会替换当前选区。双击右侧单个 Actor 只选它，双击左侧条目选全部关联对象。把焦点切回视口，按 **F** 聚焦。
- **完整报告** 打开离线 HTML，包含材质槽、位置、差异和采集警告。**报告目录** 打开同一轮的 JSON、CSV 等文件。同一地图、相同范围与模式可比较历史结果，请保持分区加载和选区一致。切换地图或修改引用后重新扫描。
- 大关卡采集期间编辑器可能忙碌，进度窗口允许请求取消。未加载分区不会扫描。提示来自静态估算，修改前请对照视觉效果和目标硬件实测。详见[规则](rules.md)。
- 工具不修改或保存资产，不采集遥测。历史保存在工程 `Saved/SetScope/` 下，可能包含项目路径与物件名，勿公开上传。关编辑器后可自行归档旧报告。升级时移出旧的 SetScope 插件文件夹再装新包。卸载时先在插件管理器停用，再关编辑器并移出该文件夹。

**找不到按钮时** 先检查是否多套了一层目录。若工具栏宽度不足，用“工具”菜单。确认 **Python Editor Script Plugin** 和 **Editor Scripting Utilities** 均已启用，再重启。输出日志可搜 `SetScope`。只有 Python 脚本运行环境、缺少 Tk 的自定义引擎可用[源码脚本](install.md)。隐藏或锁定的对象可能无法被选中。定位引擎自带方块时可开启内容浏览器的“显示引擎内容”。

## Install and review

1. Save and close UE. Extract the **SetScope** folder from the plugin ZIP beside your project's other plugins. Create `Plugins` beside the `.uproject` if needed. Check the tree above. The GitHub source ZIP requires a build step.
2. Reopen your project and check **Edit → Plugins**. Enable SetScope and restart if needed. The plugin requests the editor scripting dependencies. No separate Python installation, console or C++ build is required on the tested engines.
3. Open a map outside Play or Simulate. Load the relevant cells. Choose the level toolbar **SetScope** magnifying glass (hover for its name) or **Tools → SetScope · Scan level**. To start small, select a few actors and choose **SetScope · Scan selection**.
4. Pick a finding for advice. Switch to **Inventory** even if nothing is flagged. **Ctrl+F** searches asset paths, actor labels, folders and rule IDs. Use the top right language switch.
5. **Find in Content Browser** highlights a mesh, material or texture. For lights or transient materials use **Select actors**. This replaces your current selection. Double-click an actor on the right to pick just one, or a row on the left for all owners. Return focus to the viewport and press **F** to frame them.
6. **Open HTML** shows slot evidence, locations, warnings and comparisons. **Files** opens the local exports. Keep the same loaded cells and selection between scans for meaningful comparisons. Rescan after a map or reference change.

![English panel with an example texture finding](panel.png)

Large collections may block the editor during scanning. You can request cancellation in the progress dialog. [Static checks](rules.md) exclude unloaded cells. Confirm any proposed change visually and on target hardware. The tool does not edit or save assets or collect telemetry. Reports under `Saved/SetScope/` may contain private paths and names. Archive old scans locally as needed.

**Troubleshooting.** Check folder nesting and try the Tools menu on narrow screens. Check **Python Editor Script Plugin** and **Editor Scripting Utilities**, restart and search the Output Log for `SetScope`. Use the [script workflow](install.md) on a custom Python build without Tk. Hidden or locked actors can block selection. Enable Show Engine Content for engine shapes. To uninstall, disable the plugin, close UE and move its folder out of the project. Replace the entire folder when upgrading.

## Compatibility and reproducible checks / 实测范围

Windows editor preview. The modeless Tk window is attached to the UE main window through Slate. It does not dock as a tab. Mac, Linux, custom Python distributions and other UE builds remain unverified. No runtime UI. Test project packaging separately before adopting it in a shipping pipeline.

本版为跟随 UE 主窗口的非模态浮动面板，暂不支持停靠。以下为 Windows 下实测的两个版本。其他版本、系统及游戏打包流程尚未验证。

| Windows | Plugin ZIP + D3D11 | Content Browser readback | NullRHI sample |
| --- | --- | --- | --- |
| UE 5.4.4 | Pass | Sphere | Commandlet + editor |
| UE 5.8.4 | Pass | Sphere | Commandlet + editor |

For contributors, run from a trusted checkout with Python 3.10+ and a local Windows editor. The first command combines the plugin descriptor and the shared core into `dist/`. The second installs the ZIP in a temporary project, executes the registered toolbar command, invokes panel controls, checks the report and queries the actual editor selection. It does not simulate a physical mouse click. Use `--nullrhi` only for a partial run without a Content Browser assertion.

```powershell
python tools/package_plugin.py
python tools/check_plugin.py "D:/UE_5.4/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" --zip dist/SetScope-UE5-Win64-0.2.0.zip
```
