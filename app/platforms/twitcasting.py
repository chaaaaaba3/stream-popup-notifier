from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import unquote, urlparse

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


class TwitCastingProvider(StreamProvider):
    platform = "twitcasting"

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
            raise ValueError("TwitCastingのURLまたはscreen_idを入力してください。")

        if "://" in raw or raw.lower().startswith("twitcasting.tv/"):
            url_value = raw if "://" in raw else f"https://{raw}"
            parsed = urlparse(url_value)
            if parsed.netloc.lower() not in {"twitcasting.tv", "www.twitcasting.tv"}:
                raise ValueError("TwitCastingのURLを入力してください。")
            parts = [part for part in parsed.path.split("/") if part]
            if not parts:
                raise ValueError("TwitCasting URLからscreen_idを読み取れませんでした。")
            raw = parts[0]

        screen_id = unquote(raw).removeprefix("@").strip().strip("/")
        if not re.fullmatch(r"(?:c:)?[A-Za-z0-9_]{1,30}", screen_id):
            raise ValueError(
                "TwitCasting IDは英数字と_、または c:英数字_ の形式で入力してください。"
            )
        return screen_id

    async def check_live(self, streamer: dict[str, Any]) -> LiveStatus:
        try:
            screen_id = self.normalize_identifier(
                streamer.get("screen_id") or streamer.get("streamer_id") or streamer.get("slug") or ""
            )
        except ValueError as exc:
            raise ProviderAPIError(
                f"TwitCasting screen_id is invalid: {exc}",
                user_message=str(exc),
                status_label="ID確認",
            ) from exc

        token = self._get_access_token()
        user_payload = await self._request_json("GET", f"{self._api_base_url}/users/{screen_id}", token)
        user = user_payload.get("user") if isinstance(user_payload.get("user"), dict) else {}
        streamer_id = str(user.get("screen_id") or user.get("id") or screen_id)
        streamer_name = str(streamer.get("display_name") or user.get("name") or streamer_id)
        watch_url = f"https://twitcasting.tv/{streamer_id}"

        if user.get("is_live") is not True:
            return LiveStatus.offline("twitcasting", streamer_id, streamer_name, watch_url)

        live_payload = await self._request_json(
            "GET",
            f"{self._api_base_url}/users/{streamer_id}/current_live",
            token,
            allow_not_found=True,
        )
        if not live_payload:
            return LiveStatus.offline("twitcasting", streamer_id, streamer_name, watch_url)

        movie = live_payload.get("movie") if isinstance(live_payload.get("movie"), dict) else {}
        live_id = str(movie.get("id") or user.get("last_movie_id") or f"{streamer_id}:live")
        title = str(movie.get("title") or movie.get("subtitle") or "配信中")
        url = str(movie.get("link") or watch_url)

        return LiveStatus(
            platform="twitcasting",
            streamer_id=streamer_id,
            streamer_name=streamer_name,
            is_live=True,
            live_id=live_id,
            title=title,
            url=url,
            thumbnail_url=self._thumbnail_url(movie, user),
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    async def test_connection(self) -> None:
        token = self._get_access_token()
        await self._request_json("GET", f"{self._api_base_url}/verify_credentials", token)

    @property
    def _api_base_url(self) -> str:
        return str(self.config.get("api_base_url", "https://apiv2.twitcasting.tv")).rstrip("/")

    def _get_access_token(self) -> str:
        token = self.secrets.get(str(self.config.get("access_token_key", "twitcasting_access_token")))
        if not token:
            raise ProviderAuthError(
                "TwitCasting credential is missing",
                user_message="TwitCasting Access Tokenが未保存です。設定画面で保存してください。",
                status_label="Token未設定",
            )
        return token

    async def _request_json(
        self,
        method: str,
        url: str,
        token: str,
        *,
        allow_not_found: bool = False,
    ) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.request(
                    method,
                    url,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                        "X-Api-Version": "2.0",
                    },
                )
        except httpx.TimeoutException as exc:
            raise ProviderNetworkError(
                "TwitCasting API request timed out",
                user_message="TwitCasting APIへの接続がタイムアウトしました。",
                status_label="通信エラー",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderNetworkError(
                "TwitCasting API request failed",
                user_message="TwitCasting APIへ接続できませんでした。",
                status_label="通信エラー",
            ) from exc

        if response.status_code == 404 and allow_not_found:
            return {}

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderAPIError(
                "TwitCasting API returned invalid JSON",
                user_message="TwitCasting APIの応答形式が想定と異なります。",
                status_label="APIエラー",
            ) from exc

        if not isinstance(payload, dict):
            raise ProviderAPIError(
                "TwitCasting API returned a non-object payload",
                user_message="TwitCasting APIの応答形式が想定と異なります。",
                status_label="APIエラー",
            )

        if response.status_code >= 400:
            self._raise_for_api_error(response.status_code, payload)
        return payload

    def _raise_for_api_error(self, status_code: int, payload: dict[str, Any]) -> None:
        error = payload.get("error") if isinstance(payload.get("error"), dict) else {}
        code = str(error.get("code") or payload.get("error_code") or "")
        message = self._safe_log_text(
            str(error.get("message") or payload.get("message") or f"HTTP {status_code}")
        )
        detail = f"TwitCasting API error HTTP {status_code} code={code} message={message}"

        if status_code in {401, 403}:
            raise ProviderAuthError(
                detail,
                user_message="TwitCasting Access Tokenを確認してください。",
                status_label="Token確認",
            )
        if status_code == 404:
            raise ProviderAPIError(
                detail,
                user_message="TwitCastingのscreen_idを確認してください。",
                status_label="ID確認",
            )
        if status_code == 429:
            raise ProviderRateLimitError(
                detail,
                user_message="TwitCasting APIの制限に達しました。少し待ってください。",
                status_label="制限中",
            )
        if status_code >= 500:
            raise ProviderAPIError(
                detail,
                user_message="TwitCasting API側で一時的なエラーが発生しています。",
                status_label="APIエラー",
            )
        raise ProviderAPIError(
            detail,
            user_message="TwitCasting APIでエラーが発生しました。",
            status_label="APIエラー",
        )

    def _thumbnail_url(self, movie: dict[str, Any], user: dict[str, Any]) -> str | None:
        for key in ("large_thumbnail", "small_thumbnail", "thumbnail", "image"):
            value = movie.get(key)
            if value:
                return str(value)
        for key in ("image", "profile_image"):
            value = user.get(key)
            if value:
                return str(value)
        return None

    def _safe_log_text(self, value: str) -> str:
        return re.sub(r"access\s+token|token", "credential", value, flags=re.IGNORECASE)
