"""Input contract. Reject dangling references and misleading zero substitutes."""
import math
import re


def registered_size(value):
    """Read UE Texture2D Dimensions tags. Reject malformed, 3D and placeholder entries."""
    if isinstance(value, str):
        match = re.fullmatch(r"\s*([1-9][0-9]{0,6})\s*[xX×]\s*([1-9][0-9]{0,6})\s*", value)
        if match:
            return tuple(map(int, match.groups()))
    return None


def require(ok, field):
    if not ok:
        raise ValueError(f"Invalid snapshot: {field}")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def validate(s):
    require(type(s) is dict and type(s.get("schema")) is int and s["schema"] == 1, "schema must be 1")
    require(text(s.get("scene")) and text(s.get("engine")), "scene / engine")
    require(s.get("mode", "unknown") in ("unknown", "editor", "commandlet"), "mode")
    require(isinstance(s.get("display", ""), str), "display")
    require(s.get("scope") in ("selected", "loaded"), "scope")
    require(isinstance(s.get("warnings"), list) and all(map(text, s["warnings"])), "warnings")
    for group in ("meshes", "materials", "textures"):
        require(isinstance(s.get(group), dict), group)
        for key, obj in s[group].items():
            require(text(key) and isinstance(obj, dict), group)
    for key, m in s["meshes"].items():
        for field, minimum in (("triangles", 0), ("lods", 1)):
            require(field in m and (m[field] is None or integer(m[field], minimum)), key + " " + field)
        require("nanite" in m and (m["nanite"] is None or type(m["nanite"]) is bool), key + " nanite")
    for key, t in s["textures"].items():
        for field in ("width", "height"):
            require(field in t and (t[field] is None or integer(t[field], 1)), key + " " + field)
        require("never_stream" in t and (t["never_stream"] is None or type(t["never_stream"]) is bool), key)
    for key, mat in s["materials"].items():
        require("blend" in mat and (mat["blend"] is None or text(mat["blend"])), key + " blend")
        require(isinstance(mat.get("textures"), list) and all(
            text(t) and t in s["textures"] for t in mat["textures"]), key + " textures")
    seen = set()
    require(isinstance(s.get("actors"), list) and (s["scope"] == "loaded" or s["actors"]), "actors")
    for a in s["actors"]:
        require(isinstance(a, dict) and text(a.get("path")) and text(a.get("label")), "actor")
        key = a["path"]
        require(key not in seen and isinstance(a.get("folder"), str), key + " duplicate path or bad folder")
        seen.add(key)
        require(isinstance(a.get("xyz"), list) and len(a["xyz"]) == 3 and all(
            type(n) in (int, float) and math.isfinite(n) for n in a["xyz"]), key + " xyz")
        names = set()
        for group in ("lights", "meshes"):
            require(isinstance(a.get(group), list), key + " " + group)
            for c in a[group]:
                require(isinstance(c, dict) and text(c.get("name")) and c["name"] not in names, key + " component")
                names.add(c["name"])
        for c in a["meshes"]:
            require(text(c.get("asset")) and c["asset"] in s["meshes"] and integer(c.get("count"), 1), key + " mesh")
            require(isinstance(c.get("materials"), list) and all(
                m is None or (text(m) and m in s["materials"]) for m in c["materials"]), key + " slots")
        for light in a["lights"]:
            require(text(light.get("kind")) and text(light.get("mobility")) and
                    all(type(light.get(k)) is bool for k in ("active", "shadows")) and
                    "radius" in light and (light["radius"] is None or integer(light["radius"])), key + " light")
    return s
