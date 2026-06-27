from __future__ import annotations

from typing import Any

from app.platforms.base import LiveStatus, StreamProvider


class TwitCastingProvider(StreamProvider):
    platform = "twitcasting"

    def normalize_identifier(self, value: str) -> str:
        return value.strip()

    async def check_live(self, streamer: dict[str, Any]) -> LiveStatus:
        raise NotImplementedError("TwitCasting対応は今後追加予定です。")
