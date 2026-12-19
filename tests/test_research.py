import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "roblox-place-analyst" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import roblox
import inventory


def response(payload):
    return io.BytesIO(json.dumps(payload).encode())


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / "roblox.py"), *args],
                          capture_output=True, timeout=10)


class PublicData(unittest.TestCase):
    def setUp(self):
        mocked = patch("roblox.urlopen", side_effect=AssertionError("Unexpected network call"))
        self.http = mocked.start()
        self.addCleanup(mocked.stop)
        self.client = roblox.Research()
        self.result = self.client.data

    def test_strip_query(self):
        url = "https://www.roblox.com/ru/games/123/map?privateServerLinkCode=secret"
        self.http.side_effect = [response({"universeId": None})]
        self.client.game(roblox.place_id(url))
        self.assertNotIn("secret", json.dumps(self.result))
        self.assertEqual(self.result["place"], "https://www.roblox.com/games/123")
        self.assertIn("universe", self.result["errors"])

    def test_invalid_inputs(self):
        for args in [("--place", "https://roblox.com.invalid/games/123"),
                     ("--search", "https://www.roblox.com/share?code=private"),
                     ("--place", "0"), ("--place", "1", "--free")]:
            with self.subTest(args=args):
                self.assertEqual(cli(*args).returncode, 2)

    def test_title_collision(self):
        one = {"name": "Игра", "rootPlaceId": 1, "creatorName": "A"}
        two = dict(one, rootPlaceId=2, creatorName="B")
        self.http.side_effect = [response({"searchResults": [
            {"contentGroupType": "Game", "contents": [
                dict(one, rootPlaceId=3, isSponsored=True), one, one, two]},
            {"contentGroupType": "User", "contents": [dict(one, rootPlaceId=4)]}]})]
        self.client.search("Игра")
        url = self.result["sources"]["search"]
        self.assertEqual(parse_qs(urlsplit(url).query)["searchQuery"], ["Игра"])
        self.assertEqual([x["creatorName"] for x in self.result["matches"]], ["A", "B"])

    def test_partial_data(self):
        self.http.side_effect = [response({"universeId": 20}),
                                 response({"data": [{"id": 20, "rootPlaceId": 10}]}),
                                 response({"data": [{"approved": True, "imageId": 5},
                                                    {"approved": False, "imageId": 6}]}),
                                 TimeoutError("timeout"), response({"data": [{"id": 8}]})]
        self.client.game(11)
        self.assertEqual(self.result["game"]["rootPlaceId"], 10)
        self.assertEqual(self.result["place"].split("/")[-1], "11")
        self.assertEqual(len(self.result["media"]), 1)
        self.assertEqual(self.result["errors"], {"previews": "timeout"})
        self.assertEqual(self.result["recentBadges"][0]["id"], 8)

    def test_changed_schema(self):
        self.http.side_effect = [response({"data": {"unexpected": True}})]
        self.client.models("tree")
        self.assertIn("search", self.result["errors"])

    def test_filters_require_explicit_metadata(self):
        def item(i, scripts=False, free=True, published=True):
            return {"asset": {"id": i, "typeId": 10, "hasScripts": scripts},
                    "fiatProduct": {"isFree": free, "published": published, "purchasable": True}}
        rows = [item(1), item(1), item(2, True), item(3, None), item(4, free=None),
                item(5, free=False), item(6, published=False), item(100)]
        self.http.side_effect = [response({"data": [{"id": i} for i in range(1, 8)]}),
                                 response({"data": rows})]
        self.client.models("trees", free=True, no_scripts=True)
        self.assertEqual([i["id"] for i in self.result["candidates"]], [1])
        self.assertEqual(self.result["unresolvedIds"], [7])

    def test_conflicting_script_count(self):
        def model(aid, n):
            return {"asset": {"id": aid, "typeId": 10, "hasScripts": False,
                              "description": "Two trees",
                              "modelTechnicalDetails": {"instanceCounts": {"script": n}}}}
        self.http.side_effect = [response({"data": [{"id": 1}, {"id": 2}]}),
                                 response({"data": [model(1, 1), model(2, 0)]})]
        self.client.models("trees", no_scripts=True)
        self.assertEqual(len(self.result["candidates"]), 1)
        self.assertEqual(self.result["candidates"][0]["id"], 2)
        self.assertEqual(self.result["candidates"][0]["description"], "Two trees")

    def test_price(self):
        product = {"purchasePrice": {"currencyCode": "USD",
                                     "quantity": {"significand": 2990000000, "exponent": -9}}}
        self.assertEqual(roblox.price(product), "2.99 USD")
        self.assertIsNone(roblox.price({}))


class LocalXML(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.rbxlx"

    def test_offline_example(self):
        result = cli("--inspect", str(ROOT / "examples" / "island.rbxmx"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["sources"], {})
        data = json.loads(result.stdout)["inventory"]
        self.assertEqual(data["scripts"], 1)
        self.assertEqual(data["instances"], 5)
        self.assertEqual(data["uniqueAssetIds"], 2)
        self.assertEqual(sorted(r["id"] for r in data["topReferences"]), ["101", "101", "202"])
        self.assertNotIn(b"ignored", result.stdout)

    def test_repeated_references(self):
        prop = '<Content name="MeshId"><url>rbxassetid://42</url></Content>'
        part = f'<Item class="MeshPart"><Properties>{prop}</Properties></Item>'
        self.path.write_text("<roblox>" + part * 3 + "</roblox>", encoding="utf-8")
        data = inventory.inspect_file(self.path)
        self.assertEqual(data["topReferences"][0]["count"], 3)
        self.assertEqual(data["uniqueAssetIds"], 1)

    def test_reject_unsupported_data(self):
        for content in ["<roblox>", "<other/>", "<!DOCTYPE roblox><roblox/>"]:
            self.path.write_text(content, encoding="utf-8")
            with self.assertRaises(ValueError):
                inventory.inspect_file(self.path)
        with patch.object(inventory, "LIMIT", 4), self.assertRaisesRegex(ValueError, "exceeds"):
            inventory.inspect_file(self.path)

    def test_binary_hint(self):
        result = cli("--inspect", "export.rbxl")
        self.assertEqual(result.returncode, 1)
        self.assertIn("XML", json.loads(result.stdout)["errors"]["inspect"])


if __name__ == "__main__":
    unittest.main()
