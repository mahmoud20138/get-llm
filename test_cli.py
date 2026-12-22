import io
import json
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import get_llm
from test_sources import DATA, FEED, sources
from test_ranking import ROW, C


class CommandTests(unittest.TestCase):
    @patch.dict("os.environ", {"GET_LLM_FEEDS": FEED})
    def test_plain_language_without_repository(self):
        today = datetime.now(timezone.utc).date().isoformat()
        data = dict(DATA)
        data[FEED] = json.dumps([dict(x, run_date=today) for x in (C, ROW)])
        with TemporaryDirectory() as folder, patch.object(sources, "_download", side_effect=data.__getitem__), redirect_stdout(io.StringIO()) as output:
            get_llm.main(["ask", "Implement a Python order filter", "--cache", folder])
        self.assertEqual(output.getvalue().splitlines(), [
                "## Implement a Python order filter", "Top-tier", "  No verified fit", "Mid-tier",
                "  #1 B-v1 — medium ★ Best fit", "  #2 C-v1 — high", "Local", "  No verified fit"])

    @patch.dict("os.environ", {"GET_LLM_FEEDS": FEED})
    def test_public_feed_to_report(self):
        today = datetime.now(timezone.utc).date().isoformat()
        data = dict(DATA)
        data[FEED] = json.dumps([dict(x, run_date=today) for x in (C, ROW)])
        with TemporaryDirectory() as folder, patch.object(sources, "_download", side_effect=data.__getitem__) as fetch:
            spec = Path(folder) / "spec.md"
            spec.write_text("- Implement a Python filter\n", encoding="utf8")
            args = [str(spec), "--cache", folder, "--budget", ".08", "--latency", "10"]
            audit = Path(folder) / "report.json"
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(get_llm.main(args + ["--audit", str(audit)]), 0)
            self.assertEqual(output.getvalue().splitlines(), [
                "## Implement a Python filter", "Top-tier", "  No verified fit", "Mid-tier",
                "  #1 B-v1 — medium ★ Best fit", "  #2 C-v1 — high", "Local", "  No verified fit"])
            report = json.loads(audit.read_text(encoding="utf8"))
            self.assertEqual(report["covered"], 1)
            self.assertEqual(report["tasks"][0]["ranking"][0]["evidence"]["feed"], FEED)
            with redirect_stdout(io.StringIO()) as offline:
                get_llm.main(args + ["--offline"])
            self.assertEqual(fetch.call_count, 4)
            self.assertEqual(offline.getvalue(), output.getvalue())

    def test_empty_cache(self):
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as output:
            get_llm.main([str(Path(__file__).parent / "examples/shop.md"), "--cache", folder, "--offline"])
            self.assertEqual(output.getvalue().count("Insufficient public evidence"), 3)
