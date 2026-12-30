# Why this workflow

An artist reviewing a texture change often needs the exact actors and slots behind it, followed by a way to compare another pass on the same level. The aim is to shorten that review using editor data that can be checked without sending a project to a service.

## Evidence and alternatives

- An [Epic forum question about mesh references](https://forums.unrealengine.com/t/finding-all-references-actors-to-a-static-mesh-in-a-level/239536) asks for counts and actor names. The replies already point to built-in asset selection and Statistics. Another [level placement question](https://forums.unrealengine.com/t/how-to-find-an-asset-thats-been-placed-in-a-level/1160454) highlights renamed actors and meshes inside Blueprints. These are public problem reports, with no claim that the authors use this project.
- A [discussion about scene triangle counts](https://forums.unrealengine.com/t/show-triangle-count/6353) illustrates why multiplying mesh triangles by instance count and measuring rendered geometry answer different questions.
- [Asset Auditor](https://github.com/DivyanshuKumarSharma/AssetAuditor) documents MIT-licensed asset validation, fixes and a commandlet. [UE Asset Validator](https://github.com/markiz2391/ue-asset-validator) documents MIT-licensed folder checks, configurable rules, fixes and reports. Both are useful references for asset hygiene. [OptiLogger](https://github.com/vicvasper/Optilogger_UE5.x) documents a wider level inventory and JSON export. Public visibility alone says little about code reuse rights. No external implementation was copied.
- The [Epic editor Python guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python), [StaticMesh API](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/StaticMesh) and [MaterialEditingLibrary API](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MaterialEditingLibrary?application_version=5.4) inform the capture boundary. An editor subsystem available interactively can be absent in a commandlet. The implementation queries the mesh directly.

**Design choice.** Prioritize an offline, bilingual workflow connecting a texture candidate to its material slots and actor owners, with a repeated scan under shared budgets. Built-in tools are often enough for a single selection. Test the added value by asking artists to locate an affected prop, explain one flag and compare an iteration. No adoption or speedup is assumed.

## Boundaries and data flow

1. `editor/scan.py` loads the import path. `setscope/editor.py` handles explicit commandlet map loading, local history and optional actor selection. `capture.py` is a read-only collector with per-run caches keyed by full object path. It does not enumerate every project asset. Each failed read records a count and one example.
2. `schema.py` validates version 1 snapshots. They contain scene, engine, scope, warnings, actor paths/labels/folders/origins, component counts, ordered slot references, light data and dictionaries of unique descriptors. See [the recorded input](../examples/after.json). Fields that could not be read may be null. Unknown schemas, duplicate identities, invalid counts or dangling references fail early.
3. `audit.py` builds a reverse index once per snapshot. Aggregate using counts instead of expanding instances. `rules.py` separates bilingual guidance and thresholds from the traversal. A comparison reevaluates both inputs under the same overrides. Current and previous values stay available for review.
4. `output.py` writes structured output, guards spreadsheet text and embeds data as escaped JSON in `report.html`. The report uses browser DOM text nodes and no remote assets. Rendering a large scene still costs memory proportional to captured records and links. Start with a selection on dense maps.
5. Normal Python runs the offline code without importing `unreal`. Only real engine runs can validate reflection and world access. Use version-specific checks when behavior differs. Keep new schemas explicit, preserve old fixtures and ship a documented migration before invalidating baselines.

## Editor panel

The [plugin build](plugin.md) bundles the same collector, rules and report template as the CLI. The startup script registers only constant menu commands. The Windows panel handles UI events in bounded Slate callbacks on the game thread. It never runs a separate Tk main loop. Collection runs synchronously with cancellation checks during actor enumeration. For very large scenes, prefer a selection.

The UI filters and pages the original report indices. Actions use the current in-memory session, map and actor paths. A disk report cannot restore a live selection. The tool can change editor selection on explicit request. It does not modify assets. The Tk window floats and requires the engine's Tk runtime.

## 中文摘要

公开讨论表明，美术人员需要知道资源的实际摆放次数、蓝图中的引用位置，以及场景理论三角形和渲染统计为何不同。已有开源项目覆盖资产规范、批量修复和验证。首版集中解决关卡迭代时的追溯与前后对比。需求来源只是设计依据，还没有证明本工具具备外部采用或效率收益。

插件与脚本共用同一套检查逻辑。浮动窗口在编辑器主线程处理事件，筛选和分页保留原始索引。定位时校验内存中的本次扫描和关卡，不能从旧文件恢复选区。采集层负责读取 UE，快照把引擎与离线规则分开。规则层去重并建立反向引用，报告层提供中英文复查步骤。后续新增版本必须保留旧样本并明确数据迁移规则。
