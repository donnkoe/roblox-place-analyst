"""Build a portable browser report from research notes or roblox.py JSON."""
import argparse
import base64
import json
from pathlib import Path


def read(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    return data


def prepare(data, models=()):
    if "games" not in data:
        games = []
        for row in data.get("results", [data]):
            game = row.get("game") or {}
            games.append(dict(name=game.get("name") or "Unresolved",
                              source=row.get("place", ""),
                              choice=game.get("description") or "No description",
                              test="Check gameplay before designing a test.",
                              status=row.get("status", "metadata"),
                              issues=", ".join(row.get("errors", {})),
                              players=game.get("maxPlayers"),
                              genre=game.get("genre_l1"),
                              author=(game.get("creator") or {}).get("name")))
        notes = {key: data[key] for key in ("events", "assets", "steps", "prototype", "later") if key in data}
        data = {**notes, "games": games, "title": "Place comparison",
                "subtitle": "Public descriptions and metadata only. Verify each player decision in footage."}
    games = data["games"]
    if not isinstance(games, list) or not 1 <= len(games) <= 25:
        raise ValueError("Supply 1–25 games")
    for game in games:
        if not isinstance(game, dict) or not game.get("name"):
            raise ValueError("Each game needs a name")
    for key in ("events", "steps", "assets"):
        rows = data.setdefault(key, [])
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must contain objects")
    for step in data["steps"]:
        if not all(step.get(k) for k in ("state", "action", "server", "ui", "test")):
            raise ValueError("Each step needs state, action, server, ui and test")
    for model in models:
        data["assets"].extend(model["candidates"])
    seen = set()
    cards = []
    for asset in data["assets"]:
        aid = str(asset["id"])
        if not aid.isascii() or not aid.isdigit() or int(aid) < 1:
            raise ValueError("Invalid asset ID")
        if aid not in seen:
            cards.append(dict(asset, id=aid))
            seen.add(aid)
    data["assets"] = cards
    return data


def previews(data):
    from roblox import Research
    client = Research()
    rows = data["assets"]
    for start in range(0, len(rows), 10):
        group = rows[start:start+10]
        url = ("https://thumbnails.roblox.com/v1/assets?assetIds=" +
               ",".join(a["id"] for a in group) + "&size=420x420&format=Png")
        urls = {str(r.get("targetId")): r.get("imageUrl") for r in client.get(str(start), url)
                if r.get("state") == "Completed"}
        for row in group:
            row["preview"] = urls.get(row["id"]) or row.get("preview")
    if client.data["errors"]:
        print("Some thumbnails could not be refreshed. Store links remain available.")


def render(data, cover=None):
    data.pop("cover", None)
    if cover:
        raw = Path(cover).read_bytes()
        if not raw.startswith(b"\x89PNG\r\n\x1a\n") or len(raw) > 4000000:
            raise ValueError("Use a PNG up to 4 MB")
        data["cover"] = "data:image/png;base64," + base64.b64encode(raw).decode()
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    return Path(__file__).with_name("report.html").read_text(encoding="utf8").replace("/*DATA*/", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--models", action="append", default=[], type=Path)
    parser.add_argument("--previews", action="store_true", help="Request preview URLs from Roblox")
    parser.add_argument("--cover", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".html":
            raise ValueError("Choose an .html output")
        data = prepare(read(args.input), [read(p) for p in args.models])
        if args.previews:
            previews(data)
        page = render(data, args.cover)
        with args.out.open("w" if args.force else "x", encoding="utf8") as file:
            file.write(page)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
