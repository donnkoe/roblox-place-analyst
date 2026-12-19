"""Audit manually recorded evidence and draw only explicit route observations."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


def audit(data):
    sources = data["sources"]
    for entry in sources.values():
        url = urlsplit(entry["url"])
        if (url.scheme != "https" or not url.hostname or url.username
                or re.search("code=|privateserverlinkcode|/share[/?-]", entry["url"], re.I)):
            raise ValueError("Use direct public source URLs only")
        if not entry["origin"].strip():
            raise ValueError("Credit the original evidence producer")
    claims = []
    for row in data["claims"]:
        support = row.get("support", [])
        oppose = row.get("against", [])
        origins = sorted({sources[key]["origin"].strip().casefold() for key in support})
        for key in oppose:
            if key not in sources:
                raise ValueError("Unknown opposing source")
        if oppose:
            status = "review conflict"
        elif not origins:
            status = "unsupported"
        elif len(origins) == 1:
            status = "single origin"
        else:
            status = "multiple origins"
        claims.append({**row, "originCount": len(origins), "evidenceStatus": status})
    diagrams = []
    for route in data.get("routes", []):
        points = route["observations"]
        if not points or route["source"] not in sources:
            raise ValueError("Identify the footage and observations")
        graph = ["flowchart LR"]
        prev = -1
        for index, obs in enumerate(points):
            ms = obs["ms"]
            if type(ms) is not int or ms <= prev:
                raise ValueError("Use strictly increasing nonnegative integer milliseconds")
            prev = ms
            name = obs["zone"].strip()
            if not name or not re.fullmatch(r"[\w .()/-]{1,70}", name):
                raise ValueError("Use a short plain zone label")
            node = f'Z{index}["{name} · {ms // 60000}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"]'
            if index:
                # A cut or unreviewed interval establishes ordering only.
                arrow = "-->" if obs.get("continuousFromPrevious") is True else "-.->"
                graph.append(f"  Z{index-1} {arrow} {node}")
            else:
                graph.append("  " + node)
        diagrams.append({"source": route["source"], "mode": route.get("mode") or "unknown",
                         "mermaid": "\n".join(graph)})
    return {"claims": claims, "routes": diagrams,
            "limits": "Origins are assigned by the reviewer. Dotted arrows show order only."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    try:
        result = audit(json.loads(parser.parse_args().file.read_text(encoding="utf-8-sig")))
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        sys.exit(f"Invalid evidence file: {exc}")
    sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode())
