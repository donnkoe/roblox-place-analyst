"""Offline frame evidence for a local recording. Install requirements-video.txt."""
import argparse
import csv
from fractions import Fraction
import heapq
import json
from pathlib import Path
import sys


def seconds(value):
    try:
        parts = value.split(":")
        if not 1 <= len(parts) <= 3:
            raise ValueError()
        result = Fraction(0)
        for i, part in enumerate(parts):
            n = Fraction(part)
            if n < 0 or (i and n >= 60):
                raise ValueError()
            result = 60 * result + n
        return result
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("Use positive seconds or HH:MM:SS.sss") from None


def region(value):
    try:
        x, y, w, h = map(int, value.split(","))
        if min(x, y) < 0 or min(w, h) <= 0:
            raise ValueError()
        return x, y, x + w, y + h
    except ValueError:
        raise argparse.ArgumentTypeError("Use x,y,width,height in pixels") from None


def sheet(items, path):
    from PIL import Image, ImageDraw
    canvas = Image.new("RGB", (1200, 252 * ((len(items) + 2) // 3)), "#0b111c")
    draw = ImageDraw.Draw(canvas)
    for pos, (index, stamp, pic) in enumerate(items):
        x, y = pos % 3 * 400, pos // 3 * 252
        canvas.paste(pic, (x + (400 - pic.width) // 2, y + (222 - pic.height) // 2))
        draw.text((x + 8, y + 224), f"#{index}   {stamp:.6f}s", fill="#b5ecfa", font_size=16)
    canvas.save(path, quality=92)


def scan(args):
    # Optional per-user install for the current Python ABI, outside the skill bundle.
    version = f"py{sys.version_info.major}{sys.version_info.minor}"
    optional = Path.home() / ".codex" / "roblox-place-analyst" / version
    if optional.is_dir():
        sys.path.append(str(optional))
    import av
    from PIL import ImageChops, ImageStat

    if not args.file.is_file() or args.file.suffix.lower() not in {
            ".mov", ".mp4", ".m4v", ".mkv", ".webm", ".avi"}:
        raise ValueError("Provide a local MP4, MOV, M4V, MKV, WebM or AVI")
    if args.end is not None and args.end <= args.start:
        raise ValueError("--end must be greater than --start")
    dst = args.out
    dst.mkdir(parents=True, exist_ok=False)
    peaks, page = [], []
    count = pages = 0
    origin = previous = last = first = None
    options = {"format_whitelist": "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi",
               "protocol_whitelist": "file"}
    with args.file.open("rb") as src, av.open(src, options=options) as video, (
            dst / "frames.csv").open("w", newline="", encoding="utf-8") as log:
        if not video.streams.video:
            raise ValueError("No video stream")
        stream = video.streams.video[0]
        declared = stream.frames or None
        writer = csv.writer(log)
        writer.writerow(["index", "pts", "time_base", "seconds", "rgb_delta", "luma", "sheet", "tile"])
        for index, frame in enumerate(video.decode(stream)):
            if frame.pts is None or frame.time_base is None:
                raise ValueError(f"No presentation timestamp at frame {index}")
            if frame.is_corrupt:
                raise ValueError(f"Corrupt frame {index}")
            at = frame.pts * frame.time_base
            if origin is None:
                origin = at
            stamp = at - origin
            if last is not None and stamp < last:
                raise ValueError(f"Non-monotonic timestamps at frame {index}")
            if args.end is not None and stamp >= args.end:
                break
            if stamp < args.start:
                continue
            if first is None:
                first = stamp
            last = stamp
            # Keep full resolution only for an explicitly requested crop or PNG.
            if args.roi or args.png:
                pic = frame.to_image()
                if args.roi:
                    if args.roi[2] > pic.width or args.roi[3] > pic.height:
                        raise ValueError("Region outside the video frame")
                    pic = pic.crop(args.roi)
                if args.png:
                    pic.save(dst / f"frame-{index:09d}.png")
                pic.thumbnail((396, 222))
            else:
                scale = min(396 / frame.width, 222 / frame.height, 1)
                pic = frame.reformat(width=max(1, int(frame.width * scale)),
                                     height=max(1, int(frame.height * scale)), format="rgb24").to_image()
            small = pic.resize((96, 54))
            delta = 0.0
            if previous is not None:
                diff = ImageChops.difference(small, previous)
                delta = sum(ImageStat.Stat(diff).mean) / 3
            previous = small
            luma = ImageStat.Stat(small.convert("L")).mean[0]
            filename = f"sheet-{pages + 1:05d}.jpg" if args.every_frame else ""
            writer.writerow([index, frame.pts, str(frame.time_base), f"{float(stamp):.9f}",
                             round(delta, 5), round(luma, 3), filename, len(page) + 1 if filename else ""])
            tile = (index, float(stamp), pic)
            if count == 0:
                opening = tile
            closing = tile
            if count:
                heapq.heappush(peaks, (delta, index, tile))
                if len(peaks) > 10:
                    heapq.heappop(peaks)
            count += 1
            if args.every_frame:
                page.append(tile)
                if len(page) == 12:
                    sheet(page, dst / filename)
                    pages += 1
                    page.clear()
        if not count:
            raise ValueError("No frames in requested interval")
        if page:
            sheet(page, dst / filename)
            pages += 1
        ranked = sorted(peaks, reverse=True)
        tiles = {item[0]: item for item in [opening, *[p[2] for p in ranked], closing]}
        sheet([tiles[i] for i in sorted(tiles)], dst / "changes.jpg")
        warning = None
        if declared and not args.start and args.end is None and declared != count:
            warning = "Declared and decoded frame counts differ. Check the source."
        summary = {
            "decodedInWindow": count, "declaredInStream": declared,
            "streamIndex": stream.index, "firstSeconds": float(first), "lastSeconds": float(last),
            "startInclusive": float(args.start), "endExclusive": float(args.end) if args.end else None,
            "firstIndex": opening[0], "lastIndex": closing[0],
            "roiLTRB": args.roi, "allFrameSheets": pages, "nativePngs": count if args.png else 0,
            "changes": [{"index": i, "seconds": tile[1], "delta": round(d, 5)}
                        for d, i, tile in ranked if d > 0],
            "warning": warning,
        }
    (dst / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New evidence directory")
    parser.add_argument("--start", type=seconds, default=Fraction(0))
    parser.add_argument("--end", type=seconds)
    parser.add_argument("--roi", type=region, help="Optional x,y,width,height crop in encoded pixels")
    parser.add_argument("--every-frame", action="store_true", help="Save every frame in sheets of 12")
    parser.add_argument("--png", action="store_true", help="Export each full-size frame or crop")
    try:
        result = scan(parser.parse_args())
    except ImportError:
        sys.exit("Install video dependencies with python -m pip install -r requirements-video.txt")
    except (OSError, ValueError, RuntimeError, EOFError) as exc:
        sys.exit(f"Scan incomplete: {exc}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
