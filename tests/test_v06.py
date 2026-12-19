import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "roblox-place-analyst" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import report


class ReportTests(unittest.TestCase):
    def test_batch_keeps_failed_rows(self):
        rows = [{"game": {"name": "A", "maxPlayers": 5}}, {"errors": {"input": "private"}}]
        data = report.prepare({"results": rows})
        self.assertEqual(data["games"][0]["players"], 5)
        self.assertEqual(data["games"][1]["issues"], "input")
        self.assertNotIn("private", report.render(data))

    def test_no_html_injection(self):
        title = "</script><script>alert('x')</script>"
        page = report.render(report.prepare({"games": [{"name": title}]}))
        self.assertNotIn(title, page)
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("innerHTML", page)

    def test_bad_rows(self):
        for bad in [{"games": []}, {"steps": [{}]}, {"assets": [{"id": "../"}]}]:
            with self.assertRaises(ValueError):
                report.prepare(bad)

    def test_model_merge(self):
        models = {"candidates": [{"id": 2}, {"id": "2"}]}
        self.assertEqual(report.prepare({}, [models])["assets"], [{"id": "2"}])

    def test_refresh(self):
        data = report.prepare({"assets": [{"id": 45}]})
        with patch("roblox.Research.get", return_value=[
            {"targetId": 45, "state": "Completed", "imageUrl": "https://tr.rbxcdn.com/a"}
        ]):
            report.previews(data)
        self.assertEqual(data["assets"][0]["preview"], "https://tr.rbxcdn.com/a")

    def test_demo(self):
        page = report.render(report.prepare(report.read(ROOT / "examples/hideout.json")),
                             ROOT / "media/pine-creek.png")
        self.assertEqual(page, (ROOT / "examples/hideout.html").read_text(encoding="utf8"))
        self.assertIn("00:46.308", page)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "test.html"
            out.write_text("original")
            run = subprocess.run([sys.executable, "-B", str(SCRIPTS/"report.py"),
                                  str(ROOT/"examples/hideout.json"), "--out", str(out)],
                                 capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(out.read_text(), "original")
