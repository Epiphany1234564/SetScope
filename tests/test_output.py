import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from setscope.__main__ import main
from setscope.audit import audit
from setscope.output import dump, read_json, render, save
from test_audit import AFTER, BEFORE, PROFILE, ROOT, tiny


class Output(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name) / "有 空格"

    def run_cli(self, *extra):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main([str(ROOT / "examples/after.json"), "--out", str(self.dest), *map(str, extra)])

    def test_cli_comparison(self):
        code = self.run_cli("--profile", ROOT / "profiles/arcade.json", "--baseline", ROOT / "examples/before.json",
                            "--fail-on", "regression")
        self.assertEqual(code, 1)
        self.assertEqual(read_json(self.dest / "report.json"), audit(AFTER, PROFILE, BEFORE))
        self.assertTrue((self.dest / "index.html").exists())
        with (self.dest / "findings.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 4)

    def test_no_baseline_policy(self):
        self.assertEqual(self.run_cli("--fail-on", "regression"), 2)
        self.assertFalse(self.dest.exists())

    def test_default_and_invalid_profile(self):
        self.assertEqual(self.run_cli(), 0)
        file = self.dest / "bad.json"
        for value in ["null", "{", "[]", '{"slots":-2}']:
            file.write_text(value)
            self.assertEqual(self.run_cli("--profile", file), 2)
        self.assertEqual(self.run_cli("--baseline", file), 2)

    def test_protect_inputs(self):
        self.dest.mkdir()
        file = self.dest / "report.json"
        file.write_text(dump(BEFORE), encoding="utf-8")
        self.assertEqual(self.run_cli("--baseline", file), 2)
        self.assertEqual(read_json(file), BEFORE)

    def test_script_escaping(self):
        s = tiny()
        payload = '</script><script>alert("unsafe")</script>'
        s["actors"][0]["label"] = payload
        page = render(audit(s))
        self.assertNotIn(payload, page)
        self.assertNotIn("__REPORT_JSON__", page)
        data = page.split('id="data">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(data)["actors"]["a"]["label"], payload)

    def test_formula_escaping(self):
        s = tiny()
        s["actors"][0]["path"] = "\t=hidden"
        s["textures"]["+formula"] = s["textures"].pop("atlas")
        for m in s["materials"].values():
            m["textures"] = ["+formula"]
        save(audit(s), self.dest)
        with (self.dest / "findings.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertIn("'+formula", [row["target"] for row in rows])
        self.assertTrue(all(row["actor_paths"].startswith("'") for row in rows))
