"""Vercel serverless RSS endpoint for Varta Vana.

Returns the same payload shape as news.json, but fetches Google News live on
the server. This avoids browser CORS issues and third-party proxy reliance,
and needs no filesystem write (Vercel functions are stateless/read-only).
"""
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler

CATS = {
    "ap": "Andhra Pradesh politics",
    "india": "India politics",
    "geo": "geopolitics",
    "world": "world news",
    "tech": "AI technology",
    "fact": "fact check viral claim India",
}
LIMIT = 15


def fetch_category(query):
    url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(query + " when:3d")
        + "&hl=en-IN&gl=IN&ceid=IN:en"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (VartaVanaBot)"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        root = ET.fromstring(resp.read())

    items, seen = [], set()
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        if not title or not link or title in seen:
            continue
        seen.add(title)
        ts = None
        pub = node.findtext("pubDate")
        if pub:
            try:
                ts = int(parsedate_to_datetime(pub).timestamp() * 1000)
            except (TypeError, ValueError):
                ts = None
        items.append({"title": title, "link": link, "ts": ts})

    items.sort(key=lambda i: i["ts"] or 0, reverse=True)
    return items[:LIMIT]


def send(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "public, max-age=0, s-maxage=60")
    handler.end_headers()
    handler.wfile.write(body)


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        cat = query.get("cat", [""])[0]
        if cat not in CATS:
            send(self, 400, {"error": "unknown category", "allowed": sorted(CATS)})
            return
        try:
            items = fetch_category(CATS[cat])
        except Exception as exc:
            send(self, 502, {"error": "upstream RSS failed: %s" % exc})
            return
        send(self, 200, {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "categories": {cat: items},
        })

    def log_message(self, fmt, *args):
        # Keep Vercel logs quiet; failures still return a JSON error above.
        pass
