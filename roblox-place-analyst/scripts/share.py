"""Resolve public ExperienceDetails pages using anonymous Roblox metadata."""
import argparse
import html
from html.parser import HTMLParser
from http.client import HTTPException
import re
import time
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler


HOSTS = {"www.roblox.com", "roblox.com", "m.roblox.com"}
PUBLIC_PATH = re.compile(r"/(?:[a-z]{2}(?:-[a-z]{2})?/)?(share(?:-links)?|games/([1-9][0-9]{0,18})(?:/.*)?)/?", re.I)


def public_url(value):
    url = urlsplit(value)
    if url.scheme != "https" or url.netloc.lower() not in HOSTS:
        raise ValueError("Expected HTTPS Roblox URL")
    match = PUBLIC_PATH.fullmatch(url.path)
    if not match:
        raise ValueError("Not a public place link")
    if match[2]:
        return int(match[2])
    params = parse_qs(url.query, keep_blank_values=True, max_num_fields=40)
    codes = params.get("code", [])
    if (params.get("type") != ["ExperienceDetails"] or len(codes) != 1
            or not re.fullmatch("[a-fA-F0-9]{32}", codes[0])):
        raise ValueError("Only public ExperienceDetails links are supported")
    return "https://www.roblox.com/share-links?" + urlencode(
        {"code": codes[0], "type": "ExperienceDetails"})


def target(value):
    value = html.unescape(value.strip().replace(r"\&", "&"))
    if re.fullmatch("[1-9][0-9]{0,18}", value):
        return int(value)
    try:
        # Legacy HTTP game URLs are parsed locally and never fetched as HTTP.
        if value.startswith("http://") and "/games/" in value:
            value = "https://" + value[7:]
        return public_url(value)
    except ValueError:
        raise argparse.ArgumentTypeError("Use a place ID, games URL or public ExperienceDetails link") from None


class RobloxRedirect(HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("property") in {"og:title", "og:description"}:
            self.values[values["property"]] = values.get("content") or ""


def title(value):
    return re.sub(r"^(?:\s*\[[^]]{1,50}\]\s*)+", "", value).strip()


def words(value):
    return " ".join(re.findall(r"\w+", value.casefold()))


def read_page(link):
    with build_opener(RobloxRedirect()).open(link, timeout=12) as response:
        destination = public_url(response.geturl())
        meta = Metadata()
        if not isinstance(destination, int):
            meta.feed(response.read(2_000_000).decode("utf-8", "replace"))
        return destination, meta


def resolve(client, link):
    data = client.data
    try:
        try:
            destination, meta = read_page(link)
        except (TimeoutError, URLError) as exc:
            if not isinstance(getattr(exc, "reason", exc), TimeoutError):
                raise
            data["shareTimeoutRetries"] = 1
            time.sleep(0.5)
            destination, meta = read_page(link)
        if isinstance(destination, int):
            data["resolution"] = "Roblox game redirect"
            return destination
        name = title(meta.values.get("og:title", ""))
        description = meta.values.get("og:description", "")
        if (not name or len(name) > 160 or not words(name)
                or re.search(r"https?://|[a-f0-9]{32}|privateserverlinkcode", name, re.I)):
            raise ValueError()
        client.search(name)
        matches = client.data["matches"]
        candidates = [m for m in matches if isinstance(m.get("name"), str)
                      and title(m["name"]).casefold() == name.casefold()
                      and type(m.get("universeId")) is int and m["universeId"] > 0]
        if candidates:
            ids = ",".join(str(m["universeId"]) for m in candidates)
            rows = client.get("identity", "https://games.roblox.com/v1/games?universeIds=" + ids + "&lang=en")
            verified = []
            for match in candidates:
                for row in rows:
                    if (row.get("id") != match["universeId"]
                            or row.get("rootPlaceId") != match["rootPlaceId"]
                            or not isinstance(row.get("name"), str)
                            or title(row["name"]).casefold() != name.casefold()
                            or not isinstance(row.get("description"), str)):
                        continue
                    signature = words(row["description"])[:180]
                    if len(signature) >= 48 and signature in words(description):
                        verified.append(match["rootPlaceId"])
            if len(set(verified)) == 1:
                data["resolution"] = "Unique public title and description match among search candidates"
                return verified[0]
        data["errors"]["share"] = "No unique verified match. Check candidates or supply a games URL."
    except (OSError, HTTPException) as exc:
        data["errors"]["share"] = ("Public page timed out" if isinstance(
            getattr(exc, "reason", exc), TimeoutError) else "Public page unavailable")
    except ValueError:
        data["errors"]["share"] = "Invalid public metadata or unsupported redirect."
    return None
