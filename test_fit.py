from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from plugins.get_llm.skills.rank.scripts import cli
from plugins.get_llm.skills.rank.scripts.ranking import Policy, recommend
from test_ranking import DAY, TASK, ROW


class FitTests(TestCase):
    def test_nested_project(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/".git").mkdir()
            nested = root/"src"
            nested.mkdir()
            (nested/"main.py").write_text("import orders")
            (nested/"orders.py").write_text("import database")
            (nested/"database.py").write_text("class Database: pass")
            self.assertEqual(cli.active_project(nested),root)
            analysis = cli.analyze(root,["Review main.py"])
            self.assertIn("src/database.py",analysis["tasks"][0]["evidence"])

    def test_three_per_tier(self):
        rows = [dict(ROW,model=f"{tier}-{i}",tier=tier,effort=level)
                for tier in ("Top-tier","Mid-tier","Local") for i in range(3) for level in ("low","high")]
        result = recommend({"tasks":[TASK]}, {"records":rows}, Policy(), DAY)
        task = result["tasks"][0]
        self.assertEqual(len(task["ranking"]),9)
        for group in task["tiers"].values():
            self.assertEqual(len(group["verified"]),3)
            self.assertTrue(all(p["effort"]=="low" for p in group["verified"]))
        self.assertEqual(cli.display(result).count("★ Best fit"),1)

    def test_shortlist_never_enters_verification(self):
        item = dict(provider="openrouter",model="openai/gpt-oss-20b",name="Test",
                    tools=True, reasoning=True, weights=True, release_date="2026-01-01",
                    limits=dict(context=20000,output=4096), controls=[dict(type="effort",values=["low","medium","high"])])
        def check(policy=Policy(),records=(),**updates):
            return recommend({"tasks":[TASK]}, {"records":records,"inventory":[dict(item,**updates)]},policy,DAY)
        example=check()
        self.assertIn("gpt-oss-20b",cli.display(example))
        self.assertNotIn("gpt-oss-20b",cli.display(example,True))
        self.assertEqual(example["covered"],0)
        for r in (check(Policy(budget=.1)),check(weights=False),check(limits={}),
                  check(records=[dict(ROW,model=item["model"],passes=5)])):
            self.assertNotIn("gpt-oss-20b",cli.display(r))

    def test_tokens_affect_cost(self):
        rows = [dict(ROW,model="efficient",expected_output_tokens=500),
                dict(ROW,model="other",expected_output_tokens=2000)]
        for row in rows:
            row.update(cost_usd=None,input_per_million=1,output_per_million=10)
        ranked=recommend({"tasks":[TASK]}, {"records":rows}, Policy(), DAY)["tasks"][0]["ranking"]
        self.assertEqual(ranked[0]["model"],"efficient")
        self.assertAlmostEqual(ranked[0]["cost_usd"],.017)
