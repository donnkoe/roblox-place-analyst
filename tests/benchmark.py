"""Opt-in live title retrieval benchmark. No private share codes in fixtures."""
import concurrent.futures
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "roblox-place-analyst" / "scripts"))
from roblox import Research


def measure(pair):
    title, expected = pair
    client = Research()
    client.search(title)
    ids = [row["rootPlaceId"] for row in client.data["matches"]]
    rank = ids.index(expected) + 1 if expected in ids else None
    status = ("unavailable" if client.data["errors"] else
              "first" if rank == 1 else "later" if rank else "missing")
    return dict(title=title, expected=expected, first=ids[0] if ids else None,
                rank=rank, status=status)


def summarize(rows):
    counts = {key: sum(r["status"] == key for r in rows)
              for key in ("first", "later", "missing", "unavailable")}
    return dict(total=len(rows), **counts, top8=counts["first"] + counts["later"])


def main():
    cases = json.loads((HERE / "place_ids.json").read_text(encoding="utf-8"))
    stamp = datetime.now(timezone.utc).isoformat()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(measure, cases.items()))
    print(json.dumps(dict(checkedUTC=stamp, counts=summarize(rows), rows=rows), indent=2))


if __name__ == "__main__":
    main()
