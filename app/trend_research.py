"""Collect public Hindi entertainment trend headlines; does not download media."""
from __future__ import annotations
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

QUERIES = [
    "Bollywood Hindi entertainment",
    "Hindi celebrity interview talk show",
    "Hindi comedy viral moment",
    "Indian reality show entertainment",
    "Bollywood event award show Hindi",
]
OUT = Path("output/trend_candidates.json")
USER_AGENT = "Mozilla/5.0 (compatible; CinomanyaTrendResearch/1.1)"

def clean(value: str | None) -> str:
    return re.sub(r"\\s+", " ", value or "").strip()

def fetch(query: str) -> list[dict]:
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "hi", "gl": "IN", "ceid": "IN:hi"}
    )
    for attempt in range(3):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                root = ET.fromstring(response.read())
            rows = []
            for item in root.findall("./channel/item")[:12]:
                title = clean(item.findtext("title"))
                link = clean(item.findtext("link"))
                date = clean(item.findtext("pubDate"))
                if title and link:
                    rows.append({
                        "query": query, "title": title, "source_url": link,
                        "published": date, "discovery_only": True,
                        "media_rights_verified": False, "publishable": False
                    })
            return rows
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 2:
                wait = 5 * (attempt + 1)
                print(f"Rate limited; retrying query after {wait}s.")
                time.sleep(wait)
                continue
            print(f"WARNING: RSS query failed ({query}): HTTP {exc.code}")
            return []
        except Exception as exc:
            print(f"WARNING: RSS query failed ({query}): {exc}")
            return []
    return []

def main() -> int:
    candidates, seen = [], set()
    for index, query in enumerate(QUERIES):
        for row in fetch(query):
            key = row["title"].casefold()
            if key not in seen:
                seen.add(key)
                candidates.append(row)
        if index < len(QUERIES) - 1:
            time.sleep(2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "language": "hi",
        "count": len(candidates),
        "notice": "Headline discovery only. Verify facts, rights, originality and Meta policy before creating or publishing content.",
        "candidates": candidates
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Collected {len(candidates)} Hindi entertainment headline candidates.")
    print(f"Report: {OUT}")
    print("No third-party media was downloaded or published.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
