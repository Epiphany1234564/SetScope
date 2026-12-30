import copy
import json
import unittest
from pathlib import Path

from setscope.audit import audit, exit_code
from setscope.output import dump, read_json
from setscope.rules import DEFAULTS, RULES, budgets
from setscope.schema import validate

ROOT = Path(__file__).resolve().parents[1]
BEFORE = read_json(ROOT / "examples/before.json")
AFTER = read_json(ROOT / "examples/after.json")
PROFILE = read_json(ROOT / "profiles/arcade.json")


def tiny():
    """A synthetic ISM with repeated slots, two materials and one shared texture."""
    return {
        "schema": 1, "scene": "/Game/Test", "scope": "loaded", "engine": "test", "warnings": [],
        "actors": [{"label": "柱", "path": "a", "folder": "", "xyz": [1.5, 2, 3], "lights": [],
                    "meshes": [{"asset": "column", "name": "ISM", "count": 30,
                                "materials": ["m", "m", "pane", None, "pane"]}]}],
        "meshes": {"column": {"triangles": 110000, "lods": 1, "nanite": False}},
        "materials": {"m": {"blend": "opaque", "textures": ["atlas"]},
                      "pane": {"blend": "translucent", "textures": ["atlas"]}},
        "textures": {"atlas": {"width": 1024, "height": 4096, "never_stream": True}},
    }


def codes(s, profile=None):
    return {f["rule"] for f in audit(s, profile)["findings"]}


class Rules(unittest.TestCase):
    def test_repeat_slot_union_per_component(self):
        report = audit(tiny())
        self.assertEqual(report["totals"]["placed_triangles"], 3300000)
        self.assertEqual(report["totals"]["placements"], 30)
        self.assertEqual(len(report["inventory"]), 4)
        for item in report["inventory"]:
            self.assertEqual(item["actors"], {"a": 30})
        self.assertEqual(codes(tiny()), {"G01", "G02", "G03", "M01", "M02", "T02"})

    def test_two_components_in_one_actor(self):
        s = tiny()
        components = s["actors"][0]["meshes"]
        components.append(dict(components[0], name="Panel", count=2))
        self.assertEqual(audit(s)["inventory"][0]["actors"], {"a": 32})

    def test_texture_width_and_height(self):
        s = tiny()
        t = s["textures"]["atlas"]
        t.update(width=4096, height=512, never_stream=False)
        self.assertIn("T01", codes(s))
        self.assertNotIn("T02", codes(s))
        t["width"] = 2048
        self.assertNotIn("T01", codes(s))

    def test_all_rules_exercised(self):
        self.assertEqual(codes(BEFORE, PROFILE) | codes(tiny()), set(RULES))

    def test_exact_threshold_does_not_fire(self):
        self.assertFalse(codes(tiny(), dict(texture_side=4096, slots=5, single_lod=110000, triangles=110000,
                                            placed_triangles=3300000, translucent_placements=30)))

    def test_nanite_not_treated_as_conventional_lod0(self):
        for flag in [True, None]:
            s = tiny()
            s["meshes"]["column"]["nanite"] = flag
            self.assertFalse(any(c.startswith("G") for c in codes(s)))
            self.assertEqual(audit(s)["totals"]["placed_triangles"], 3300000)

    def test_more_lods(self):
        s = tiny()
        s["meshes"]["column"]["lods"] = 2
        self.assertNotIn("G02", codes(s))

    def test_missing_triangle_is_not_a_pass(self):
        s = tiny()
        s["meshes"]["column"]["triangles"] = None
        report = audit(s)
        self.assertEqual(report["totals"]["unknown_placements"], 30)
        self.assertEqual(exit_code(report, "review"), 3)
        self.assertNotIn("G01", codes(s))

    def test_inactive_and_static_lights(self):
        s = copy.deepcopy(BEFORE)
        lights = [l for a in s["actors"] for l in a["lights"]]
        lights[0]["active"] = False
        lights[1]["mobility"] = "static"
        lights[2]["shadows"] = False
        lights[3]["radius"] = None
        report = audit(s, PROFILE)
        self.assertEqual(report["totals"]["movable_shadows"], 3)
        self.assertEqual(sum(f["rule"] == "L01" for f in report["findings"]), 2)
        self.assertNotIn("L02", codes(s, PROFILE))

    def test_unused_descriptors(self):
        s = tiny()
        s["actors"] = []
        r = audit(s)
        self.assertFalse(r["inventory"])
        self.assertFalse(r["findings"])

    def test_reproducible_and_read_only(self):
        before = dump(BEFORE)
        self.assertEqual(dump(audit(BEFORE)), dump(audit(json.loads(before))))
        self.assertEqual(before, dump(BEFORE))


