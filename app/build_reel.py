"""Build a vertical Hindi Reel from a licensed Pexels video and an approved Hindi content plan."""
from __future__ import annotations
import asyncio, json, os, re, subprocess, sys
from pathlib import Path
import requests
import edge_tts

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "content_plan.json"
OUT = ROOT / "output"
VIDEO = OUT / "cinomanya_reel.mp4"
VOICE = OUT / "voice.mp3"
SRT = OUT / "captions.srt"
ALLOWED = {"owned", "licensed", "written_permission", "verified_public_domain"}

def run(cmd):
    subprocess.run(cmd, check=True)

def split_caption(text, max_chars=34):
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current); current = word
        else:
            current = candidate
    if current: lines.append(current)
    return lines

def make_srt(text, duration):
    parts = split_caption(text)
    if not parts: raise ValueError("Hindi narration is empty")
    segment = max(2.5, duration / len(parts))
    def stamp(seconds):
        ms = int(seconds * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    rows = []
    for i, line in enumerate(parts):
        start, end = i * segment, min(duration, (i + 1) * segment)
        rows += [str(i+1), f"{stamp(start)} --> {stamp(end)}", line, ""]
    SRT.write_text("\n".join(rows), encoding="utf-8")

async def make_voice(text):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="+0%", volume="+0%")
    await communicate.save(str(VOICE))

def main():
    key = os.getenv("PEXELS_API_KEY")
    if not key: raise SystemExit("Missing PEXELS_API_KEY GitHub Secret.")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    basis = plan.get("rights_basis")
    evidence = plan.get("rights_evidence", "").strip()
    if basis not in ALLOWED or not evidence or "Replace with" in evidence:
        raise SystemExit("BLOCKED: add a valid rights_basis and specific rights_evidence to content_plan.json.")
    if not plan.get("narration_hi", "").strip():
        raise SystemExit("BLOCKED: Hindi narration is required.")
    OUT.mkdir(exist_ok=True)
    response = requests.get(
        "https://api.pexels.com/v1/videos/search",
        headers={"Authorization": key},
        params={"query": plan["search_query"], "orientation": "portrait", "size": "medium", "per_page": 10},
        timeout=30,
    )
    response.raise_for_status()
    videos = response.json().get("videos", [])
    if not videos: raise SystemExit("No matching Pexels portrait videos found.")
    chosen = next((v for v in videos if v.get("video_files")), None)
    if not chosen: raise SystemExit("Pexels returned no downloadable video file.")
    files = sorted(chosen["video_files"], key=lambda x: (x.get("width", 0) * x.get("height", 0)), reverse=True)
    source = next((x for x in files if x.get("file_type") == "video/mp4" and x.get("link")), None)
    if not source: raise SystemExit("No MP4 source available.")
    raw = OUT / "source.mp4"
    with requests.get(source["link"], stream=True, timeout=60) as stream:
        stream.raise_for_status()
        with raw.open("wb") as target:
            for chunk in stream.iter_content(1024 * 1024):
                if chunk: target.write(chunk)
    asyncio.run(make_voice(plan["narration_hi"]))
    probe = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(VOICE)], text=True)
    duration = float(probe.strip())
    make_srt(plan["narration_hi"], duration)
    # Center crop to 9:16, add readable Hindi subtitles, and match the narration duration.
    vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles=captions.srt:force_style='FontName=Noto Sans Devanagari,FontSize=18,Outline=2,Shadow=1,Alignment=2,MarginV=120'"
    run(["ffmpeg","-y","-stream_loop","-1","-i",str(raw),"-i",str(VOICE),"-vf",vf,"-t",str(duration),"-r","30","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest",str(VIDEO)])
    metadata = {
        "title": plan["title"], "caption": plan["caption"],
        "source_url": chosen.get("url"), "pexels_video_id": chosen.get("id"),
        "photographer": chosen.get("user", {}).get("name"),
        "source_credit": plan.get("source_credit", "Pexels"),
        "rights_basis": basis, "rights_evidence": evidence,
        "language": "hi", "publishable": False
    }
    (OUT / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Created {VIDEO}")
    print(f"Source: {chosen.get('url')}")
    print("Publishing remains disabled until a separate approval and Meta credential check.")

if __name__ == "__main__":
    main()
