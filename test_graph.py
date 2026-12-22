from pathlib import Path
from threading import Thread
from unittest import TestCase
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import json

from plugins.get_llm.skills.rank.scripts import graph


class GraphTests(TestCase):
    def test_minimal_snapshot(self):
        task = dict(id="T1", title="Test", ranking=[
            dict(model="Alpha",effort="medium",evidence="private"),
            dict(model="Beta",effort="high")])
        report = dict(revision="rev",as_of="2026-12-22",tasks=[task],catalog="private")
        result = graph.view(report, Path("examples/shop.md"))
        self.assertEqual(result["name"],"shop")
        self.assertEqual(result["tasks"][0]["models"][0],dict(name="Alpha",effort="medium",tier="Mid-tier"))
        self.assertNotIn("private",json.dumps(result))
        task.update(ranking=[],reason="Insufficient public evidence")
        result = graph.view(report,None)
        self.assertFalse(result["demo"])
        self.assertEqual(result["tasks"][0]["models"],[])
        self.assertEqual(result["tasks"][0]["reason"],task["reason"])

    def test_browser_boundary(self):
        with graph.create_server(0,graph.demo) as server:
            thread=Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            try:
                for path in ("/","/graph.js","/style.css"):
                    with urlopen(base+path,timeout=3) as result:
                        self.assertTrue(result.read())
                        self.assertEqual(result.headers["Cache-Control"],"no-store")
                headers={"X-Get-LLM":"graph"}
                with urlopen(Request(base+"/project",headers=headers),timeout=3) as result:
                    self.assertTrue(json.load(result)["demo"])
                for path,req in [("/project",{}),("/README.md",headers),
                                 ("/project",dict(headers,Origin="https://external.example")),
                                 ("/project",dict(headers,Host="external.example"))]:
                    with self.assertRaises(HTTPError) as ex:
                        urlopen(Request(base+path,headers=req),timeout=3)
                    self.assertIn(ex.exception.code,(403,404))
                    ex.exception.close()
            finally:
                server.shutdown()
                thread.join(3)
