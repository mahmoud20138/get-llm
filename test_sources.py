"""Offline source contract tests using invented records."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from plugins.get_llm.skills.rank.scripts import sources


FEED = "https://example.org/data"
AIDER_SAMPLE = """- dirname: example
  test_cases: 100
  model: Model X (medium)
  reasoning_effort: medium
  date: 2025-01-01
  pass_num_1: 84
  pass_num_2: 95
"""
SWE_SAMPLE = {"leaderboards": [{"name": "Verified", "results": [
    {"tags": ["Model: Y"], "date": "2026-02-02",
     "per_instance_details": {"a": {"resolved": True}, "b": {"resolved": False}}},
    {"tags": ["Model: Y", "Model: X"]}
]}]}
DATA = {sources.AIDER: AIDER_SAMPLE, sources.SWE: json.dumps(SWE_SAMPLE),
        sources.MODELS: '{"provider":{"models":{"x":{"limit":{"context":4096}}}}}',
        FEED: '[{"model":"external"},{"model":"external"}]'}


class SourceTests(unittest.TestCase):
    def test_recent_catalog_is_separate_from_performance(self):
        from datetime import datetime, timezone, timedelta
        today = datetime.now(timezone.utc).date()
        def item(age, **extra):
            return dict(release_date=(today-timedelta(days=age)).isoformat(),
                        modalities={"output":["text"]}, **extra)
        models = {"today":item(0), "recent":item(29), "expired":item(30),
                  "future":item(-1), "retired":item(1,status="deprecated"),
                  "image":dict(item(2), modalities={"output":["image"]})}
        data = json.dumps({"vendor":{"models":models},"other":{"models":{"today":item(0)}}})
        with TemporaryDirectory() as folder, patch.object(sources, "_download", return_value=data) as fetch:
            report = sources.recent_models(folder, ["vendor"])
            self.assertEqual([r["model"] for r in report["releases"]], ["today","recent"])
            self.assertEqual(report["status"]["records"], 0)
            self.assertEqual(len(sources.recent_models(folder, days=1, offline=True)["releases"]), 2)
            fetch.assert_called_once()
            fetch.side_effect = TimeoutError()
            fallback = sources.recent_models(folder, ["vendor"], force=True)
            self.assertEqual(fallback["status"]["state"], "error")
            self.assertEqual(fallback["releases"], report["releases"])

    def test_no_fake_empty_release_list_when_offline(self):
        with TemporaryDirectory() as folder, self.assertRaises(ValueError):
            sources.recent_models(folder, offline=True)

    def test_aider_first_attempt(self):
        names, rows = sources._parse(sources.AIDER, AIDER_SAMPLE)
        self.assertEqual(names, ["Model X"])
        self.assertEqual(rows[0]["effort"], "medium")
        self.assertEqual(rows[0]["passes"], 84)
        self.assertEqual(rows[0]["run_date"], "2025-01-01")
        self.assertNotIn("context", rows[0])

    def test_swe_ensemble_and_submission_date(self):
        names, rows = sources._parse(sources.SWE, DATA[sources.SWE])
        self.assertEqual(names, ["Y"])
        self.assertEqual((rows[0]["passes"], rows[0]["cases"]), (1, 2))
        self.assertNotIn("run_date", rows[0])
        self.assertNotIn("context", rows[0])

    @patch.dict("os.environ", {"GET_LLM_FEEDS": FEED})
    @patch.object(sources, "_download", side_effect=DATA.__getitem__)
    def test_public_feed_daily_refresh_and_failure(self, download):
        with TemporaryDirectory() as folder:
            cache = Path(folder)
            self.assertFalse(sources.refresh(cache, offline=True)["records"])
            download.assert_not_called()
            first = sources.refresh(cache)
            self.assertIn("provider/x", first["models"])
            self.assertEqual(len(first["records"]), 3)
            self.assertEqual(first["records"][-1]["source"], FEED)
            self.assertEqual(sources.refresh(cache)["records"], first["records"])
            self.assertEqual(download.call_count, 4)
            for f in cache.glob("*.json"):
                cached = json.loads(f.read_text())
                cached["at"] = "2000-01-01T00:00:00+00:00"
                f.write_text(json.dumps(cached))
            download.side_effect = TimeoutError()
            outage = sources.refresh(cache)
            self.assertEqual(download.call_count, 8)
            self.assertEqual(first["records"], outage["records"])
            self.assertTrue(all(s["state"] == "error" for s in outage["status"]))
            self.assertEqual(sources.refresh(cache, offline=True)["records"], first["records"])
            self.assertEqual(download.call_count, 8)

    def test_invalid_source(self):
        for url in ("http://example.org/", "https://user:pass@example.org/",
                    "https://127.0.0.1/", "https://example.org/?token=value"):
            with self.assertRaises(ValueError):
                sources._download(url)

    def test_malformed_feed(self):
        for payload in ('{"records": false}', '[{"model": ""}]', '[{"model":"x","source":"file:///x"}]'):
            with self.assertRaises(ValueError):
                sources._parse(FEED, payload)
