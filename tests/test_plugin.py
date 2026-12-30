"""UI filtering and release tests without Unreal or a windowing system."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from setscope import __version__
from setscope.audit import audit
from setscope.schema import registered_size
from setscope.ui_model import display_name, evidence, has_asset, kind, matching, SHORT_RULES
from setscope.rules import RULES
from tools.package_plugin import build
from test_audit import BEFORE, PROFILE, tiny


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.report = audit(BEFORE, PROFILE)

    def test_original_numbers_survive_search(self):
        rows = self.report["findings"]
        numbers = list(matching(self.report, "findings", "mesh", " g03 "))
        self.assertEqual(len(numbers), 2)
        self.assertGreater(numbers[0], 1)
        self.assertEqual([rows[i - 1]["rule"] for i in numbers], ["G03", "G03"])
        self.assertEqual(list(matching(self.report, "findings", "texture", "G03")), [])

    def test_owner_search_and_unknown_fields(self):
        snap = tiny()
        snap["actors"][0]["folder"] = "Depot/入口"
        snap["meshes"]["column"]["nanite"] = None
        report = audit(snap)
        for query in ("柱", "DEPOT/入口", "column"):
            hits = list(matching(report, "inventory", "mesh", query))
            self.assertEqual(len(hits), 1)
            mesh = report["inventory"][hits[0] - 1]
            self.assertIn("Nanite ?", evidence(mesh, False))
        self.assertEqual(len(list(matching(report, "inventory", "all", ""))), 4)

    def test_rules_and_light_targets(self):
        self.assertEqual(set(SHORT_RULES), set(RULES))
        self.assertEqual(kind({"rule": "M01"}), "mesh")
        self.assertEqual(kind({"rule": "M02"}), "material")
        for row in self.report["inventory"] + self.report["findings"]:
            self.assertTrue(display_name(row, self.report))
            for zh in (False, True):
                self.assertTrue(evidence(row, zh))
            if row.get("rule") == "L01":
                self.assertIn("SS_Key", display_name(row, self.report))
                self.assertIn("cm", evidence(row, True))
            if row.get("rule") == "T01":
                self.assertIn("px", evidence(row, False))

    def test_only_saved_assets_have_browser_actions(self):
        for row in self.report["inventory"]:
            self.assertEqual(has_asset(row), row["kind"] in ("mesh", "texture"))
        self.assertTrue(has_asset({"kind": "material", "target": "/Game/Marble.Marble"}))

    def test_texture_registry_dimensions(self):
        for text in ("4096x512", " 4096 × 512 ", "4096 X 512"):
            self.assertEqual(registered_size(text), (4096, 512))
        for text in ("0x32", "512x0", "-1x32", "64x64x32", "512x128px", "", None, 256):
            self.assertIsNone(registered_size(text))


class ReleaseTests(unittest.TestCase):
    def test_release_is_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin = build(tmp)
            self.assertEqual(plugin.read_bytes(), build(Path(tmp) / "again").read_bytes())
            with zipfile.ZipFile(plugin) as archive:
                self.assertIsNone(archive.testzip())
                names = set(archive.namelist())
                self.assertIn("SetScope/LICENSE", names)
                self.assertIn("SetScope/Content/Python/init_unreal.py", names)
                pkg = "SetScope/Content/Python/setscope/"
                for file in ("plugin.py", "panel.py", "ui_model.py", "capture.py", "report.html"):
                    self.assertIn(pkg + file, names)
                for name in names:
                    self.assertTrue(name.startswith("SetScope/"))
                    self.assertNotIn("..", name.split("/"))
                    self.assertNotIn("__pycache__", name)
                    self.assertTrue(name.endswith((".py", ".uplugin", "LICENSE", "report.html")))
                manifest = json.loads(archive.read("SetScope/SetScope.uplugin"))
                self.assertEqual(manifest["VersionName"], __version__)
                self.assertTrue(manifest["EnabledByDefault"])
                enabled = {p["Name"] for p in manifest["Plugins"]
                           if p["Enabled"] and p["TargetAllowList"] == ["Editor"]}
                self.assertEqual(enabled, {"PythonScriptPlugin", "EditorScriptingUtilities"})
