"""Discover YouTube and connected Facebook Page video metadata only.

This module does not download or rip videos from either platform.
"""
from __future__ import annotations
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("output/platform_candidates.json")
YT_API = "https://www.googleapis.com/youtube/v3/search"
GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", "v23.0")

def get_json(url: str, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "CinomanyaSourceDiscovery/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def youtube_candidates() -> list[dict]:
    key = os.getenv("YOUTUBE_API_KEY")
    if not key:
        print("YouTube discovery skipped: YOUTUBE_API_KEY is not configured.")
        return []
    terms = [
        "Hindi Bollywood interview",
        "Hindi comedy talk show",
        "Hindi celebrity event",
        "Hindi entertainment viral moment",
    ]
    found = []
    for term in terms:
        params = urllib.parse.urlencode({
            "part": "snippet", "type": "video", "maxResults": 10,
            "q": term, "relevanceLanguage": "hi", "regionCode": "IN",
            "key": key,
        })
        try:
            data = get_json(f"{YT_API}?{params}")
            for item in data.get("items", []):
                vid = item.get("id", {}).get("videoId")
                snippet = item.get("snippet", {})
                if vid:
                    found.append({
                        "platform": "youtube",
                        "title": snippet.get("title", ""),
                        "description": snippet.get("description", "")[:500],
                        "channel": snippet.get("channelTitle", ""),
                        "published_at": snippet.get("publishedAt", ""),
                        "url": f"https://www.youtube.com/watch?v={vid}",
                        "video_id": vid,
                        "media_file_downloaded": False,
                        "rights_verified": False,
                    })
        except Exception as exc:
            print(f"WARNING: YouTube metadata search failed for {term}: {exc}")
    return found

def facebook_page_candidates() -> list[dict]:
    token = os.getenv("META_PAGE_ACCESS_TOKEN")
    page_id = os.getenv("META_PAGE_ID")
    if not token or not page_id:
        print("Facebook discovery skipped: META_PAGE_ID / META_PAGE_ACCESS_TOKEN missing.")
        return []
    url = (
        f"https://graph.facebook.com/{GRAPH_VERSION}/{page_id}/videos?"
        + urllib.parse.urlencode({
            "fields": "id,description,created_time,permalink_url",
            "limit": 25,
            "access_token": token,
        })
    )
    try:
        data = get_json(url)
    except Exception as exc:
        print(f"WARNING: Connected Facebook Page feed unavailable: {exc}")
        return []
    found = []
    for item in data.get("data", []):
        found.append({
            "platform": "facebook_page",
            "title": (item.get("description") or "")[:160],
            "published_at": item.get("created_time", ""),
            "url": item.get("permalink_url", ""),
            "video_id": item.get("id", ""),
            "media_file_downloaded": False,
            "rights_verified": False,
            "note": "Metadata from the Page connected by the owner; confirm ownership/permission before reuse."
        })
    return found

def main() -> int:
    candidates = youtube_candidates() + facebook_page_candidates()
    unique = {}
    for item in candidates:
        if item.get("url"):
            unique[item["url"]] = item
    OUT.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "language": "hi",
        "count": len(unique),
        "notice": "Discovery metadata only. No platform video was downloaded. Obtain rights and a permitted media file before editing or publishing.",
        "candidates": list(unique.values()),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Discovered {len(unique)} Facebook / YouTube video metadata candidates.")
    print("No video files were downloaded.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
