from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "roblox-place-analyst" / "scripts"))
import evidence
import roblox
import share
from benchmark import summarize
try:
    from PIL import Image
    import match
except ImportError:
    Image = None


class Batch(unittest.TestCase):
    def test_isolation_and_order(self):
        def fake(pid):
            if pid == 4:
                return {"errors": {"game": "timeout"}}
            return {"errors": {}, "game": {"rootPlaceId": pid}}
        with patch("roblox.analyze", side_effect=fake) as run:
            data = roblox.batch(["3", "https://example.com/secret", "4", "https://roblox.com/games/3"])
        self.assertEqual(run.call_count, 2)
        self.assertNotIn("secret", json.dumps(data))
        self.assertEqual([r["status"] for r in data["results"]],
                         ["resolved", "invalid", "unavailable", "resolved"])

    def test_identity_conflict(self):
        def resolve(client, link):
            client.data.update(resolution="Unique public title", matches=[
                {"rootPlaceId": 10, "universeId": 11, "creatorId": 12}])
            return 10

        def game(client, pid):
            client.data.update(place="example", universeId=11,
                               game={"rootPlaceId": 10, "creator": {"id": 13}})
        with patch("roblox.resolve", resolve), patch.object(roblox.Research, "game", game):
            data = roblox.analyze("share")
        self.assertIn("identity", data["errors"])
        self.assertNotIn("game", data)

    def test_one_retry(self):
        client = roblox.Research()
        with patch("share.read_page", side_effect=[TimeoutError(), (55, None)]) as read, \
                patch("share.time.sleep"):
            self.assertEqual(share.resolve(client, "test"), 55)
            self.assertEqual(read.call_count, 2)
        with patch("roblox.urlopen", side_effect=TimeoutError()) as get, patch("roblox.time.sleep"):
            client.search("Ice")
            self.assertEqual(get.call_count, 2)
            self.assertIn("search", client.data["errors"])

    def test_rate_limit(self):
        with patch("roblox.urlopen", side_effect=HTTPError("test", 429, "rate", {}, None)) as get:
            roblox.Research().search("test")
            self.assertEqual(get.call_count, 1)

    def test_benchmark_denominator(self):
        result = summarize([dict(status=k) for k in ("first", "later", "missing", "unavailable")])
        self.assertEqual((result["first"], result["top8"], result["total"]), (1, 2, 4))


class Evidence(unittest.TestCase):
    def setUp(self):
        self.example = json.loads((ROOT / "roblox-place-analyst/examples/evidence.json").read_text(encoding="utf-8"))

    def test_mirror(self):
        report = evidence.audit(self.example)
        self.assertEqual([r["originCount"] for r in report["claims"]], [2, 2, 2, 1, 0])
        self.assertIn("standard route", report["routes"][0]["mode"])
        self.assertEqual(report["routes"][0]["mermaid"].count("-.->"), 6)

    def test_conflict(self):
        self.example["claims"][0]["against"] = ["cards"]
        self.assertEqual(evidence.audit(self.example)["claims"][0]["evidenceStatus"], "review conflict")

    def test_route(self):
        point = self.example["routes"][0]["observations"][1]
        point["continuousFromPrevious"] = True
        self.assertEqual(evidence.audit(self.example)["routes"][0]["mermaid"].count(" --> "), 1)
        point["ms"] = 1
        with self.assertRaises(ValueError):
            evidence.audit(self.example)

    def test_private_url(self):
        self.example["sources"]["run"]["url"] = "https://roblox.com/share?code=private"
        with self.assertRaises(ValueError):
            evidence.audit(self.example)


@unittest.skipUnless(Image, "Install optional Pillow")
class Visual(unittest.TestCase):
    @staticmethod
    def icon(color, size=(24, 32)):
        buf = BytesIO()
        Image.new("RGB", size, color).save(buf, "PNG")
        buf.seek(0)
        return buf

    def test_crop_and_order(self):
        red = match.descriptor(self.icon("red"))
        blue = match.descriptor(self.icon("blue"))
        crop = match.descriptor(self.icon("red", (50, 50)), (0, 0, 24, 32))
        self.assertEqual(match.distance(red, crop), 0)
        self.assertGreater(match.distance(red, blue), 0)
        with self.assertRaises(ValueError):
            match.descriptor(self.icon("blue"), (0, 0, 25, 30))
        client = roblox.Research()
        client.data["candidates"] = [{"id": n} for n in range(3)]
        with patch("match.previews", return_value={1: "blue", 2: "red"}), \
                patch("match.fetch", side_effect=lambda url: red if url == "red" else blue):
            match.compare(client, red)
        self.assertEqual([r["id"] for r in client.data["candidates"]], [2, 1, 0])
        self.assertEqual(client.data["unscored"], [0])

    def test_host(self):
        with self.assertRaises(ValueError):
            match.fetch("https://tr.rbxcdn.com.example.com/a")
