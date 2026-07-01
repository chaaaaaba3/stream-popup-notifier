from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


PLATFORM_DISPLAY_NAMES = {
    "kick": "Kick",
    "youtube": "YouTube",
    "twitcasting": "TwitCasting",
    "whowatch": "ふわっち",
}


def platform_display_name(platform: str) -> str:
    return PLATFORM_DISPLAY_NAMES.get(platform.lower(), platform or "配信")


@dataclass(slots=True)
class LiveStatus:
    platform: str
    streamer_id: str
    streamer_name: str
    is_live: bool
    live_id: str | None
    title: str
    url: str
    thumbnail_url: str | None
    checked_at: str

    @classmethod
    def offline(
        cls,
        platform: str,
        streamer_id: str,
        streamer_name: str,
        url: str,
    ) -> "LiveStatus":
        return cls(
            platform=platform,
            streamer_id=streamer_id,
            streamer_name=streamer_name,
            is_live=False,
            live_id=None,
            title="",
            url=url,
            thumbnail_url=None,
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ProviderError(Exception):
    """Base error with a safe user-facing message."""

    def __init__(
        self,
        message: str,
        *,
        user_message: str | None = None,
        status_label: str | None = None,
    ) -> None:
        super().__init__(message)
        self.user_message = user_message or message
        self.status_label = status_label or "確認失敗"


class ProviderAuthError(ProviderError):
    """Authentication or authorization failed."""


class ProviderRateLimitError(ProviderError):
    """The platform asked us to slow down."""


class ProviderNetworkError(ProviderError):
    """Network access failed."""


class ProviderAPIError(ProviderError):
    """The remote API returned an unexpected error."""


class StreamProvider(ABC):
    platform: str

    @abstractmethod
    def normalize_identifier(self, value: str) -> str:
        """Return the platform-native streamer identifier."""

    @abstractmethod
    async def check_live(self, streamer: dict[str, Any]) -> LiveStatus:
        """Return the current live status for a streamer."""
