"""Build a reverse index and re-evaluate both sides with identical thresholds."""
from collections import Counter, defaultdict

from . import __version__
from .rules import RULES, budgets
from .schema import validate


def analyse(s, profile):
    validate(s)
    actors = {a["path"]: a for a in s["actors"]}
    refs = defaultdict(Counter)
    slots = defaultdict(int)
    shadows = []
    items, findings = [], []
    totals = dict(actors=len(actors), meshes=0, placements=0, placed_triangles=0,
                  materials=0, textures=0, lights=0, movable_shadows=0, unknown_placements=0)
    warnings = list(s["warnings"])

    def check(rule, target, value, users):
        budget, priority, title, zh, action, action_zh = RULES[rule]
        limit = profile[budget]
        if value is not None and value > limit:
            findings.append(dict(rule=rule, target=target, value=value, limit=limit, priority=priority,
                                 title=title, title_zh=zh, action=action, action_zh=action_zh,
                                 actors=sorted(set(users))))

    for owner, actor in actors.items():
        for comp in actor["meshes"]:
            key, n = comp["asset"], comp["count"]
            totals["placements"] += n
            refs["mesh", key][owner] += n
            slots[key] = max(slots[key], len(comp["materials"]))
            # One component placement can see a material or texture through several slots.
            materials = set(comp["materials"]) - {None}
            for mat in materials:
                refs["material", mat][owner] += n
            for tex in {t for mat in materials for t in s["materials"][mat]["textures"]}:
                refs["texture", tex][owner] += n
        for light in actor["lights"]:
            key = owner + "." + light["name"]
            totals["lights"] += 1
            items.append(dict(kind="light", target=key, count=1, actors={owner: 1}, data=light))
            if light["active"] and light["shadows"] and light["mobility"] == "movable":
                shadows.append(owner)
                check("L01", key, light["radius"], [owner])
    totals["movable_shadows"] = len(shadows)
    check("L02", s["scene"], len(shadows), shadows)

    for (kind, key), users in sorted(refs.items()):
        group = {"mesh": "meshes", "material": "materials", "texture": "textures"}[kind]
        totals[group] += 1
        obj = s[group][key].copy()
        n = sum(users.values())
        if any(v is None for v in obj.values()):
            warnings.append("Unknown field · " + key)
        if kind == "mesh":
            obj["max_slots"] = slots[key]
            check("M01", key, slots[key], users)
            tri = obj["triangles"]
            if tri is None:
                totals["unknown_placements"] += n
            else:
                obj["placed"] = tri * n
                totals["placed_triangles"] += tri * n
                if obj["nanite"] is False:
                    check("G01", key, tri, users)
                    if obj["lods"] == 1:
                        check("G02", key, tri, users)
                    if n > 1:
                        check("G03", key, tri * n, users)
        elif kind == "material":
            if obj["blend"] in ("translucent", "additive", "alphacomposite", "alpha_composite", "modulate"):
                check("M02", key, n, users)
        else:
            longest = max(obj["width"] or 0, obj["height"] or 0)
            check("T02" if obj["never_stream"] else "T01", key, longest, users)
        items.append(dict(kind=kind, target=key, count=n, actors=dict(sorted(users.items())), data=obj))
    return dict(version=__version__, mode=s.get("mode", "unknown"), scene=s["scene"], scope=s["scope"], engine=s["engine"],
                display=s.get("display", ""), profile=profile, totals=totals, warnings=warnings, findings=findings,
                inventory=sorted(items, key=lambda x: (x["kind"], -x["count"], x["target"])),
                actors=actors)


def audit(snapshot, profile=None, baseline=None):
    limits = budgets(profile)
    report = analyse(snapshot, limits)
    old = analyse(baseline, limits) if baseline is not None else None
    report.update(previous=None, gone=[], comparison_warnings=[])
    previous = {}
    if old:
        for k in ("scene", "scope", "engine", "mode"):
            if old[k] != report[k]:
                raise ValueError("Baseline mismatch: " + k)
        if report["scope"] == "selected" and old["actors"].keys() != report["actors"].keys():
            raise ValueError("Baseline mismatch: selected actor paths")
        report["previous"] = old["totals"]
        report["comparison_warnings"] = old["warnings"]
        previous = {(f["rule"], f["target"]): f for f in old["findings"]}
    for f in report["findings"]:
        earlier = previous.pop((f["rule"], f["target"]), None)
        f["status"] = "current" if not old else "new"
        f["previous"] = None
        if earlier:
            f["previous"] = earlier["value"]
            f["status"] = ("worse" if f["value"] > f["previous"] else
                           "improved" if f["value"] < f["previous"] else "same")
    report["gone"] = list(previous.values())
    report["findings"].sort(key=lambda f: (
        f["status"] not in ("new", "worse"), f["priority"] != "review", -len(f["actors"]),
        -f["value"] / max(f["limit"], 1), f["rule"], f["target"]))
    return report


def exit_code(report, policy):
    if policy != "none" and (report["warnings"] or report["comparison_warnings"]):
        return 3
    if policy == "regression":
        if report["previous"] is None:
            raise ValueError("Regression gate needs a baseline")
        return int(any(f["status"] in ("new", "worse") for f in report["findings"]))
    if policy == "review":
        return int(any(f["priority"] == "review" for f in report["findings"]))
    return 0
