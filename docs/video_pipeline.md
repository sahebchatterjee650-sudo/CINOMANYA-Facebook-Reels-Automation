# Video production pipeline

1. Add a content plan with Hindi narration and an explicit rights basis/evidence.
2. The builder searches Pexels for portrait MP4 footage, downloads it, generates Hindi TTS and subtitles, then center-crops to 1080x1920.
3. GitHub Actions runs FFmpeg/ffprobe and stores the preview as an artifact.
4. Facebook publishing is deliberately not included in this first build workflow.

## Required secret
- `PEXELS_API_KEY`: required for Pexels search. Pexels API access is subject to its current key issuance and usage rules.

## Rights gate
Only `owned`, `licensed`, `written_permission`, or `verified_public_domain` are accepted. The evidence field must identify the actual license/permission. A trend headline or public video URL is not a license.

## Cost
Pexels API is free under its terms and default rate limits. GitHub Actions usage is subject to account quotas. Edge TTS is used for Hindi narration; no paid AI video generator is invoked.
