from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import ParseResult, unquote, urlparse

import httpx

from app.platforms.base import (
    LiveStatus,
    ProviderAPIError,
    ProviderNetworkError,
    ProviderRateLimitError,
    StreamProvider,
)


class WhowatchProvider(StreamProvider):
    """Experimental Whowatch provider using public, unauthenticated web data."""

    platform = "whowatch"
    _MIN_REQUEST_INTERVAL_SECONDS = 300

    def __init__(self, config: dict[str, Any], logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger
        self._last_profile_request_at: dict[str, datetime] = {}
        self._cached_profile_statuses: dict[str, LiveStatus] = {}

    def normalize_identifier(self, value: str) -> str:
        raw = value.strip()
        if not raw:
            raise ValueError("ふわっちURLまたはユーザーIDを入力してください。")

        parsed = self._parse_possible_whowatch_url(raw)
        if parsed:
            parts = [unquote(part) for part in parsed.path.split("/") if part]
            if len(parts) >= 2 and parts[0].lower() == "profile":
                return self._validate_user_path(parts[1])
            if parts and parts[0].lower() not in {"viewer", "search", "lives"}:
                return self._validate_user_path(parts[0])

        return self._validate_user_path(raw)

    async def check_live(self, streamer: dict[str, Any]) -> LiveStatus:
        try:
            user_path = self.normalize_identifier(
                streamer.get("user_path")
                or streamer.get("streamer_id")
                or streamer.get("screen_id")
                or streamer.get("slug")
                or ""
            )
        except ValueError as exc:
            raise ProviderAPIError(
                f"Whowatch user path is invalid: {exc}",
                user_message=str(exc),
                status_label="ID確認",
            ) from exc

        cached = self._cached_status_if_too_soon(user_path)
        if cached:
            return cached

        profile = await self._request_json("GET", f"users/{user_path}/profile")
        user_name = str(profile.get("name") or streamer.get("display_name") or user_path)
        live = profile.get("live")
        if not isinstance(live, dict) or not live.get("id"):
            status = LiveStatus.offline(
                self.platform,
                user_path,
                user_name,
                f"https://whowatch.tv/profile/{user_path}",
            )
            self._remember_profile_status(user_path, status)
            return status

        live_id = str(live["id"])
        details = await self._request_json("GET", f"lives/{live_id}")
        live_detail = details.get("live") if isinstance(details.get("live"), dict) else {}
        live_user = live_detail.get("user") if isinstance(live_detail.get("user"), dict) else {}
        streamer_name = str(live_user.get("name") or user_name)
        title = str(live_detail.get("title") or live.get("title") or "配信中")
        thumbnail_url = (
            self._first_text(
                live_detail,
                "thumbnail_url",
                "latest_thumbnail_url",
                "substitute_image_url",
                "live_finished_image_url",
            )
            or self._first_text(profile, "icon_url", "background_url")
        )

        status = LiveStatus(
            platform=self.platform,
            streamer_id=user_path,
            streamer_name=streamer_name,
            is_live=True,
            live_id=live_id,
            title=title,
            url=f"https://whowatch.tv/viewer/{live_id}",
            thumbnail_url=thumbnail_url,
            checked_at=datetime.now(timezone.utc).isoformat(),
        )
        self._remember_profile_status(user_path, status)
        return status

    def _cached_status_if_too_soon(self, user_path: str) -> LiveStatus | None:
        cached = self._cached_profile_statuses.get(user_path)
        last_requested_at = self._last_profile_request_at.get(user_path)
        if not cached or not last_requested_at:
            return None
        elapsed = datetime.now(timezone.utc) - last_requested_at
        if elapsed < timedelta(seconds=self._min_request_interval_seconds):
            self.logger.info(
                "ふわっち公開情報への短時間連続アクセスを抑制しました user_path=%s elapsed_seconds=%s",
                user_path,
                int(elapsed.total_seconds()),
            )
            return cached
        return None

    def _remember_profile_status(self, user_path: str, status: LiveStatus) -> None:
        self._last_profile_request_at[user_path] = datetime.now(timezone.utc)
        self._cached_profile_statuses[user_path] = status

    @property
    def _min_request_interval_seconds(self) -> int:
        try:
            configured = int(self.config.get("min_request_interval_seconds", 300))
        except (TypeError, ValueError):
            configured = self._MIN_REQUEST_INTERVAL_SECONDS
        return max(self._MIN_REQUEST_INTERVAL_SECONDS, configured)

    @property
    def _api_base_url(self) -> str:
        return str(self.config.get("api_base_url", "https://api.whowatch.tv")).rstrip("/")

    async def _request_json(self, method: str, path: str) -> dict[str, Any]:
        url = f"{self._api_base_url}/{path.lstrip('/')}"
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://whowatch.tv",
            "Referer": "https://whowatch.tv/",
        }
        try:
            async with httpx.AsyncClient(timeout=20, headers=headers) as client:
                response = await client.request(method, url)
        except httpx.TimeoutException as exc:
            raise ProviderNetworkError(
                "Whowatch request timed out",
                user_message="ふわっちへの接続がタイムアウトしました。",
                status_label="通信エラー",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderNetworkError(
                "Whowatch request failed",
                user_message="ふわっちへ接続できませんでした。ネットワークを確認してください。",
                status_label="通信エラー",
            ) from exc

        if response.status_code == 429:
            raise ProviderRateLimitError(
                "Whowatch returned HTTP 429",
                user_message="ふわっち側の制限を受けました。少し時間をおいてください。",
                status_label="制限中",
            )
        if response.status_code == 404:
            raise ProviderAPIError(
                "Whowatch resource was not found",
                user_message="ふわっち配信者が見つかりませんでした。URLまたはIDを確認してください。",
                status_label="ID確認",
            )
        if response.status_code >= 400:
            raise ProviderAPIError(
                f"Whowatch returned HTTP {response.status_code}",
                user_message="ふわっちの情報取得に失敗しました。",
                status_label="取得失敗",
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderAPIError(
                "Whowatch returned invalid JSON",
                user_message="ふわっちの応答形式が想定と異なります。",
                status_label="取得失敗",
            ) from exc
        if not isinstance(payload, dict):
            raise ProviderAPIError(
                "Whowatch returned a non-object payload",
                user_message="ふわっちの応答形式が想定と異なります。",
                status_label="取得失敗",
            )
        return payload

    def _parse_possible_whowatch_url(self, value: str) -> ParseResult | None:
        url_value = value.strip()
        if "://" not in url_value and re.match(
            r"^(?:www\.)?whowatch\.tv/", url_value, re.IGNORECASE
        ):
            url_value = f"https://{url_value}"
        if "://" not in url_value:
            return None
        parsed = urlparse(url_value)
        if parsed.netloc.lower() in {"whowatch.tv", "www.whowatch.tv"}:
            return parsed
        return None

    def _validate_user_path(self, value: str) -> str:
        user_path = value.strip()
        if not re.fullmatch(r"(?:w|t):[A-Za-z0-9_:-]{1,64}", user_path):
            if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", user_path):
                return f"w:{user_path}"
            raise ValueError("ふわっちのユーザーID形式を確認してください。")
        return user_path

    def _first_text(self, data: dict[str, Any], *keys: str) -> str | None:
        for key in keys:
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None
