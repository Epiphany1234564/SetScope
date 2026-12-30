# SetScope for Unreal Engine 5

[简体中文](README.zh-CN.md) · [Installation](docs/install.md) · [Rules and limits](docs/rules.md) · [Contributing](CONTRIBUTING.md)

**Find the actors behind a scene budget warning.** Scan the loaded level or a selection, inspect the material slots behind a shared texture, and compare the next iteration with the same budgets. The bilingual editor panel lets artists select actors and find assets without typing commands.

**[Download the Windows editor plugin ZIP · v0.2.0 preview](https://github.com/Epiphany1234564/SetScope/releases/download/v0.2.0/SetScope-UE5-Win64-0.2.0.zip)** · [Installation](docs/plugin.md) · [Try a five-minute task](docs/try-it.md) · [Report a result](https://github.com/Epiphany1234564/SetScope/issues/new?template=feedback.md)

1. Close UE. Extract the ZIP into the project's `Plugins` folder. Check for `Plugins/SetScope/SetScope.uplugin`.
2. Reopen a level. Click the **SetScope** magnifying glass in the level toolbar or **Tools → SetScope · Scan level**. For a smaller check use **Scan selection**.
3. Choose a finding or open **Inventory**. **Find in Content Browser** highlights the asset. **Select actors** selects its users. Focus the viewport and press **F**. Double-click a single actor in the right column to isolate it.

![SetScope in the editor, showing the actors that reference a shared texture](docs/panel.png)

The Windows build uses the editor's embedded Python and Tk. No separate Python setup, compilation or console needed. The floating panel is attached to the editor. Use **Open HTML** for the full offline report, including comparisons and slot evidence.

![Lantern Arcade before and after comparison](docs/preview.png)

## Optional offline demo from source

Download and extract the [source](https://github.com/Epiphany1234564/SetScope/archive/refs/heads/main.zip), or clone this repository. From the extracted root, use Python 3.10+ with no dependencies.

```sh
python -m setscope examples/after.json --baseline examples/before.json --profile profiles/arcade.json --out reports/arcade
```

Open `reports/arcade/index.html`. Expand **G03**. The example replaces six sphere lanterns with cylinders. Weighted LOD0 geometry falls from 18,832 to 16,144 triangles, yet the cylinders alone rise from 7,168 to 10,240. Select a marker or search for `Lantern` to see where. Open **T01** to follow a texture through a material slot to each actor.

These are reproducible measurements of editor data. They cannot establish a frame-time improvement. The small demo uses deliberately low budgets.

## Optional script workflow from source

1. Enable **Python Editor Script Plugin** and **Editor Scripting Utilities** in your project. Restart the editor.
2. Open a saved map. Load the cells and data layers you want included. Keep this checkout together, outside the project if preferred.
3. Run `editor/scan.py` via **Tools → Execute Python Script**. Use `editor/selected.py` for selected actors. The browser opens a local report under `Saved/SetScope`.
4. Expand a finding. In the full editor, copy its session-specific selection command into the **Python** console and press **F** in the viewport to frame the selection. Run another scan to see changes.

The scanner does not save or edit your assets. Only an explicit pick changes editor selection. No C++ build, server, packages, or account required. See [the walkthrough](docs/install.md) for commandlets, history and installation problems.

## What it checks

- Static meshes, including components inside Blueprints and ISM/HISM placement counts. Per-mesh LOD0, LOD count, Nanite state and maximum material slot count.
- Material interfaces, base blend modes and candidate Texture2D links from parent materials and parameters. Unique resources are separated from placement counts.
- Light component type, enabled proxy, mobility, shadow casting and local attenuation radius.
- Nine configurable rules, bilingual next steps, actor origins, a searchable inventory and same-scene comparisons. Export HTML, JSON and CSV. An optional CLI gate flags regressions.

**Scope matters.** Hidden loaded actors can count. Unloaded cells, landscapes, skeletal meshes, runtime spawns and camera visibility are outside this release. Nanite fallback geometry, base material defaults and uncompiled shaders can skew estimates. Check the same view on target hardware. Keep project reports private.

## Verification and maintenance

- Windows UE **5.4.4** and **5.8.4** passed the packaged plugin test with D3D11, including Content Browser readback. The script sample also ran under NullRHI in commandlet and editor modes. Other engine versions and OS combinations need verification.
- Run `python -m unittest discover -s tests -v` for offline tests. [Rebuild Lantern Arcade](docs/install.md#sample-project) locally using engine primitives. No engine content is bundled.
- [Design and prior work](docs/design.md) · [Maintenance plan](docs/maintenance.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md)

Feedback is welcome in English or Chinese. A small reproduction with one confusing rule is especially useful. [Open an issue](https://github.com/Epiphany1234564/SetScope/issues/new/choose).

[MIT](LICENSE) for SetScope. Unreal Engine and its assets are provided separately by Epic Games. This is an independent project. The initial implementation, documentation and tests were developed with OpenAI Codex assistance.
