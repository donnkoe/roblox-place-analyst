"""Summarize serialized Roblox instances without evaluating Luau or fetching assets."""
from collections import Counter
from pathlib import Path
import re
from xml.parsers import expat

LIMIT = 64 * 1024 * 1024
ASSET = re.compile(r"(?:rbxassetid://|https?://(?:www\.)?roblox\.com/asset/?\?id=)"
                   r"([1-9][0-9]{0,18})(?:&.*)?", re.I)
SCRIPTS = {"Script", "LocalScript", "ModuleScript"}


def inspect_file(filename):
    path = Path(filename)
    if path.suffix.lower() not in {".rbxlx", ".rbxmx"}:
        raise ValueError("Export a Roblox XML file (.rbxlx or .rbxmx)")
    parser = expat.ParserCreate()
    stack = []
    items = []
    classes = Counter()
    assets = Counter()
    script_locations = Counter()
    text = []

    def reject_dtd(*_):
        raise ValueError("DTD declarations are unsupported")

    def start(tag, attrs):
        if not stack and tag != "roblox":
            raise ValueError("Expected Roblox XML")
        if len(stack) >= 512:
            raise ValueError("Excessive nesting")
        stack.append((tag, attrs.get("name", "")[:80]))
        if tag == "Item":
            kind = attrs.get("class", "Unknown")[:80]
            items.append(kind)
            classes[kind] += 1
            if kind in SCRIPTS:
                script_locations["/".join(items)] += 1
        text.clear()

    def characters(chunk):
        if stack and stack[-1][0] in ("url", "uri") and len(text) < 256:
            text.append(chunk[:256])

    def end(tag):
        if (tag in ("url", "uri") and items and len(stack) >= 4
                and stack[-2][0] in ("Content", "ContentId")
                and stack[-3][0] == "Properties" and stack[-4][0] == "Item"):
            match = ASSET.fullmatch("".join(text).strip())
            if match:
                assets[(match[1], items[-1], stack[-2][1])] += 1
        if tag == "Item":
            items.pop()
        stack.pop()
        text.clear()

    parser.StartDoctypeDeclHandler = reject_dtd
    parser.StartElementHandler = start
    parser.CharacterDataHandler = characters
    parser.EndElementHandler = end
    try:
        if not path.is_file():
            raise ValueError("Expected a local XML file")
        with path.open("rb") as stream:
            size = 0
            while chunk := stream.read(65536):
                size += len(chunk)
                if size > LIMIT:
                    raise ValueError("XML exceeds 64 MiB. Export a smaller selection.")
                parser.Parse(chunk, False)
            parser.Parse(b"", True)
    except expat.ExpatError as exc:
        raise ValueError(f"Invalid XML at line {exc.lineno}") from exc
    return {
        "instances": sum(classes.values()),
        "classes": dict(classes),
        "scripts": sum(script_locations.values()),
        "scriptClassPaths": dict(script_locations.most_common(30)),
        "uniqueAssetIds": len({key[0] for key in assets}),
        "referenceGroups": len(assets),
        "topReferences": [
            {"id": aid, "class": kind, "property": prop, "count": n}
            for (aid, kind, prop), n in assets.most_common(50)
        ],
    }
