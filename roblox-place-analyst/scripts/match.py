"""Rank Creator Store previews against an isolated object. No image uploads."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import urlopen

from roblox import Research, keyword, valid_id
from video import region

version = f"py{sys.version_info.major}{sys.version_info.minor}"
deps = Path.home() / ".codex" / "roblox-place-analyst" / version
if deps.is_dir():
    sys.path.append(str(deps))
try:
    from PIL import Image, ImageChops, ImageOps, ImageStat
except ImportError:
    sys.exit("Install Pillow >= 10.1 to compare thumbnails")


def descriptor(source, crop=None):
    with Image.open(source) as raw:
        if raw.width * raw.height > 32_000_000:
            raise ValueError("Image too large")
        pic = ImageOps.exif_transpose(raw)
        if crop:
            if crop[2] > pic.width or crop[3] > pic.height:
                raise ValueError(f"Crop exceeds actual image size {pic.width}x{pic.height}")
            pic = pic.crop(crop)
        pic = pic.convert("RGBA")
    pic.thumbnail((256, 256))
    mask = pic.getchannel("A").point(lambda x: 255 if x > 64 else 0)
    if not mask.getbbox():
        raise ValueError("Empty image")
    pic = pic.crop(mask.getbbox())
    mask = pic.getchannel("A").point(lambda x: 255 if x > 64 else 0)
    rgb = pic.convert("RGB")
    # Color frequencies inside the foreground, retaining brightness.
    bins = [0] * 64
    for (r, g, b), alpha in zip(rgb.get_flattened_data() if hasattr(rgb, "get_flattened_data") else rgb.getdata(), mask.tobytes()):
        if alpha:
            bins[(r // 64) * 16 + (g // 64) * 4 + b // 64] += 1
    total = sum(bins)
    canvas = Image.new("RGB", pic.size, (128, 128, 128))
    canvas.paste(rgb, mask=mask)
    return ([v / total for v in bins], canvas.convert("L").resize((16, 16)),
            pic.width / pic.height)


def distance(a, b):
    color = sum(abs(x - y) for x, y in zip(a[0], b[0])) / 2
    layout = ImageStat.Stat(ImageChops.difference(a[1], b[1])).mean[0] / 255
    aspect = 1 - min(a[2], b[2]) / max(a[2], b[2])
    return round(0.45 * color + 0.30 * layout + 0.25 * aspect, 5)


def fetch(url, crop=None):
    target = urlsplit(url)
    if target.scheme != "https" or not target.netloc.endswith(".rbxcdn.com"):
        raise ValueError("Unexpected preview host")
    with urlopen(url, timeout=12) as res:
        data = res.read(6_000_001)
    if len(data) > 6_000_000:
        raise ValueError("Preview too large")
    return descriptor(BytesIO(data), crop)


def previews(client, key, ids, size):
    url = ("https://thumbnails.roblox.com/v1/assets?assetIds=" + ",".join(map(str, ids))
           + "&size=" + size + "&format=Png")
    return {r["targetId"]: r["imageUrl"] for r in client.get(key, url)
            if valid_id(r.get("targetId")) and r["targetId"] in ids
            and r.get("state") == "Completed" and isinstance(r.get("imageUrl"), str)}


def compare(client, ref):
    data = client.data
    rows = data["candidates"]
    ids = [row["id"] for row in rows]
    urls = previews(client, "modelPreviews", ids, "420x420") if ids else {}

    def score(row):
        url = urls.get(row["id"])
        row.update(preview=url, distance=None, attribution="candidate only", review="unscored")
        if url:
            try:
                row["distance"] = distance(ref, fetch(url))
                row["review"] = "Check category, silhouette, function and differences before recommending"
            except (OSError, ValueError, HTTPException, Image.DecompressionBombError):
                pass

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(score, rows))
    rows.sort(key=lambda r: r["distance"] if r["distance"] is not None else 2)
    data["compared"] = sum(row["distance"] is not None for row in rows)
    data["unscored"] = [row["id"] for row in rows if row["distance"] is None]
    data["metric"] = "Lower distance means closer color, layout and aspect, never proof of origin."
    if rows and not data["compared"]:
        data["errors"]["previews"] = "No comparable model previews"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--reference", type=Path, help="Local PNG/JPEG/WebP")
    source.add_argument("--image-id", type=int, help="Public Roblox game image ID at 384x216")
    parser.add_argument("--roi", type=region, help="Object x,y,width,height in reference pixels")
    parser.add_argument("--models", required=True, type=keyword)
    parser.add_argument("--free", action="store_true")
    parser.add_argument("--no-scripts", action="store_true")
    args = parser.parse_args()
    client = Research()
    try:
        if args.reference:
            ref = descriptor(args.reference, args.roi)
        else:
            if not valid_id(args.image_id):
                parser.error("Use a positive image ID")
            url = previews(client, "gameImage", [args.image_id], "384x216").get(args.image_id)
            if not url:
                raise ValueError("No completed game preview")
            ref = fetch(url, args.roi)
        client.models(args.models, args.free, args.no_scripts)
        compare(client, ref)
    except (OSError, ValueError, HTTPException, Image.DecompressionBombError) as exc:
        client.data["errors"]["reference"] = str(exc)
    sys.stdout.buffer.write((json.dumps(client.data, ensure_ascii=False, indent=2) + "\n").encode())
    return int(bool(client.data["errors"]))


if __name__ == "__main__":
    sys.exit(main())
