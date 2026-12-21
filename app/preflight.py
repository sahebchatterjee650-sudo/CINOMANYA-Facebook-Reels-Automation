"""Safe configuration validation. This module never publishes content."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "config" / "content_policy.json"


def main() -> int:
    if not POLICY.is_file():
        print("FAIL: config/content_policy.json is missing")
        return 1

    try:
        data = json.loads(POLICY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read policy: {exc}")
        return 1

    checks = {
        "language": "hi",
        "platform": "facebook_reels",
        "publishing_enabled": False,
        "require_rights_manifest": True,
        "require_original_value": True,
        "allow_unlicensed_third_party_media": False,
    }
    failures = [
        f"{key}: expected {expected!r}, got {data.get(key)!r}"
        for key, expected in checks.items()
        if data.get(key) != expected
    ]
    if failures:
        print("Preflight failed:")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("Cinomanya preflight passed.")
    print("Language: Hindi only")
    print(f"Daily target: {data.get('target_daily_reels', 'not set')} Reels")
    print("Publishing: DISABLED")
    print("Unlicensed third-party media: BLOCKED")
    print("No Facebook upload was attempted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
