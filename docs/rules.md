# Reading a report · 如何解读报告

All checks use **greater than**. A value equal to the threshold passes. Budgets here are starting points for discussion. Review against your target hardware, rendering path and art direction. `review` and `note` only set review order.

所有规则仅在严格大于阈值时触发。默认值用于启动讨论，请按目标硬件、渲染路径和视觉目标调整。优先级不表示一定存在性能问题。

| ID | Profile key | Default | Evidence / 触发依据 |
|---|---|---:|---|
| T01 | texture_side | 2048 | Longest reported Texture2D side in pixels / 候选纹理长边像素 |
| T02 | texture_side | 2048 | Same check with Never Stream true, replaces T01 / 禁止流送的大纹理，替代 T01 |
| G01 | triangles | 100000 | Non-Nanite LOD0 triangles per asset / 非 Nanite 网格 LOD0 三角形数 |
| G02 | single_lod | 20000 | Same geometry metric, one LOD, Nanite off / 非 Nanite 且仅一级 LOD |
| G03 | placed_triangles | 1000000 | Non-Nanite LOD0 × placements for a repeated asset / 重复摆放同一非 Nanite 网格的加权总量 |
| M01 | slots | 4 | Largest component slot array for this mesh, including empty slots / 同一网格的组件材质槽数量最大值，含空槽 |
| M02 | translucent_placements | 25 | Placements using a translucent-like base blend / 多次引用半透明等基础混合模式 |
| L01 | shadow_radius_cm | 2000 | Active movable shadow light with local attenuation radius in cm / 可移动投影局部灯的衰减半径，厘米 |
| L02 | movable_shadows | 8 | Active movable lights casting shadows, including directional / 可移动投影灯组件数，含方向光 |

## How counts work

- **Actor** counts retained owners. For a loaded scan, owners must have a supported component. Components marked editor-only, such as camera proxies, are skipped. Full-editor and commandlet snapshots use separate histories. For a selection, every selected actor remains for scope checks. A Blueprint can own several components. One instance component with 30 instances contributes 30 placements. Zero-instance components are ignored.
- **Inventory** groups by object path. One placement referencing a texture through several materials counts once for that texture. Counts on material or texture rows represent linked placements. Each actor row shows its own count and the slot indices start at zero.
- **Geometry** sums available `get_num_triangles(0)` values times placements, including fallback data when returned for Nanite. The summary omits unknown contributions and flags partial data. Geometry rules only apply when Nanite is known to be disabled. The setting alone does not prove the active platform uses Nanite.
- **Materials** use component overrides, and the base material blend mode. Overrides to blend mode or static switches can change actual behavior. Texture candidates combine base material used textures, global parameter values and explicit instance Texture2D overrides. Parent defaults may overcount. NullRHI can miss uncompiled material samples. Texture size prefers a saved 2D Dimensions tag in the Asset Registry, then uses the UE size getters. Unsaved edits and async compilation can lead to stale metadata or temporary sizes. The JSON inventory records `size_source` as `registry` or `editor`. Dimensions do not measure mip residency or VRAM.
- **Lights** count `LightComponent` descendants. The active proxy checks component visibility, affects-world and positive intensity. It does not model occlusion, overlapping bounds, channels, runtime switches, baked contributions or all actor visibility flags.
- **Deltas** match rule ID and object path, or scene path for L02. “No longer flagged” includes removed and renamed objects. Compare a consistent loaded region. Changes below thresholds appear only in inventory or summary counters. Print uses the current tab and filters. CSV lists current findings. JSON includes previous totals and departed findings.

## 复查方法

1. 用报告列出的 Actor、组件、从 0 开始的槽号定位问题。实例数量与资源去重数量分别统计。一个摆放通过多个槽引用同一纹理，只对这张纹理累计一次。分布图只标 Actor 原点，重叠点可用名称搜索。
2. 锁定目标硬件、分辨率、画质、机位、曝光、加载分区。用编辑器统计、纹理流送指标、Shader Complexity 和 GPU 分析工具核对。材质槽数量不能直接换算为 Draw Call。纹理尺寸优先读取已保存的资产注册表元数据，缺失时回退到 UE 的尺寸接口。未保存的修改和异步编译可能影响结果，尺寸不能直接换算为显存。
3. 在副本上只改一项，检查最近镜头、远景轮廓、运动中的 LOD 跳变和关键光影。保留改前改后截图、硬件环境、预热条件和多次计时。视觉损失超过收益时，保留原方案并说明原因。
4. 回归比较按规则与路径匹配。删除、卸载或重命名都可能让旧提示消失。缺失字段单列警告。即使没有警告，也需留意无法观测的运行时信息。
