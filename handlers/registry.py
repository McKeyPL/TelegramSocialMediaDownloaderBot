import json
import re
from configparser import ConfigParser

from media_policy import MediaPolicy
from .base import MediaHandler
from .bluesky_handler import BlueskyHandler
from .booru_handler import BooruHandler
from .demoty_handler import DemotyHandler
from .instagram_handler import InstagramHandler
from .mastodon_handler import MastodonHandler
from .ninegag_handler import NineGagHandler
from .peertube_handler import PeerTubeHandler
from .streamable_handler import StreamableHandler
from .tiktok_handler import TikTokHandler
from .twitter_handler import TwitterHandler
from .youtube_handler import YouTubeHandler


class HandlerRegistry:
    def __init__(
        self,
        handlers: list[MediaHandler],
        default_sites: set[str] | None = None,
        private_sites: set[str] | None = None,
        group_sites: dict[int, set[str] | None] | None = None,
    ):
        self._handlers = handlers
        self._default_sites = default_sites
        self._private_sites = private_sites
        self._group_sites = group_sites or {}

    @staticmethod
    def parse_routing(config: ConfigParser):
        known_sites = {
            handler.SITE_NAME for handler in (
                BooruHandler, InstagramHandler, NineGagHandler, TikTokHandler, TwitterHandler,
                DemotyHandler, YouTubeHandler, MastodonHandler, StreamableHandler, BlueskyHandler, PeerTubeHandler,
            )
        }

        def parse_sites(value: str, setting: str) -> set[str] | None:
            if value.strip().upper() == "ALL":
                return None
            try:
                names = json.loads(value)
            except ValueError as exc:
                raise ValueError(f"{setting} must be ALL or a JSON list of known site names.") from exc
            if not isinstance(names, list) or any(
                not isinstance(name, str) or name not in known_sites for name in names
            ):
                raise ValueError(f"{setting} must be ALL or a JSON list of known site names.")
            return set(names)

        default_value = config.get("sites", "enabled", fallback="").strip()
        default_sites = parse_sites(default_value, "[sites] enabled") if default_value else None
        private_value = config.get("sites", "private", fallback="").strip()
        private_sites = parse_sites(private_value, "[sites] private") if private_value else default_sites
        group_sites = {}
        if config.has_section("sites.groups"):
            for group_id, value in config.items("sites.groups"):
                if not re.fullmatch(r"-[1-9][0-9]{0,15}", group_id) or int(group_id) <= -(1 << 52):
                    raise ValueError("[sites.groups] keys must be negative Telegram group IDs.")
                group_sites[int(group_id)] = parse_sites(value, f"[sites.groups] {group_id}")

        scopes = [default_sites, private_sites, *group_sites.values()]
        enabled_sites = None if None in scopes else set().union(*scopes)
        required = ["9gag", "youtube"]
        if enabled_sites is None or InstagramHandler.SITE_NAME in enabled_sites:
            required.append("instagram")
        for section in required:
            if not config.has_section(section):
                raise ValueError(f"Missing [{section}] section.")
        for section, key in (("9gag", "use_selenium"), ("instagram", "enabled"), ("instagram", "do_login"),
                             ("youtube", "enabled"), ("streamable", "enabled"), ("bluesky", "enabled"),
                             ("peertube", "enabled")):
            try:
                config.getboolean(section, key, fallback=None)
            except ValueError:
                raise ValueError(f"[{section}] {key} must be a boolean.") from None
        return default_sites, private_sites, group_sites, enabled_sites

    @classmethod
    def create_from_config(cls, config: ConfigParser, *, media_policy: MediaPolicy | None = None, routing=None):
        policy = media_policy or MediaPolicy.from_config(config)
        default_sites, private_sites, group_sites, enabled_sites = routing or cls.parse_routing(config)

        handlers = [
            BooruHandler(),
            InstagramHandler.create_from_config(config['instagram'])
            if enabled_sites is None or InstagramHandler.SITE_NAME in enabled_sites
            else InstagramHandler(None, enabled=False),
            NineGagHandler(
                use_selenium=config['9gag'].getboolean('use_selenium')),
            TikTokHandler(),
            TwitterHandler(),
            DemotyHandler(),
            YouTubeHandler(enabled=config['youtube'].getboolean('enabled'), policy=policy),
            MastodonHandler(),
            StreamableHandler(enabled=config.getboolean("streamable", "enabled", fallback=False), policy=policy),
            BlueskyHandler(
                enabled=config.getboolean("bluesky", "enabled", fallback=False),
                username=config.get("bluesky", "username", fallback=""),
                app_password=config.get("bluesky", "app_password", fallback=""),
                policy=policy,
            ),
            PeerTubeHandler(enabled=config.getboolean("peertube", "enabled", fallback=True), policy=policy),
        ]
        if enabled_sites is not None:
            for handler in handlers:
                if handler.SITE_NAME not in enabled_sites:
                    handler.enabled = False
        return cls(handlers, default_sites, private_sites, group_sites)

    def site_allowed_in_chat(self, site: str, chat_id: int, chat_type: str) -> bool:
        sites = self._default_sites
        if chat_type == "private":
            sites = self._private_sites
        elif chat_type in ("group", "supergroup"):
            sites = self._group_sites.get(chat_id, sites)
        return sites is None or site in sites

    def get_all_handlers(self) -> list[MediaHandler]:
        return self._handlers

    def get_active_handlers(self) -> list[MediaHandler]:
        return [handler for handler in self._handlers if handler.enabled]

    def get_handler(self, site_name: str) -> MediaHandler:
        for handler in self._handlers:
            if handler.SITE_NAME == site_name:
                return handler

        raise ValueError("No handler found for site: " + site_name)

    def get_active_combined_regex(self) -> str:
        active_patterns = [
            handler.URL_REGEX for handler in self.get_active_handlers()]
        if not active_patterns:
            return r"(?!)"

        return "|".join("(?:" + pattern + ")" for pattern in active_patterns)
