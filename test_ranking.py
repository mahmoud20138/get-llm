"""Invented policy fixtures. Never imported as public evidence."""
import unittest
from datetime import date, timedelta

from plugins.get_llm.skills.rank.scripts.ranking import rank, Policy, recommend

DAY = date(2026, 12, 22)
TASK = dict(id="T1", title="Filter orders", family="implementation", complexity=3,
            risk="medium", input_tokens=12000, reserve=4000, language="python",
            depends_on=[], blocked="")
ROW = dict(model="B-v1", effort="medium", run_date=DAY.isoformat(),
           source="https://example.org/results", benchmark="fixture", family="implementation",
           language="python", context=32000, passes=97, cases=100, cost_usd=.04,
           bounded_usd=.06, p95_seconds=6)
C = dict(ROW, model="C-v1", passes=99, effort="high", cost_usd=.07, bounded_usd=.08, p95_seconds=9)


class RankingTests(unittest.TestCase):
    def run_rows(self, *rows, task=TASK, policy=Policy()):
        return rank(task, rows, policy, DAY)

    def test_example(self):
        result = self.run_rows(C, ROW, dict(ROW, effort="low", passes=91),
                               policy=Policy(budget=.08, latency=10))
        self.assertEqual([x["model"] for x in result["ranking"]], ["B-v1", "C-v1"])
        self.assertEqual([round(x["score"], 3) for x in result["ranking"]], [.734, .614])

    def test_freshness(self):
        for age in (-1, 0, 29, 30, 31):
            r = self.run_rows(dict(ROW, run_date=(DAY-timedelta(days=age)).isoformat()))
            self.assertEqual(bool(r["ranking"]), 0 <= age <= 30)

    def test_rejections(self):
        for change in [dict(passes=5,cases=5), dict(passes=102), dict(context=15999),
                       dict(effort=None), dict(available=False), dict(critical_failure=True),
                       dict(source="file:///private"), dict(family="design"), dict(context=None),
                       dict(language="rust"), dict(complexity="simple"), dict(run_date=None),
                       dict(passes=90), dict(unstable=True), dict(cost_usd=-1)]:
            with self.subTest(change=change):
                self.assertFalse(self.run_rows(dict(ROW, **change))["ranking"])
        self.assertFalse(self.run_rows(ROW, task=dict(TASK, blocked="Missing spec"))["ranking"])

    def test_all_models_and_ties(self):
        rows = [dict(ROW, model=f"M{i:02}", effort=e) for i in range(12) for e in ("low","high")]
        rows += [rows[0], dict(ROW, model="bad", passes=9)]
        r = self.run_rows(*rows)["ranking"]
        self.assertEqual(len(r), 12)
        self.assertEqual(r, self.run_rows(*reversed(rows))["ranking"])
        self.assertTrue(all(x["effort"]=="low" for x in r))

    def test_conflict(self):
        self.assertFalse(self.run_rows(ROW, dict(ROW, passes=60))["ranking"])

    def test_constraints(self):
        for p in [Policy(budget=.05), Policy(latency=3), Policy(accuracy=.95),
                  Policy(tools=("vision",)), Policy(allowed=("other",))]:
            self.assertFalse(self.run_rows(ROW, policy=p)["ranking"])

    def test_cost_is_not_the_only_factor(self):
        result=self.run_rows(ROW, dict(C, cost_usd=.041, p95_seconds=1))
        self.assertEqual(result["ranking"][0]["model"], "C-v1")

    def test_combined(self):
        tasks=[TASK, dict(TASK, id="T2", depends_on=["T1"])]
        data={"tasks":tasks}
        catalog={"records":[dict(ROW, bounded_usd=.04),dict(C, p95_seconds=1, cost_usd=.041)], "models":[], "status":[]}
        out=recommend(data,catalog,Policy(total=.09),DAY)
        self.assertEqual([t["ranking"][0]["model"] for t in out["tasks"]],["B-v1","B-v1"])
        out=recommend(data,catalog,Policy(total=.07),DAY)
        self.assertFalse(out["tasks"][0]["ranking"])