class Comparison(unittest.TestCase):
    def test_tradeoff(self):
        r = audit(AFTER, PROFILE, BEFORE)
        self.assertEqual(r["previous"]["placed_triangles"], 18832)
        self.assertEqual(r["totals"]["placed_triangles"], 16144)
        self.assertEqual(len(r["gone"]), 8)
        self.assertEqual(len(r["findings"]), 4)
        self.assertEqual(r["findings"][0]["status"], "worse")
        self.assertEqual(r["findings"][0]["previous"], 7168)
        self.assertEqual(r["findings"][0]["value"], 10240)
        self.assertEqual(exit_code(r, "regression"), 1)

    def test_improved_and_new(self):
        r = audit(BEFORE, PROFILE, AFTER)
        self.assertEqual({f["status"] for f in r["findings"]}, {"improved", "new", "same"})

    def test_same_budget_on_both_snapshots(self):
        self.assertFalse(audit(AFTER, baseline=BEFORE)["findings"])
        self.assertEqual(exit_code(audit(AFTER, PROFILE, AFTER), "regression"), 0)
        self.assertEqual(exit_code(audit(AFTER, PROFILE), "review"), 1)
        self.assertEqual(exit_code(audit(AFTER), "review"), 0)

    def test_mismatch(self):
        for k, v in (("scene", "different"), ("scope", "selected"), ("engine", "different"), ("mode", "editor")):
            with self.subTest(k=k), self.assertRaisesRegex(ValueError, k):
                audit(BEFORE, baseline=dict(BEFORE, **{k: v}))

    def test_legacy_capture_mode(self):
        legacy = tiny()
        self.assertEqual(audit(legacy)["mode"], "unknown")
        with self.assertRaisesRegex(ValueError, "mode"):
            audit(legacy, baseline=dict(legacy, mode="commandlet"))

    def test_selection_identity(self):
        s = dict(BEFORE, scope="selected")
        with self.assertRaisesRegex(ValueError, "actor paths"):
            audit(s, baseline=dict(s, actors=s["actors"][1:]))

    def test_gate_requires_reference(self):
        with self.assertRaises(ValueError):
            exit_code(audit(tiny()), "regression")

    def test_baseline_warning_precedes_regression(self):
        report = audit(AFTER, PROFILE, dict(BEFORE, warnings=["read failed"]))
        self.assertEqual(exit_code(report, "regression"), 3)
        self.assertEqual(exit_code(report, "none"), 0)


class Contract(unittest.TestCase):
    def test_budget_types(self):
        for value in ([], {"wrong": 1}, {"slots": True}, {"slots": -1}, {"slots": 2.5}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                budgets(value)
        self.assertEqual(budgets({"slots": 0})["slots"], 0)
        self.assertEqual(DEFAULTS["slots"], 4)

    def test_dangling_reference(self):
        for group in ("materials", "textures", "meshes"):
            with self.subTest(group=group), self.assertRaises(ValueError):
                validate(dict(tiny(), **{group: {}}))

    def test_bad_inputs(self):
        s = tiny()
        for value in (None, {}, [], dict(s, schema=True), dict(s, actors=s["actors"] * 2),
                      dict(s, actors=[dict(s["actors"][0], xyz=[0, 1, float("inf")])]),
                      dict(s, actors=[{}]), dict(s, scope="selected", actors=[])):
            with self.assertRaises(ValueError):
                validate(value)

    def test_counts_must_be_positive_integers(self):
        for n in (-1, 0, False, "40"):
            s = tiny()
            s["actors"][0]["meshes"][0]["count"] = n
            with self.assertRaises(ValueError):
                validate(s)
