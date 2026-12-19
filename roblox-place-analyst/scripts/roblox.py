"""Public Roblox research and local XML inventory. Python 3.10+."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import sys
import time
from urllib.error import URLError
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import urlopen

from inventory import inspect_file
from share import resolve, target as place_id


def keyword(value):
    value = value.strip()
    if not value or re.search(r"://|privateserverlinkcode|[?&#]", value, re.I):
        raise argparse.ArgumentTypeError("Use a plain title or search term, without links")
    return value


def fields(obj, names):
    return {k: obj.get(k) for k in names.split()}


def as_dict(value):
    return value if isinstance(value, dict) else {}


def valid_id(value):
    return type(value) is int and value > 0


def price(product):
    raw = as_dict(product.get("purchasePrice"))
    qty = as_dict(raw.get("quantity"))
    n, exp = qty.get("significand"), qty.get("exponent")
    if type(n) is int and type(exp) is int and -12 <= exp <= 12 and raw.get("currencyCode"):
        amount = format(Decimal(n).scaleb(exp), "f")
        if "." in amount:
            amount = amount.rstrip("0").rstrip(".")
        return f"{amount} {raw['currencyCode']}"
    return None


class Research:
    def __init__(self):
        self.data = {"checkedUTC": datetime.now(timezone.utc).isoformat(),
                     "sources": {}, "errors": {}}

    def get(self, key, url, field="data"):
        self.data["sources"][key] = url
        try:
            for attempt in range(2):
                try:
                    with urlopen(url, timeout=10) as response:
                        payload = json.load(response)
                    break
                except (TimeoutError, URLError) as exc:
                    if (attempt or key not in {"search", "identity", "details", "universe", "game"}
                            or not isinstance(getattr(exc, "reason", exc), TimeoutError)):
                        raise
                    self.data.setdefault("timeoutRetries", []).append(key)
                    time.sleep(0.5)
            if not isinstance(payload, dict) or payload.get("errors"):
                raise ValueError("Unexpected response")
            if field is None:
                return payload
            rows = payload.get(field)
            if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows):
                raise ValueError(f"Expected list of objects in {field}")
            return rows
        except (OSError, HTTPException, ValueError) as exc:
            self.data["errors"][key] = str(exc)
            return {} if field is None else []

    def search(self, query):
        params = urlencode({"searchQuery": query, "sessionId": str(uuid.uuid4())})
        groups = self.get("search", "https://apis.roblox.com/search-api/omni-search?" + params,
                          "searchResults")
        found = {}
        for group in groups:
            if group.get("contentGroupType") != "Game":
                continue
            contents = group.get("contents")
            if not isinstance(contents, list):
                self.data["errors"]["search"] = "Missing game contents"
                continue
            for item in contents:
                pid = as_dict(item).get("rootPlaceId")
                if not valid_id(pid) or item.get("isSponsored"):
                    continue
                row = fields(item, "name creatorName creatorId universeId rootPlaceId")
                row["url"] = f"https://www.roblox.com/games/{pid}"
                found.setdefault(pid, row)
        self.data["matches"] = list(found.values())[:8]

    def game(self, pid):
        data = self.data
        data["place"] = f"https://www.roblox.com/games/{pid}"
        info = self.get("universe", f"https://apis.roblox.com/universes/v1/places/{pid}/universe", None)
        uid = info.get("universeId")
        if not valid_id(uid):
            data["errors"].setdefault("universe", "Unknown place")
            return
        data["universeId"] = uid
        rows = self.get("game", f"https://games.roblox.com/v1/games?universeIds={uid}&lang=en")
        game = next((r for r in rows if r.get("id") == uid), None)
        if game:
            data["game"] = fields(game, "rootPlaceId name creator description updated maxPlayers genre_l1 genre_l2")
        else:
            data["errors"].setdefault("game", "No matching public details")
        media = self.get("media", f"https://games.roblox.com/v2/games/{uid}/media")
        data["media"] = [fields(m, "assetType imageId videoId videoHash altText")
                         for m in media if m.get("approved") is True]
        ids = list(dict.fromkeys(str(m["imageId"]) for m in data["media"] if valid_id(m["imageId"])))[:10]
        if ids:
            data["previews"] = self.get("previews", "https://thumbnails.roblox.com/v1/assets?assetIds="
                                        + ",".join(ids) + "&size=768x432&format=Png")
        badges = self.get("badges", f"https://badges.roblox.com/v1/universes/{uid}/badges?limit=10&sortOrder=Desc")
        data["recentBadges"] = [fields(b, "id name description enabled created") for b in badges]

    def models(self, query, free=False, no_scripts=False):
        base = "https://apis.roblox.com/toolbox-service/v1/"
        hits = self.get("search", base + "marketplace/10?" + urlencode({"keyword": query, "limit": 10}))
        ids = dict.fromkeys(h["id"] for h in hits if valid_id(h.get("id")))
        self.data["searched"] = len(ids)
        self.data["candidates"] = []
        if not ids:
            return
        details = self.get("details", base + "items/details?assetIds=" + ",".join(map(str, ids)))
        seen = set()
        for item in details:
            asset = as_dict(item.get("asset"))
            aid = asset.get("id")
            if not valid_id(aid) or aid not in ids or aid in seen or asset.get("typeId") != 10:
                continue
            seen.add(aid)
            product = as_dict(item.get("fiatProduct"))
            if free and not all(product.get(k) is True for k in ("isFree", "published", "purchasable")):
                continue
            technical = as_dict(asset.get("modelTechnicalDetails"))
            counts = as_dict(technical.get("instanceCounts"))
            if no_scripts and (asset.get("hasScripts") is not False or counts.get("script", 0) != 0):
                continue
            row = fields(asset, "id name hasScripts updatedUtc")
            row["description"] = str(asset.get("description") or "")[:600]
            row["instanceCounts"] = counts
            row["creator"] = as_dict(item.get("creator")).get("name")
            row["product"] = fields(product, "isFree published purchasable purchasePrice")
            row["price"] = price(product)
            row["summary"] = technical.get("objectMeshSummary")
            row["url"] = f"https://create.roblox.com/store/asset/{aid}"
            self.data["candidates"].append(row)
        self.data["unresolvedIds"] = sorted(set(ids) - seen)


def analyze(target):
    client = Research()
    pid = target if isinstance(target, int) else resolve(client, target)
    if pid:
        client.game(pid)
    data = client.data
    if isinstance(target, str) and data.get("resolution", "").startswith("Unique"):
        # The URL match is inferred. Reject inconsistent identity across endpoints.
        expected = next((row for row in data["matches"] if row["rootPlaceId"] == pid), {})
        game = as_dict(data.get("game"))
        creator_id = as_dict(game.get("creator")).get("id")
        if ((data.get("universeId") and data["universeId"] != expected.get("universeId"))
                or (game and game.get("rootPlaceId") != pid)
                or (creator_id and expected.get("creatorId") and creator_id != expected["creatorId"])):
            data["errors"]["identity"] = "Conflicting root, universe or creator. Verify manually."
            for key in ("place", "game", "universeId", "media", "previews", "recentBadges", "resolution"):
                data.pop(key, None)
    return data


def batch(values):
    targets = []
    for value in values:
        try:
            targets.append(place_id(value))
        except argparse.ArgumentTypeError:
            targets.append(None)
    unique = list(dict.fromkeys(t for t in targets if t is not None))
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(zip(unique, pool.map(analyze, unique)))
    rows = []
    for index, target in enumerate(targets, 1):
        data = results.get(target, {"errors": {"input": "Unsupported place link or ID"}})
        errors = data["errors"]
        if "input" in errors:
            status = "invalid"
        elif "identity" in errors:
            status = "conflict"
        elif "game" in data:
            status = "partial" if errors else "resolved"
        elif "matches" in data and not ({"search", "universe", "game"} & errors.keys()):
            status = "ambiguous"
        else:
            status = "unavailable"
        rows.append({"inputIndex": index, "status": status, **data})
    return {"results": rows, "uniqueRequests": len(unique),
            "errors": {str(r["inputIndex"]): r["errors"] for r in rows if r["errors"]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--place", type=place_id, help="Public games or ExperienceDetails URL, or place ID")
    mode.add_argument("--batch", nargs="+", help="Public place links or IDs in input order")
    mode.add_argument("--search", type=keyword, help="Look up titles and creators")
    mode.add_argument("--models", type=keyword, help="Search up to ten Creator Store models")
    mode.add_argument("--inspect", metavar="FILE", help="Offline inventory of a .rbxlx or .rbxmx")
    parser.add_argument("--free", action="store_true", help="Only published, purchasable free models")
    parser.add_argument("--no-scripts", action="store_true", help="Only explicit hasScripts=false")
    args = parser.parse_args()
    if (args.free or args.no_scripts) and not args.models:
        parser.error("Filters require --models")
    client = Research()
    if args.batch:
        if len(args.batch) > 25:
            parser.error("Use up to 25 links per batch")
        client.data = batch(args.batch)
    elif args.place:
        client.data = analyze(args.place)
    elif args.search:
        client.search(args.search)
    elif args.models:
        client.models(args.models, args.free, args.no_scripts)
    else:
        try:
            client.data["inventory"] = inspect_file(args.inspect)
        except (OSError, ValueError) as exc:
            client.data["errors"]["inspect"] = str(exc)
    sys.stdout.buffer.write((json.dumps(client.data, ensure_ascii=False, indent=2) + "\n").encode())
    return int(bool(client.data["errors"]))


if __name__ == "__main__":
    sys.exit(main())
