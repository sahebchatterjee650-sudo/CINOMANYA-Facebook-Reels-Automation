# Video production pipeline

The build workflow uses **Pixabay first** for stock video. If no Pixabay clip is found, it can optionally use an existing Pexels key as a fallback. New Pexels API key issuance is currently paused, so this project does not depend on Pexels.

## Add the free Pixabay API key
1. Sign in to Pixabay and open its official API documentation: https://pixabay.com/api/docs/
2. Find the API key under the Search Videos section.
3. In GitHub, open Settings → Secrets and variables → Actions → New repository secret.
4. Name the secret exactly `PIXABAY_API_KEY` and paste the key as its value.
5. Never put the key in source files, commits, or screenshots.

Optional: if you already have a working Pexels API key, add it as `PEXELS_API_KEY`; it is only a fallback.

## Build steps
1. Add a Hindi content plan with narration, title, caption, and an accurate rights basis/evidence.
2. The builder searches Pixabay, downloads one selected MP4, generates Hindi TTS and subtitles, then crops to 1080×1920.
3. GitHub Actions checks the output using FFmpeg/ffprobe and stores a preview as an artifact.
4. Facebook publishing is deliberately not included in this workflow.

## Rights gate
Allowed values: `owned`, `licensed`, `written_permission`, `verified_public_domain`, `pixabay_content_license`, `pexels_license`.
The evidence must accurately describe the applicable asset license/permission and the asset page must be reviewed for restrictions. A trend headline or public video URL is not a license. Pixabay's API terms require caching search results for 24 hours and prohibit systematic mass downloads; this workflow makes only a single query per manual build and does not run a high-frequency scraping loop.

## Cost and limits
Pixabay offers an API with a default 100 requests per 60 seconds. Its terms require 24-hour caching and prohibit systematic mass downloads. GitHub Actions usage is subject to account quotas. Hindi narration uses Edge TTS; no paid AI video generation is invoked.
