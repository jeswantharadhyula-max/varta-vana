"""Fetch latest news for VARTA VANA and save it to news.json.

Runs on GitHub Actions every 30 minutes. Uses only the Python standard library.
If one category fails, its previous data is kept so the website never goes blank.
"""
import json
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

CATS = {
    "ap": "Andhra Pradesh politics",
    "india": "India politics",
    "geo": "geopolitics",
    "world": "world news",
    "tech": "AI technology",
    "fact": "fact check viral claim India",
}
OUT = "news.json"
LIMIT = 15


def fetch_category(query):
    url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(query + " when:3d")
        + "&hl=en-IN&gl=IN&ceid=IN:en"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (VartaVanaBot)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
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


def main():
    try:
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f).get("categories", {})
    except (OSError, ValueError):
        old = {}

    result, ok = {}, 0
    for key, query in CATS.items():
        try:
            items = fetch_category(query)
            if not items:
                raise ValueError("no items")
            result[key] = items
            ok += 1
            print(f"{key}: {len(items)} stories")
        except Exception as exc:  # keep old data on any failure
            print(f"{key}: failed ({exc}); keeping previous data", file=sys.stderr)
            result[key] = old.get(key, [])

    if ok == 0:
        print("All categories failed.", file=sys.stderr)
        sys.exit(1)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "categories": result,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
