"""Presentation logic shared by the editor UI and headless tests."""

KINDS = ("all", "mesh", "material", "texture", "light")
NAMES = {"all": ("All", "全部"), "mesh": ("Meshes", "网格"), "material": ("Materials", "材质"),
         "texture": ("Textures", "纹理"), "light": ("Lights", "灯光")}
STATUS = {"new": ("New", "新增"), "same": ("Unchanged", "未变"), "worse": ("Increased", "升高"),
          "improved": ("Lower", "降低"), "current": ("Current", "本次")}
SHORT_RULES = {
    "T01": ("Texture size", "纹理尺寸偏大"), "T02": ("Never Stream", "大纹理禁用流送"),
    "G01": ("Dense LOD0", "LOD0 面数偏高"), "G02": ("Single LOD", "单级 LOD"),
    "G03": ("Repeated LOD0", "重复摆放面数偏高"), "M01": ("Material slots", "材质槽较多"),
    "M02": ("Translucency", "半透明表面重复使用"), "L01": ("Light radius", "投影灯半径偏大"),
    "L02": ("Shadow lights", "投影灯数量偏多"),
}
PAGE_SIZE = 200


def kind(row):
    if "kind" in row:
        return row["kind"]
    rule = row["rule"]
    return "mesh" if rule == "M01" else {"G": "mesh", "T": "texture", "M": "material", "L": "light"}[rule[0]]


def has_asset(row):
    """Light components and temporary material instances have no browser asset."""
    return kind(row) != "light" and not row["target"].startswith(("/Engine/Transient.", "/Temp/"))


def display_name(row, report):
    if kind(row) == "light":
        if row.get("rule") == "L02":
            return report["scene"].split("/")[-1]
        return report["actors"][next(iter(row["actors"]))]["label"]
    return row["target"].rsplit(".", 1)[-1].split("/")[-1]


def matching(report, group, category, query):
    """Keep the original 1-based index for actions even when filtering or paging."""
    q = query.casefold().strip()
    actors = report["actors"]
    for number, item in enumerate(report[group], 1):
        if category != "all" and category != kind(item):
            continue
        if q:
            fields = [item.get(key, "") for key in ("rule", "title", "title_zh", "target", "kind")]
            if not any(q in field.casefold() for field in fields) and not any(
                q in (key + " " + actors[key]["label"] + " " + actors[key]["folder"]).casefold()
                for key in item["actors"]
            ):
                continue
        yield number


def evidence(row, zh):
    """Show inventory properties without turning guesses into measured costs."""
    if "rule" in row:
        unit = " px" if row["rule"].startswith("T") else " cm" if row["rule"] == "L01" else ""
        return f"{row['value']:,} / {row['limit']:,}{unit}"
    d = row["data"]
    if row["kind"] == "mesh":
        flag = {True: "ON", False: "OFF", None: "?"}[d["nanite"]]
        return f"{d['triangles'] if d['triangles'] is not None else '?'} tris   ·   LOD × {d['lods'] or '?'}   ·   Nanite {flag}"
    if row["kind"] == "texture":
        return f"{d['width'] or '?'} × {d['height'] or '?'} px"
    if row["kind"] == "material":
        return f"{d['blend'] or '?'}   ·   {len(d['textures'])} " + ("张候选纹理" if zh else "texture candidates")
    return d["mobility"] + (f"   ·   {d['radius']} cm" if d["radius"] is not None else "")
