import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from plugins.get_llm.skills.rank.scripts.cli import agent_analysis

ROOT = Path(__file__).parent


class PluginTests(unittest.TestCase):
    def test_agent_guardrails(self):
        for bad in [{"model": "Fake"}, {"passes": 100}, {"source": "https://example.org"},
                    {"files": ["../private"]}, {"depends_on":["T1"]}, {"complexity":9}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                agent_analysis(ROOT / "examples/shop.md", json.dumps([dict(title="Add orders", **bad)]))

    def test_high_risk_and_blocked_dependencies(self):
        tasks = agent_analysis(ROOT / "examples/shop.md", json.dumps([
            dict(title="Design refund handling", risk="low", blocked="Missing retry policy"),
            dict(title="Write tests", depends_on=["T1"], complexity=8)
        ]))["tasks"]
        self.assertEqual(tasks[0]["risk"], "high")
        self.assertTrue(tasks[1]["blocked"])
        self.assertEqual(tasks[1]["reserve"], 4096)

    def test_plugin_in_another_project(self):
        marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        entry = marketplace["plugins"][0]
        plugin = ROOT / entry["source"]["path"]
        manifest = json.loads((plugin / ".codex-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], entry["name"])
        skill = plugin / manifest["skills"] / "rank"
        self.assertTrue((skill / "SKILL.md").is_file())
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "ranking.py").write_text('raise RuntimeError("wrong ranking module")')
            (path / "orders.py").write_text("def charge(): pass")
            audit = path / "result.json"
            args = [sys.executable, "-I", str(skill / "scripts/cli.py"), ".", "--agent-tasks",
                    "--offline", "--cache", str(path / "empty"), "--audit", str(audit)]
            data = json.dumps([dict(title="Review charge", files=["orders.py"], risk="high")])
            result = subprocess.run(args, cwd=path, input=data, capture_output=True,
                                    encoding="utf8", check=True)
            self.assertIn("Insufficient public evidence", result.stdout)
            report = json.loads(audit.read_text())
            self.assertTrue(report["tasks"][0]["review_required"])
            self.assertEqual(report["tasks"][0]["evidence"], ["orders.py"])
