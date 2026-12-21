"""Build a vertical Hindi Reel using Pixabay first, with optional legacy Pexels fallback."""
from __future__ import annotations
import asyncio
import json
import os
import subprocess
from pathlib import Path
import requests
import edge_tts

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "content_plan.json"
OUT = ROOT / "output"
VIDEO = OUT / "cinomanya_reel.mp4"
VOICE = OUT / "voice.mp3"
SRT = OUT / "captions.srt"
ALLOWED = {"owned", "licensed", "written_permission", "verified_public_domain",
           "pixabay_content_license", "pexels_license"}

def run(cmd):
    subprocess.run(cmd, check=True)

def split_caption(text, max_chars=34):
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines

def make_srt(text, duration):
    parts = split_caption(text)
    if not parts:
        raise ValueError("Hindi narration is empty")
    segment = duration / len(parts)
    def stamp(seconds):
        ms = int(seconds * 1000)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    rows = []
    for i, line in enumerate(parts):
        start, end = i * segment, min(duration, (i + 1) * segment)
        rows += [str(i + 1), f"{stamp(start)} --> {stamp(end)}", line, ""]
    SRT.write_text("\\n".join(rows), encoding="utf-8")

async def make_voice(text):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="+0%", volume="+0%")
    await communicate.save(str(VOICE))

def find_pixabay_video(query, key):
    response = requests.get(
        "https://pixabay.com/api/videos/",
        params={"key": key, "q": query, "per_page": 20, "safesearch": "true"},
        timeout=30,
    )
    response.raise_for_status()
    hits = response.json().get("hits", [])
    for hit in hits:
        variants = hit.get("videos", {})
        source = variants.get("large") or variants.get("medium") or variants.get("small")
        if source and source.get("url"):
            return {
                "provider": "Pixabay",
                "url": hit.get("pageURL"),
                "id": hit.get("id"),
                "user": hit.get("user"),
                "download_url": source["url"],
                "width": source.get("width", 0),
                "height": source.get("height", 0),
            }
    return None

def find_pexels_video(query, key):
    response = requests.get(
        "https://api.pexels.com/v1/videos/search",
        headers={"Authorization": key},
        params={"query": query, "orientation": "portrait", "size": "medium", "per_page": 10},
        timeout=30,
    )
    response.raise_for_status()
    videos = response.json().get("videos", [])
    for video in videos:
        files = sorted(video.get("video_files", []),
                       key=lambda x: x.get("width", 0) * x.get("height", 0), reverse=True)
        source = next((x for x in files if x.get("file_type") == "video/mp4" and x.get("link")), None)
        if source:
            return {
                "provider": "Pexels", "url": video.get("url"), "id": video.get("id"),
                "user": video.get("user", {}).get("name"),
                "download_url": source["link"], "width": source.get("width", 0),
                "height": source.get("height", 0),
            }
    return None

def download(url, destination):
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        with destination.open("wb") as target:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    target.write(chunk)

def main():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    basis = plan.get("rights_basis")
    evidence = plan.get("rights_evidence", "").strip()
    if basis not in ALLOWED or not evidence or "Replace with" in evidence:
        raise SystemExit("BLOCKED: add a valid rights_basis and specific rights_evidence to content_plan.json.")
    if not plan.get("narration_hi", "").strip():
        raise SystemExit("BLOCKED: Hindi narration is required.")
    OUT.mkdir(exist_ok=True)

    chosen = None
    pixabay_key = os.getenv("PIXABAY_API_KEY")
    pexels_key = os.getenv("PEXELS_API_KEY")
    if pixabay_key:
        try:
            chosen = find_pixabay_video(plan["search_query"], pixabay_key)
        except requests.RequestException as exc:
            print(f"Pixabay search failed: {exc}")
    if not chosen and pexels_key:
        try:
            chosen = find_pexels_video(plan["search_query"], pexels_key)
        except requests.RequestException as exc:
            print(f"Pexels fallback search failed: {exc}")
    if not chosen:
        raise SystemExit("No video found. Add PIXABAY_API_KEY (recommended) or an existing PEXELS_API_KEY GitHub Secret.")

    raw = OUT / "source.mp4"
    download(chosen["download_url"], raw)
    asyncio.run(make_voice(plan["narration_hi"]))
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(VOICE)], text=True
    )
    duration = float(probe.strip())
    make_srt(plan["narration_hi"], duration)
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          "subtitles=output/captions.srt:force_style='FontName=Noto Sans Devanagari,"
          "FontSize=18,Outline=2,Shadow=1,Alignment=2,MarginV=120'")
    run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(raw), "-i", str(VOICE),
         "-vf", vf, "-t", str(duration), "-r", "30", "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-shortest", str(VIDEO)])
    metadata = {
        "title": plan["title"], "caption": plan["caption"],
        "source_url": chosen["url"], "source_id": chosen["id"],
        "source_provider": chosen["provider"], "creator": chosen["user"],
        "rights_basis": basis, "rights_evidence": evidence,
        "language": "hi", "publishable": False,
    }
    (OUT / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Created {VIDEO}")
    print(f"Source provider: {chosen['provider']} | {chosen['url']}")
    print("Publishing remains disabled; review the license and video before upload.")

if __name__ == "__main__":
    main()
