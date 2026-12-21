# Facebook + YouTube source workflow

## Discovery
- YouTube: uses the official YouTube Data API to search Hindi video metadata (title, channel, date, URL). It does not download video files.
- Facebook: reads video metadata from the Page connected by the owner using the configured Page ID and Page Access Token. It is not a global Facebook video search tool.
- The discovered list is saved as `output/platform_candidates.json`.

## Media intake
YouTube and Facebook do not grant reuse rights merely because a video is public. Do not rip or download third-party videos. To crop/edit a source, place a media file that you own or are explicitly licensed/authorized to reuse at `assets/incoming/source.mp4` and provide `assets/incoming/source_manifest.json` based on the example manifest.

The manifest must confirm permission for editing and Facebook republication. The pipeline must block media without this evidence.

## GitHub Actions secrets
- `YOUTUBE_API_KEY`: YouTube Data API key for metadata discovery.
- `META_PAGE_ID`: ID of the Facebook Page you manage.
- `META_PAGE_ACCESS_TOKEN`: valid Page token with the permissions required by the Graph API endpoint.

Never commit secrets or expose them in screenshots/logs.

## Important limits
- Facebook endpoint access depends on the app, Page role, token, API version and granted permissions. It reads only the connected Page's video list.
- No automatic global Facebook search is claimed.
- This discovery workflow does not publish content.
