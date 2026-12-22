import tempfile
import unittest
from pathlib import Path

from plugins.get_llm.skills.rank.scripts.analyzer import analyze


class AnalyzerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, content):
        p = self.root / name
        p.write_text(content, encoding="utf8")
        return p

    def test_locality_and_read_only(self):
        self.write("api.py", "from orders import refund")
        self.write("orders.py", "def refund(): pass\nraise Exception()")
        self.write("test_orders.py", "import orders")
        self.write("noise.py", "x=0\n" * 900)
        self.write(".env", "SENSITIVE")
        self.write("settings.py", "password='foo'")
        data = analyze(self.root, ["Fix refund"])
        job = data["tasks"][0]
        self.assertEqual(job["family"], "debugging")
        self.assertEqual(job["risk"], "high")
        self.assertEqual(job["tests_present"], ["test_orders.py"])
        self.assertIn("api.py", job["evidence"])
        self.assertLess(job["input_tokens"], data["total_tokens"])
        self.assertNotIn("settings.py", data["files"])
        self.assertNotIn(".env", data["files"])

    def test_combined(self):
        self.write("app.js", "export function render() {}")
        self.write("spec.md", "# Orders\n- Fix render label\n  Acceptance: empty text\n- Design distributed payment schema")
        data = analyze(self.root, [])
        a, b = data["tasks"]
        self.assertEqual(a["language"], "javascript")
        self.assertEqual(b["family"], "design")
        self.assertLess(a["complexity"], b["complexity"])
        self.assertIn("empty text", a["acceptance"])
        self.assertFalse(data["unmapped"])

    def test_dependency_order_and_block(self):
        spec = self.write("brief.txt", "- Add view (depends on T2)\n- Build database\n- Handle refunds safely")
        a, b, c = analyze(spec, [])["tasks"]
        self.assertEqual([a["id"], b["id"], c["id"]], ["T2", "T3", "T1"])
        self.assertTrue(b["blocked"])
        self.assertFalse(c["blocked"])

    def test_cycles(self):
        data = analyze(self.write("spec.md", "- Add X depends on T2\n- Add Y depends on T1"), [])
        self.assertTrue(all(t["blocked"] for t in data["tasks"]))

    def test_unknown_intent(self):
        self.write("lib.py", "x=2")
        self.assertTrue(analyze(self.root, [])["tasks"][0]["blocked"])

    def test_conflicting_requirements_are_local(self):
        p = self.write("spec.md", "System must store logs.\nSystem must not store logs.\n- Add view")
        first, second, view = analyze(p, [])["tasks"]
        self.assertTrue(first["blocked"] and second["blocked"])
        self.assertFalse(view["blocked"])

    def test_cycle_in_imports(self):
        self.write("app.py", "import utils")
        self.write("utils.py", "import app")
        data = analyze(self.root, ["Fix app"])
        self.assertEqual(data["import_cycle_edges"], [["utils.py", "app.py"]])

    def test_empty_project(self):
        with self.assertRaises(ValueError):
            analyze(self.root, [])
