"""Budgets are starting points for discussion, never hardware specifications."""
DEFAULTS = {
    "texture_side": 2048, "slots": 4, "triangles": 100000, "single_lod": 20000,
    "placed_triangles": 1000000, "shadow_radius_cm": 2000,
    "movable_shadows": 8, "translucent_placements": 25,
}

# Threshold, priority, English title, Chinese title, English action, Chinese action.
RULES = {
    "T01": ("texture_side", "review", "Large texture", "纹理尺寸偏大",
            "Check the closest shot and target mip. Try a per-platform cap on a copy, then inspect streaming.",
            "在最近镜头检查所需的纹理细节。在副本上尝试平台尺寸限制，再检查纹理流送。"),
    "T02": ("texture_side", "review", "Large texture · Never Stream", "大纹理禁用流送",
            "Check the texture group and virtual texturing first. Keep intentional exceptions such as UI.",
            "先核对纹理组与虚拟纹理设置，保留 UI 等有意禁用流送的资源。"),
    "G01": ("triangles", "review", "Dense LOD0", "LOD0 面数偏高",
            "Check silhouette at the closest camera. Compare a reduced copy or evaluate Nanite on target hardware.",
            "在近景比较轮廓。测试减面副本，或在目标硬件验证 Nanite 适用性。"),
    "G02": ("single_lod", "note", "Single LOD · Nanite off", "单级 LOD 且未启用 Nanite",
            "Preview a distant LOD using the intended screen size. Check transitions and material compatibility.",
            "按实际屏幕占比预览远景 LOD，检查切换跳变和材质兼容性。"),
    "G03": ("placed_triangles", "review", "Repeated LOD0 weight", "摆放后 LOD0 总量偏高",
            "Inspect the listed placements from a gameplay camera. Check culling and LODs before changing geometry.",
            "从游玩镜头查看列出的摆放位置，先验证剔除和 LOD，再决定是否简化网格。"),
    "M01": ("slots", "note", "Many material slots", "材质槽较多",
            "Inspect the component override and active sections per LOD. Merge only compatible surfaces.",
            "核对组件覆盖材质和各级 LOD 的有效分段，仅合并兼容表面。"),
    "M02": ("translucent_placements", "review", "Repeated translucent surfaces", "半透明表面重复使用",
            "Inspect overlap in Shader Complexity and Quad Overdraw at the problem view. Test masked alternatives.",
            "在问题机位用着色器复杂度和四边形过度绘制视图检查叠层，测试遮罩方案。"),
    "L01": ("shadow_radius_cm", "review", "Wide movable shadow light", "可移动投影灯半径偏大",
            "Compare a smaller attenuation radius from the same camera. Preserve the key silhouette and measure GPU time.",
            "从相同机位对比缩小衰减半径的效果，保留关键轮廓并测量 GPU 时间。"),
    "L02": ("movable_shadows", "note", "Movable shadow lights", "可移动投影灯数量偏多",
            "Isolate fill lights. Toggle shadows one at a time and compare visual quality and GPU timings.",
            "逐个测试关闭补光的投影，对比画面和 GPU 耗时。"),
}


def budgets(overrides=None):
    if overrides is None:
        return DEFAULTS.copy()
    if not isinstance(overrides, dict):
        raise ValueError("Budget profile must be a JSON object")
    for k, v in overrides.items():
        if k not in DEFAULTS or type(v) is not int or v < 0:
            raise ValueError(f"Unknown budget or invalid non-negative integer: {k}")
    return {**DEFAULTS, **overrides}
