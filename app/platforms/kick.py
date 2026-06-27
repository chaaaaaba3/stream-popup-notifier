from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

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


class KickProvider(StreamProvider):
    platform = "kick"

    def __init__(
        self,
        config: dict[str, Any],
        secrets: SecretStore,
        logger: logging.Logger,
    ) -> None:
        self.config = config
        self.secrets = secrets
        self.logger = logger
        self._access_token: str | None = None
        self._token_expires_at = 0.0

    def clear_cached_token(self) -> None:
        self._access_token = None
        self._token_expires_at = 0.0

    def credential_status(self) -> tuple[bool, bool]:
        client_id = self.secrets.get(str(self.config.get("client_id_key", "kick_client_id")))
        client_secret = self.secrets.get(
            str(self.config.get("client_secret_key", "kick_client_secret"))
        )
        return bool(client_id), bool(client_secret)

    async def test_connection(self) -> None:
        self.clear_cached_token()
        token = await self._get_access_token()
        await self._request_json(
            "GET",
            f"{self._api_base_url}/livestreams",
            token,
            params=[("limit", "1")],
            retry_auth=False,
        )

    def normalize_identifier(self, value: str) -> str:
        raw = value.strip()
        if not raw:
            raise ValueError("Kick URLまたはslugを入力してください。")

        if "://" in raw:
            parsed = urlparse(raw)
            parts = [part for part in parsed.path.split("/") if part]
            if not parts:
                raise ValueError("Kick URLからslugを読み取れませんでした。")
            raw = parts[0]

        slug = raw.removeprefix("@").strip().strip("/")
        if not slug:
            raise ValueError("Kick slugを入力してください。")
        if len(slug) > 25:
            raise ValueError("Kick slugは25文字以内で入力してください。")
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", slug):
            raise ValueError("Kick slugは英数字、_、-、. のみで入力してください。")
        return slug.lower()

    async def check_live(self, streamer: dict[str, Any]) -> LiveStatus:
        try:
            slug = self.normalize_identifier(streamer.get("slug") or streamer.get("url") or "")
        except ValueError as exc:
            raise ProviderAPIError(
                f"Kick slug is invalid: {exc}",
                user_message=str(exc),
                status_label="ID確認",
            ) from exc
        display_name = streamer.get("display_name") or slug
        token = await self._get_access_token()

        channel_data = await self._request_json(
            "GET",
            f"{self._api_base_url}/channels",
            token,
            params=[("slug", slug)],
        )
        channel = self._first_item(channel_data)
        if not channel:
            raise ProviderAPIError(
                f"Kick channel not found: {slug}",
                user_message=f"Kickで「{slug}」が見つかりませんでした。",
                status_label="ID確認",
            )

        streamer_id = str(channel.get("broadcaster_user_id") or slug)
        streamer_name = display_name or str(channel.get("slug") or slug)
        watch_url = f"https://kick.com/{channel.get('slug') or slug}"

        livestream_data = await self._request_json(
            "GET",
            f"{self._api_base_url}/livestreams",
            token,
            params=[("broadcaster_user_id", streamer_id), ("limit", "1")],
        )
        livestream = self._first_item(livestream_data)

        if livestream:
            return self._live_from_livestream(livestream, streamer_id, streamer_name, watch_url)

        stream = channel.get("stream") if isinstance(channel.get("stream"), dict) else {}
        if stream.get("is_live") is True:
            return self._live_from_channel_stream(channel, stream, streamer_id, streamer_name, watch_url)

        return LiveStatus.offline("kick", streamer_id, streamer_name, watch_url)

    @property
    def _api_base_url(self) -> str:
        return str(self.config.get("api_base_url", "https://api.kick.com/public/v1")).rstrip("/")

    @property
    def _token_url(self) -> str:
        return str(self.config.get("token_url", "https://id.kick.com/oauth/token"))

    async def _get_access_token(self) -> str:
        now = time.time()
        if self._access_token and now < self._token_expires_at:
            return self._access_token

        client_id = self.secrets.get(str(self.config.get("client_id_key", "kick_client_id")))
        client_secret = self.secrets.get(
            str(self.config.get("client_secret_key", "kick_client_secret"))
        )
        if not client_id or not client_secret:
            missing = []
            if not client_id:
                missing.append("Client ID")
            if not client_secret:
                missing.append("Client Secret")
            raise ProviderAuthError(
                "Kick credentials are missing",
                user_message=f"Kick API設定の{' / '.join(missing)}が未保存です。設定画面で保存してください。",
                status_label="API未設定",
            )

        data = {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        }

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(
                    self._token_url,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
        except httpx.TimeoutException as exc:
            raise ProviderNetworkError(
                "Kick auth request timed out",
                user_message="Kick APIへの接続がタイムアウトしました。",
                status_label="通信エラー",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderNetworkError(
                "Kick auth request failed",
                user_message="Kick APIへ接続できませんでした。ネットワークを確認してください。",
                status_label="通信エラー",
            ) from exc

        if response.status_code in {400, 401, 403}:
            raise ProviderAuthError(
                f"Kick auth request failed with HTTP {response.status_code}",
                user_message="Kick API認証に失敗しました。Client ID / Secretを確認してください。",
                status_label="認証エラー",
            )
        if response.status_code == 429:
            raise ProviderRateLimitError(
                "Kick auth rate limited",
                user_message="Kick APIの制限に達しました。少し時間をおいてください。",
                status_label="制限中",
            )
        if response.status_code >= 500:
            raise ProviderAPIError(
                f"Kick auth server error HTTP {response.status_code}",
                user_message="Kick API側で一時的なエラーが発生しています。",
                status_label="APIエラー",
            )
        if response.status_code >= 400:
            raise ProviderAPIError(
                f"Kick auth unexpected HTTP {response.status_code}",
                user_message="Kick API認証で予期しないエラーが発生しました。",
                status_label="APIエラー",
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderAPIError(
                "Kick auth response returned invalid JSON",
                user_message="Kick APIの認証応答形式が想定と異なります。",
                status_label="APIエラー",
            ) from exc
        if not isinstance(payload, dict):
            raise ProviderAPIError(
                "Kick auth response returned a non-object payload",
                user_message="Kick APIの認証応答形式が想定と異なります。",
                status_label="APIエラー",
            )

        token = payload.get("access_token")
        if not token:
            raise ProviderAPIError(
                "Kick auth response did not include credential",
                user_message="Kick APIの応答形式が想定と異なります。",
                status_label="APIエラー",
            )

        try:
            expires_in = int(payload.get("expires_in") or 3600)
        except (TypeError, ValueError):
            expires_in = 3600
        self._access_token = str(token)
        self._token_expires_at = now + max(60, expires_in - 60)
        return self._access_token

    async def _request_json(
        self,
        method: str,
        url: str,
        token: str,
        *,
        params: list[tuple[str, str]] | None = None,
        retry_auth: bool = True,
    ) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.request(
                    method,
                    url,
                    params=params,
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                )
        except httpx.TimeoutException as exc:
            raise ProviderNetworkError(
                "Kick API request timed out",
                user_message="Kick APIへの接続がタイムアウトしました。",
                status_label="通信エラー",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderNetworkError(
                "Kick API request failed",
                user_message="Kick APIへ接続できませんでした。ネットワークを確認してください。",
                status_label="通信エラー",
            ) from exc

        if response.status_code == 401 and retry_auth:
            self._access_token = None
            fresh_token = await self._get_access_token()
            return await self._request_json(
                method, url, fresh_token, params=params, retry_auth=False
            )
        if response.status_code == 401:
            raise ProviderAuthError(
                "Kick API unauthorized",
                user_message="Kick API認証に失敗しました。設定を確認してください。",
                status_label="認証エラー",
            )
        if response.status_code == 403:
            raise ProviderAuthError(
                "Kick API forbidden",
                user_message="Kick APIの権限が不足しています。アプリのスコープ設定を確認してください。",
                status_label="認証エラー",
            )
        if response.status_code == 429:
            raise ProviderRateLimitError(
                "Kick API rate limited",
                user_message="Kick APIの制限に達しました。チェック間隔を長めにしてください。",
                status_label="制限中",
            )
        if response.status_code >= 500:
            raise ProviderAPIError(
                f"Kick API server error HTTP {response.status_code}",
                user_message="Kick API側で一時的なエラーが発生しています。",
                status_label="APIエラー",
            )
        if response.status_code >= 400:
            raise ProviderAPIError(
                f"Kick API returned HTTP {response.status_code}",
                user_message="Kick APIでエラーが発生しました。入力内容を確認してください。",
                status_label="APIエラー",
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderAPIError(
                "Kick API returned invalid JSON",
                user_message="Kick APIの応答形式が想定と異なります。",
                status_label="APIエラー",
            ) from exc

        if not isinstance(payload, dict):
            raise ProviderAPIError(
                "Kick API returned a non-object payload",
                user_message="Kick APIの応答形式が想定と異なります。",
                status_label="APIエラー",
            )
        return payload

    def _first_item(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        data = payload.get("data")
        if isinstance(data, list) and data and isinstance(data[0], dict):
            return data[0]
        return None

    def _live_from_livestream(
        self,
        livestream: dict[str, Any],
        streamer_id: str,
        streamer_name: str,
        watch_url: str,
    ) -> LiveStatus:
        started_at = str(livestream.get("started_at") or "")
        live_id = self._build_live_id(streamer_id, started_at, livestream.get("thumbnail"))
        return LiveStatus(
            platform="kick",
            streamer_id=streamer_id,
            streamer_name=streamer_name or str(livestream.get("slug") or streamer_id),
            is_live=True,
            live_id=live_id,
            title=str(livestream.get("stream_title") or "配信中"),
            url=watch_url,
            thumbnail_url=self._safe_optional_str(livestream.get("thumbnail")),
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    def _live_from_channel_stream(
        self,
        channel: dict[str, Any],
        stream: dict[str, Any],
        streamer_id: str,
        streamer_name: str,
        watch_url: str,
    ) -> LiveStatus:
        started_at = str(stream.get("start_time") or "")
        live_id = self._build_live_id(streamer_id, started_at, stream.get("thumbnail"))
        return LiveStatus(
            platform="kick",
            streamer_id=streamer_id,
            streamer_name=streamer_name or str(channel.get("slug") or streamer_id),
            is_live=True,
            live_id=live_id,
            title=str(channel.get("stream_title") or "配信中"),
            url=watch_url,
            thumbnail_url=self._safe_optional_str(stream.get("thumbnail")),
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    def _build_live_id(self, streamer_id: str, started_at: str, thumbnail: Any) -> str:
        if started_at:
            return f"kick:{streamer_id}:{started_at}"
        if thumbnail:
            return f"kick:{streamer_id}:{thumbnail}"
        return f"kick:{streamer_id}:live"

    def _safe_optional_str(self, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None
