from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import ParseResult, urlparse

import httpx

from app.core.secrets import SecretStore
from app.platforms.base import (
    LiveStatus,
    ProviderAPIError,
    ProviderAuthError,
    ProviderNetworkError,
    ProviderRateLimitError,
    StreamProvider,
)


@dataclass(slots=True)
class YouTubeChannelResolution:
    channel_id: str
    title: str | None = None
    warning: str | None = None


class YouTubeProvider(StreamProvider):
    platform = "youtube"

    def __init__(
        self,
        config: dict[str, Any],
        secrets: SecretStore,
        logger: logging.Logger,
    ) -> None:
        self.config = config
        self.secrets = secrets
        self.logger = logger

    def normalize_identifier(self, value: str) -> str:
        raw = value.strip()
        if not raw:
            raise ValueError("YouTubeチャンネルIDを入力してください。")

        channel_id = self._extract_channel_id(raw)
        if channel_id:
            return self._validate_channel_id(channel_id)

        if self._extract_handle(raw):
            raise ValueError(
                "YouTubeハンドルURLの登録にはYouTube APIキーの保存が必要です。設定画面で保存してください。"
            )

        raise ValueError("YouTubeチャンネルID、/channel/ID のURL、または @handle のURLで登録してください。")

    async def resolve_identifier(self, value: str) -> str:
        return (await self.resolve_channel(value)).channel_id

    async def resolve_channel(self, value: str) -> YouTubeChannelResolution:
        raw = value.strip()
        if not raw:
            raise ValueError("YouTubeチャンネルID、または @handle のURLを入力してください。")

        channel_id = self._extract_channel_id(raw)
        if channel_id:
            channel_id = self._validate_channel_id(channel_id)
            return await self._resolve_channel_id_with_optional_title(channel_id)

        handle = self._extract_handle(raw)
        if handle:
            return await self._resolve_handle_to_channel(handle)

        raise ValueError("YouTubeチャンネルID、/channel/ID のURL、または @handle のURLで登録してください。")

    async def check_live(self, streamer: dict[str, Any]) -> LiveStatus:
        try:
            channel_id = self.normalize_identifier(
                streamer.get("channel_id") or streamer.get("streamer_id") or streamer.get("slug") or ""
            )
        except ValueError as exc:
            raise ProviderAPIError(
                f"YouTube channel id is invalid: {exc}",
                user_message=str(exc),
                status_label="ID確認",
            ) from exc
        display_name = streamer.get("display_name") or channel_id
        api_key = self._get_api_key()

        search_payload = await self._request_json(
            "GET",
            f"{self._api_base_url}/search",
            params={
                "part": "snippet",
                "type": "video",
                "eventType": "live",
                "channelId": channel_id,
                "maxResults": "1",
                "key": api_key,
            },
        )
        item = self._first_item(search_payload)
        if not item:
            return LiveStatus.offline(
                "youtube",
                channel_id,
                display_name,
                f"https://www.youtube.com/channel/{channel_id}/live",
            )

        video_id = str(item.get("id", {}).get("videoId") or "")
        if not video_id:
            raise ProviderAPIError(
                "YouTube search result did not include a videoId",
                user_message="YouTube APIの応答形式が想定と異なります。",
            )

        details = await self._video_details(video_id, api_key)
        snippet = details.get("snippet", {}) if isinstance(details.get("snippet"), dict) else {}
        title = str(snippet.get("title") or item.get("snippet", {}).get("title") or "配信中")
        channel_title = str(snippet.get("channelTitle") or display_name)
        thumbnail_url = self._thumbnail_url(snippet) or self._thumbnail_url(item.get("snippet", {}))
        streamer_name = display_name if display_name and display_name != channel_id else channel_title

        return LiveStatus(
            platform="youtube",
            streamer_id=channel_id,
            streamer_name=streamer_name,
            is_live=True,
            live_id=video_id,
            title=title,
            url=f"https://www.youtube.com/watch?v={video_id}",
            thumbnail_url=thumbnail_url,
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    async def test_connection(self) -> None:
        api_key = self._get_api_key()
        await self._request_json(
            "GET",
            f"{self._api_base_url}/channels",
            params={
                "part": "id",
                "id": "UC_x5XG1OV2P6uZZ5FSM9Ttw",
                "key": api_key,
            },
        )

    async def _resolve_channel_id_with_optional_title(
        self,
        channel_id: str,
    ) -> YouTubeChannelResolution:
        try:
            api_key = self._get_api_key()
        except ProviderAuthError:
            return YouTubeChannelResolution(
                channel_id=channel_id,
                warning="YouTube APIキーが未保存のため、表示名はチャンネルIDで保存しました。",
            )

        try:
            item = await self._channel_details_by_id(channel_id, api_key)
        except ProviderNetworkError as exc:
            self.logger.warning(
                "YouTubeチャンネル名の取得に失敗しました channel_id=%s error=%s",
                channel_id,
                exc,
            )
            return YouTubeChannelResolution(channel_id=channel_id, warning=exc.user_message)
        except ProviderRateLimitError as exc:
            self.logger.warning(
                "YouTubeチャンネル名の取得でクォータ制限を受けました channel_id=%s error=%s",
                channel_id,
                exc,
            )
            return YouTubeChannelResolution(channel_id=channel_id, warning=exc.user_message)
        except ProviderAuthError as exc:
            self.logger.warning(
                "YouTubeチャンネル名の取得で認証エラーが発生しました channel_id=%s error=%s",
                channel_id,
                exc,
            )
            return YouTubeChannelResolution(channel_id=channel_id, warning=exc.user_message)

        if not item:
            raise ValueError("YouTubeチャンネルが見つかりませんでした。チャンネルIDを確認してください。")
        return self._channel_resolution_from_item(item)

    async def _resolve_handle_to_channel(self, handle: str) -> YouTubeChannelResolution:
        api_key = self._get_api_key()
        payload = await self._request_json(
            "GET",
            f"{self._api_base_url}/channels",
            params={
                "part": "id,snippet",
                "forHandle": handle.lstrip("@"),
                "key": api_key,
            },
        )
        item = self._first_item(payload)
        if not item:
            raise ProviderAPIError(
                f"YouTube handle was not found handle={handle}",
                user_message="YouTubeハンドルからチャンネルを見つけられませんでした。URLを確認してください。",
            )
        return self._channel_resolution_from_item(item)

    async def _channel_details_by_id(
        self,
        channel_id: str,
        api_key: str,
    ) -> dict[str, Any] | None:
        payload = await self._request_json(
            "GET",
            f"{self._api_base_url}/channels",
            params={
                "part": "id,snippet",
                "id": channel_id,
                "key": api_key,
            },
        )
        return self._first_item(payload)

    def _channel_resolution_from_item(self, item: dict[str, Any]) -> YouTubeChannelResolution:
        channel_id = self._validate_channel_id(str(item.get("id") or ""))
        snippet = item.get("snippet", {}) if isinstance(item.get("snippet"), dict) else {}
        title = str(snippet.get("title") or "").strip() or None
        return YouTubeChannelResolution(channel_id=channel_id, title=title)

    def _extract_channel_id(self, raw: str) -> str | None:
        value = raw.strip()
        if re.fullmatch(r"UC[a-zA-Z0-9_-]{20,30}", value):
            return value

        parsed_url = self._parse_possible_youtube_url(value)
        if not parsed_url:
            parts = [part for part in value.split("/") if part]
            if len(parts) >= 2 and parts[0].lower() == "channel":
                return parts[1]
            return None

        parts = [part for part in parsed_url.path.split("/") if part]
        if len(parts) >= 2 and parts[0].lower() == "channel":
            return parts[1]
        return None

    def _extract_handle(self, raw: str) -> str | None:
        value = raw.strip()
        if not value:
            return None

        parsed_url = self._parse_possible_youtube_url(value)
        if parsed_url:
            parts = [part for part in parsed_url.path.split("/") if part]
            value = parts[0] if parts else ""

        if len(value) > 1 and value.startswith("@") and not re.search(r"\s|/|\\", value):
            return value
        return None

    def _parse_possible_youtube_url(self, value: str) -> ParseResult | None:
        url_value = value
        if "://" not in url_value and re.match(
            r"^(?:www\.|m\.)?youtube\.com/", url_value, re.IGNORECASE
        ):
            url_value = f"https://{url_value}"
        if "://" not in url_value:
            return None
        parsed = urlparse(url_value)
        host = parsed.netloc.lower()
        if host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
            return parsed
        return None

    def _validate_channel_id(self, channel_id: str) -> str:
        value = channel_id.strip()
        if not re.fullmatch(r"UC[a-zA-Z0-9_-]{20,30}", value):
            raise ValueError("YouTubeチャンネルIDの形式を確認してください。")
        return value

    @property
    def _api_base_url(self) -> str:
        return str(self.config.get("api_base_url", "https://www.googleapis.com/youtube/v3")).rstrip("/")

    def _get_api_key(self) -> str:
        api_key = self.secrets.get(str(self.config.get("api_key_key", "youtube_api_key")))
        if not api_key:
            raise ProviderAuthError(
                "YouTube API key is missing",
                user_message="YouTube APIキーが未保存です。設定画面で保存してください。",
                status_label="APIキー未設定",
            )
        return api_key

    async def _video_details(self, video_id: str, api_key: str) -> dict[str, Any]:
        payload = await self._request_json(
            "GET",
            f"{self._api_base_url}/videos",
            params={
                "part": "snippet,liveStreamingDetails",
                "id": video_id,
                "key": api_key,
            },
        )
        item = self._first_item(payload)
        if not item:
            raise ProviderAPIError(
                f"YouTube video details not found video_id={video_id}",
                user_message="YouTube配信情報の取得に失敗しました。",
            )
        return item

    async def _request_json(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str],
    ) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.request(method, url, params=params)
        except httpx.TimeoutException as exc:
            raise ProviderNetworkError(
                "YouTube API request timed out",
                user_message="YouTube APIへの接続がタイムアウトしました。",
                status_label="通信エラー",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderNetworkError(
                "YouTube API request failed",
                user_message="YouTube APIへ接続できませんでした。ネットワークを確認してください。",
                status_label="通信エラー",
            ) from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderAPIError(
                "YouTube API returned invalid JSON",
                user_message="YouTube APIの応答形式が想定と異なります。",
            ) from exc

        if not isinstance(payload, dict):
            raise ProviderAPIError(
                "YouTube API returned a non-object payload",
                user_message="YouTube APIの応答形式が想定と異なります。",
            )

        if response.status_code >= 400:
            self._raise_for_api_error(response.status_code, payload)
        return payload

    def _raise_for_api_error(self, status_code: int, payload: dict[str, Any]) -> None:
        error = payload.get("error", {}) if isinstance(payload.get("error"), dict) else {}
        message = str(error.get("message") or f"HTTP {status_code}")
        reason = self._error_reason(error)
        detail = f"YouTube API error HTTP {status_code} reason={reason} message={message}"

        if reason in {"keyInvalid", "authError"} or self._message_mentions(
            message, ["api key not valid", "invalid api key", "key not valid"]
        ):
            raise ProviderAuthError(
                detail,
                user_message="YouTube APIキーが正しくない可能性があります。",
                status_label="APIキー確認",
            )
        if reason == "accessNotConfigured" or self._message_mentions(
            message,
            [
                "has not been used",
                "is disabled",
                "access not configured",
                "api has not been used",
            ],
        ):
            raise ProviderAuthError(
                detail,
                user_message="YouTube Data API v3が有効でない可能性があります。",
                status_label="API未有効",
            )
        if reason in {"invalidChannelId", "invalidParameter", "badRequest"}:
            raise ProviderAPIError(
                detail,
                user_message="YouTubeチャンネルIDを確認してください。",
                status_label="ID確認",
            )
        if status_code in {400, 401} and reason in {"required"}:
            raise ProviderAuthError(
                detail,
                user_message="YouTube APIキーの設定を確認してください。",
                status_label="APIキー確認",
            )
        if status_code in {403, 429} and reason in {
            "quotaExceeded",
            "dailyLimitExceeded",
            "dailyLimitExceededUnreg",
            "rateLimitExceeded",
            "userRateLimitExceeded",
        }:
            raise ProviderRateLimitError(
                detail,
                user_message="YouTube APIのクォータ上限に達しました。",
                status_label="クォータ超過",
            )
        if status_code in {401, 403}:
            raise ProviderAuthError(
                detail,
                user_message="YouTube APIキーの設定を確認してください。",
                status_label="APIキー確認",
            )
        if status_code >= 500:
            raise ProviderAPIError(
                detail,
                user_message="YouTube API側で一時的なエラーが発生しています。",
                status_label="APIエラー",
            )
        raise ProviderAPIError(
            detail,
            user_message="YouTube APIでエラーが発生しました。設定を確認してください。",
            status_label="APIエラー",
        )

    def _error_reason(self, error: dict[str, Any]) -> str:
        errors = error.get("errors")
        if isinstance(errors, list) and errors and isinstance(errors[0], dict):
            return str(errors[0].get("reason") or "")
        return str(error.get("status") or "")

    def _message_mentions(self, message: str, needles: list[str]) -> bool:
        lowered = message.lower()
        return any(needle in lowered for needle in needles)

    def _first_item(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        items = payload.get("items")
        if isinstance(items, list) and items and isinstance(items[0], dict):
            return items[0]
        return None

    def _thumbnail_url(self, snippet: Any) -> str | None:
        if not isinstance(snippet, dict):
            return None
        thumbnails = snippet.get("thumbnails")
        if not isinstance(thumbnails, dict):
            return None
        for key in ("maxres", "standard", "high", "medium", "default"):
            item = thumbnails.get(key)
            if isinstance(item, dict) and item.get("url"):
                return str(item["url"])
        return None
