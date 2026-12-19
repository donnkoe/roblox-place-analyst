from fractions import Fraction
from pathlib import Path
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "roblox-place-analyst" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import roblox
import share

try:
    import av
    from PIL import Image
except ImportError:
    av = None


CODE = "ab" * 16
LINK = f"https://www.roblox.com/share?code={CODE}&type=ExperienceDetails"
DESCRIPTION = "Find your friends on a quiet railway platform before the last rescue departs."


class Share(unittest.TestCase):
    def test_normalize(self):
        for raw in [LINK, LINK + "&stamp=100", LINK.replace("&", r"\&"),
                    LINK.replace("&", "&amp;"), LINK.replace("/share?", "/ru/share-links?")]:
            self.assertEqual(share.target(raw), LINK.replace("share?", "share-links?"))

    def test_no_private_links(self):
        for link in [LINK.replace("ExperienceDetails", "Server"), LINK + "&code=" + CODE,
                     LINK.replace("www.roblox.com", "www.roblox.com.fake"),
                     LINK.replace("www.", "user@"), LINK.replace(CODE, "x")]:
            with self.assertRaises(share.argparse.ArgumentTypeError):
                share.target(link)
        with self.assertRaises(ValueError):
            share.RobloxRedirect().redirect_request(None, None, 302, "", {}, "https://example.com/")

    def run_match(self, descriptions):
        markup = ('<meta property="og:title" content="[&#127876;] Island">'
                  '<meta property="og:description" content="Check out Island. ' + DESCRIPTION + '">')
        page = io.BytesIO(markup.encode())
        page.geturl = lambda: LINK
        client = roblox.Research()
        candidates = [{"name": "Island", "rootPlaceId": i + 10, "universeId": i + 20,
                       "description": desc, "id": i + 20} for i, desc in enumerate(descriptions)]
        with patch("share.build_opener") as opener, patch.object(client, "get") as get:
            opener.return_value.open.return_value = page
            get.side_effect = [[{"contentGroupType": "Game", "contents": candidates}], candidates]
            found = share.resolve(client, share.target(LINK))
            self.assertNotIn(CODE, str(get.call_args_list))
            self.assertNotIn(CODE, json.dumps(client.data))
            return found

    def test_select_by_metadata(self):
        self.assertEqual(self.run_match(["different", DESCRIPTION]), 11)

    def test_ambiguity(self):
        self.assertIsNone(self.run_match([DESCRIPTION, DESCRIPTION]))
        self.assertIsNone(self.run_match(["unknown"]))

    def test_network_redaction(self):
        client = roblox.Research()
        with patch("share.build_opener") as opener:
            opener.return_value.open.side_effect = OSError(LINK)
            self.assertIsNone(share.resolve(client, LINK))
        self.assertNotIn(CODE, json.dumps(client.data))
        self.assertIn("share", client.data["errors"])


def fixture(path):
    # Synthetic test signal. Irregular frame spacing and a one-frame bright pulse.
    with av.open(str(path), mode="w") as out:
        track = out.add_stream("ffv1", rate=25)
        ctx = track.codec_context
        ctx.width, ctx.height, ctx.pix_fmt = 160, 96, "yuv444p"
        for index in range(25):
            pic = Image.new("RGB", (160, 96), "black")
            if index == 6:
                pic.paste("white", (0, 0, 80, 48))
            frame = av.VideoFrame.from_image(pic)
            frame.pts = index + int(index >= 6)
            frame.time_base = Fraction(1, 25)
            out.mux(track.encode(frame))
        out.mux(track.encode())


@unittest.skipUnless(av, "Install optional video dependencies")
class Video(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.movie = self.root / "sample.mkv"
        self.dst = self.root / "evidence"
        fixture(self.movie)

    def scan(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "video.py"),
                                 str(self.movie), "--out", str(self.dst), *args],
                                capture_output=True, timeout=60)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)

    def test_all_frames_and_flash(self):
        report = self.scan("--every-frame")
        self.assertEqual(report["decodedInWindow"], 25)
        self.assertEqual(report["allFrameSheets"], 3)
        self.assertEqual({v["index"] for v in report["changes"][:2]}, {6, 7})
        with (self.dst / "frames.csv").open(newline="") as log:
            rows = list(csv.DictReader(log))
        self.assertEqual([int(row["index"]) for row in rows], list(range(25)))
        self.assertEqual(float(rows[6]["seconds"]), 0.28)
        self.assertTrue(all((self.dst / row["sheet"]).exists() for row in rows))
        self.assertEqual(rows[-1]["tile"], "1")

    def test_crop_and_interval(self):
        report = self.scan("--start", "00:00.2", "--end", "0.32",
                           "--roi", "0,0,80,48", "--png")
        self.assertEqual((report["firstIndex"], report["lastIndex"]), (5, 6))
        self.assertEqual(len(list(self.dst.glob("*.png"))), 2)
        with Image.open(self.dst / "frame-000000006.png") as img:
            self.assertEqual(img.size, (80, 48))
            self.assertGreater(img.getpixel((20, 20))[0], 240)

    def test_static_crop(self):
        self.assertFalse(self.scan("--roi", "96,60,30,30")["changes"])

    def test_non_destructive(self):
        self.dst.mkdir()
        (self.dst / "frames.csv").write_bytes(b"keep")
        self.scan(ok=False)
        self.assertEqual((self.dst / "frames.csv").read_bytes(), b"keep")

    def test_mp4_with_reordered_frames(self):
        self.movie = self.root / "sample.mp4"
        with av.open(str(self.movie), mode="w") as out:
            track = out.add_stream("mpeg4", rate=30)
            ctx = track.codec_context
            ctx.width, ctx.height, ctx.pix_fmt = 160, 96, "yuv420p"
            ctx.max_b_frames = 2
            for n in range(30):
                frame = av.VideoFrame.from_image(Image.new("RGB", (160, 96), (n * 8, 0, 0)))
                frame.pts = n
                frame.time_base = Fraction(1, 30)
                out.mux(track.encode(frame))
            out.mux(track.encode())
        report = self.scan()
        self.assertEqual(report["decodedInWindow"], 30)
        self.assertAlmostEqual(report["lastSeconds"], 29 / 30)
        self.assertIsNone(report["warning"])

    def test_bad_interval(self):
        self.scan("--start", "4", "--end", "2", ok=False)
        self.scan("--start", "100", ok=False)
        self.assertFalse((self.dst / "summary.json").exists())
