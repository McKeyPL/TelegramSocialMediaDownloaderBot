# Changelog

## v1.2.0

### Added

- Extract the first video frame with FFmpeg and attach it as the Telegram video cover. Covers work for individual videos and for each video in an album, across all supported sources and both Bot API modes. The original video is sent without re-encoding for cover generation.
- For animations, send the first frame as a thumbnail when available. Telegram may generate its own thumbnail.
- Continue sending the video or animation normally if FFmpeg cannot extract a frame, exceeds the 10-second limit, or produces an oversized image. One missing cover does not affect the rest of an album.

### Fixed

- Retry the 9GAG page over the existing verified HTTPS transport after Firefox WebDriver failures. This covers navigation and local WebDriver read timeouts as well as failures to start or use BiDi. Firefox requests still use the existing destination checks, and HTTPS certificate verification stays enabled.

### Changed

- Require pyTelegramBotAPI 4.38.0 or later for cover attachments. FFmpeg remains a host prerequisite for standalone installs and is included in the Docker image.
- Update the default Compose image to v1.2.0. No new configuration is needed.

[Full comparison with v1.1.0](https://github.com/McKeyPL/TelegramSocialMediaDownloaderBot/compare/v1.1.0...v1.2.0)

## v1.1.0 — 2026-12-22

### Added

- Download public PeerTube videos from any public instance without a domain allowlist. Recognize watch and embed links, retain the title, author and author ID, video ID and source link, and apply the shared format and media limits. Complete MP4 files from the HLS API are supported, including fragmented files.
- Send X images with a height-to-width ratio of 10:1 or greater as documents. Request the original CDN variant and preserve its bytes, filename extension and position in mixed posts. Ordinary images still use Telegram photo uploads.
- Validate Telegram allowlists and site routing with `--check` before starting client sessions. Invalid site names, group override IDs and switches report the affected setting.

### Changed

- Set Python 3.12 as the baseline for CI, Docker, release tooling and launchers. Workers install `yt-dlp[default]` to include the matching EJS package. Docker includes Deno for both supported Linux architectures.
- Create or reuse a repository-local virtual environment. Upgrades keep the previous environment in `.venv.previous` and restore it automatically if setup fails.
- Ship the Windows environment setup helper and this changelog in release packages. Compose now defaults to the v1.1.0 x64 image.

### Upgrading

- Install Python 3.12 and FFmpeg on the host for ZIP and source installations. Install Deno 2.3 or later on PATH for YouTube when your launcher or image does not supply it.
- Add `peertube` to any explicit `[sites]` or `[sites.groups]` list where it should be available. Existing configs that use `ALL` include PeerTube by default. Set `[peertube] enabled = False` to disable it globally.
- Keep your existing runtime directory. Run `run_bot.py --check` against its configuration before starting the new version.

[Full comparison with v1.0.2](https://github.com/McKeyPL/TelegramSocialMediaDownloaderBot/compare/v1.0.2...v1.1.0)
