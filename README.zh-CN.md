# SetScope · UE5 场景与美术资产检查工具

[English](README.md) · [安装与运行](docs/install.md) · [规则与边界](docs/rules.md) · [贡献指南](CONTRIBUTING.md)

**从预算提示找到关卡里的具体 Actor。** 扫描已加载的场景或选中对象，查看纹理经过哪些材质槽被引用，再用同一套预算比较下一轮关卡修改。编辑器使用 Python 采集，浏览器可离线查看中英文报告。

![廊道示例的前后对比](docs/preview-zh.png)

## 先用示例体验

[下载源码](https://github.com/Epiphany1234564/SetScope/archive/refs/heads/main.zip)并解压。在解压后的项目根目录打开终端，用 Python 3.10 及以上版本运行以下命令。无需安装第三方库。

```sh
python -m setscope examples/after.json --baseline examples/before.json --profile profiles/arcade.json --out reports/arcade
```

打开 `reports/arcade/index.html`，点右上角切换中文，展开 **G03**。示例将六盏球形灯笼改为柱形，按摆放次数累加的 LOD0 三角形从 18,832 降至 16,144，但柱体一项从 7,168 升至 10,240。点击分布图或搜索 `Lantern` 可定位相关物件。展开 **T01**，可沿材质槽追溯纹理对应的 Actor。

这些数字来自编辑器静态数据。示例刻意调低预算以演示规则，不能据此推断帧率变化。

## 检查自己的关卡

1. 在编辑器的插件管理中启用 **Python Editor Script Plugin** 和 **Editor Scripting Utilities**，重启编辑器。
2. 打开已保存的地图，加载需要检查的分区和数据层。保留工具目录结构，可以放在 UE 工程外。
3. 从 **工具 → 执行 Python 脚本** 运行 `editor/scan.py`。只查当前选中的 Actor 时运行 `editor/selected.py`。浏览器会打开保存在工程 `Saved/SetScope` 下的本地报告。
4. 在完整编辑器中展开一条提示，将其中带本次扫描标识的选中命令复制到 **Python** 控制台执行，在视口按 **F** 聚焦。完成调整后再扫描，就能对比上次结果。

扫描不会修改或保存项目资产。主动执行选中命令才会更改编辑器选区。无需 C++ 编译、服务器或账号。详见[安装与运行](docs/install.md)。

## 检查内容

- 静态网格及蓝图内组件、ISM/HISM 实例数、LOD0 三角形、LOD 数、Nanite 开关和最多材质槽数。
- 材质接口、基础材质混合方式、父材质与参数引用的候选 Texture2D，分别统计去重资源和摆放数量。
- 灯光类型、推算的启用状态、移动性、投影和局部灯衰减半径。
- 9 条可配置规则、双语建议、Actor 原点分布、可搜索清单和同场景对比。支持 HTML、JSON、CSV 以及命令行回归检查。

**先确认检查范围。** 已加载的隐藏对象可能计入。未加载分区、地形、骨骼网格、运行时生成物和实际镜头可见性不在首版范围。Nanite 回退几何、父材质默认纹理及未编译着色器都可能影响估算。请在目标设备固定机位复测。真实项目报告可能含私密信息。

## 验证与维护

- 已用 Windows 下 UE **5.4.4** 和 **5.8.4** 运行 NullRHI 无界面命令及完整编辑器脚本。其他 UE 版本、系统组合尚待验证。
- 使用 `python -m unittest discover -s tests -v` 运行离线测试。可在本机[重建示例工程](docs/install.md#sample-project)。仓库不包含引擎资产。
- [调研及架构](docs/design.md) · [维护计划](docs/maintenance.md) · [隐私与安全](SECURITY.md) · [变更记录](CHANGELOG.md)

欢迎[提交中文或英文反馈](https://github.com/Epiphany1234564/SetScope/issues/new/choose)。说明一条误报及其最小复现环境，就能帮助改进规则。

SetScope 代码采用 [MIT](LICENSE) 许可证。Unreal Engine 和引擎资源由 Epic Games 单独提供。本项目独立开发，首版实现、文档和测试使用了 OpenAI Codex 辅助。
