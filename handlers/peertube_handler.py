import json
import re
from urllib.parse import urljoin

import ffmpeg
import urllib3
from yt_dlp.utils import YoutubeDLError

import yt_dlp_wrapper
from outbound_http import OutboundRequestError, open_public_url, parse_web_url

from .base import PostData
from .youtube_handler import YouTubeHandler


class PeerTubeHandler(YouTubeHandler):
    SITE_NAME = "peertube"
    VIDEO_ID = r"(?:[a-zA-Z0-9]{22}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})"
    VIDEO_PATH = rf"/(?:w|videos/watch|videos/embed)/({VIDEO_ID})"
    URL_REGEX = rf"https?://[^/\s]+{VIDEO_PATH}/?(?:[?#]\S*)?(?:\s|$)"
    MAX_METADATA = 2 * 1024 * 1024

    def normalize_url(self, link):
        return link

    def handle(self, link):
        error = PostData(self.SITE_NAME, "error")
        try:
            parts = parse_web_url(link)
            match = re.fullmatch(self.VIDEO_PATH + "/?", parts.path)
            if not match:
                return None
            source = parts._replace(query="", fragment="").geturl()
            api_url = urljoin(source, "/api/v1/videos/" + match[1])
            with open_public_url(api_url, timeout=(5, 10)) as response:
                raw = response.read(self.MAX_METADATA + 1)
            if len(raw) > self.MAX_METADATA:
                return error
            video = json.loads(raw)
            if (video["privacy"]["id"] != 1 or video.get("isLive")
                    or match[1] not in {video["uuid"], video.get("shortUUID")}):
                return error

            max_size = self.policy.download_limit(self.MAX_FILESIZE)
            max_duration = self.policy.duration_limit(self.MAX_DURATION_SECONDS)
            duration = video["duration"]
            if type(duration) is not int or duration < 0 or (max_duration is not None and duration > max_duration):
                return error
            formats = self._formats(video)
            if not formats:
                return error
            selected = yt_dlp_wrapper.select_http_formats(formats)
            if not self.policy.local and sum(f.get("filesize") or 0 for f in selected) > max_size:
                return error
            account = video["account"]
            author = account.get("displayName") or account["name"]
            filename = yt_dlp_wrapper.download_mp4_formats(selected, policy=self.policy, max_filesize=max_size)
            return PostData(
                self.SITE_NAME, "media", post_id=video["uuid"], url=source,
                author=f"{author} (ID: {account.get('id', 'Unknown')})", text=video["name"],
                media=[[filename, "video_file"]],
            )
        except (ValueError, KeyError, TypeError, AttributeError, OSError, urllib3.exceptions.HTTPError,
                YoutubeDLError, ffmpeg.Error) as exc:
            print(f"Could not process PeerTube video ({type(exc).__name__}).")
            return error

    @staticmethod
    def _formats(video):
        files = list(video.get("files") or ())
        for playlist in video.get("streamingPlaylists") or ():
            files.extend(playlist.get("files") or ())
        formats = []
        for file in files:
            url = file.get("fileUrl")
            try:
                parts = parse_web_url(url)
            except OutboundRequestError:
                continue
            # shortcut: use complete MP4 files, including fragmented files exposed by the HLS API.
            # Add validated playlist downloads if an instance exposes only segment URLs.
            if not parts.path.lower().endswith((".mp4", ".m4a")):
                continue
            height = file.get("height") or file["resolution"]["id"]
            width = file.get("width") or round(height * (video.get("aspectRatio") or 16 / 9))
            formats.append({
                "url": url, "format_id": str(file["id"]), "width": width, "height": height,
                "filesize": file.get("size"),
                "vcodec": "none" if not file.get("hasVideo", height > 0) else "avc1",
                "acodec": "none" if file.get("hasAudio") is False else "aac",
            })
        return formats
