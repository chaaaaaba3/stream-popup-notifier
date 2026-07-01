from __future__ import annotations

import json
import sys
import threading
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "check_interval_seconds": 60,
    "notifications_paused": False,
    "notification_sound_enabled": False,
    "notification_sound_file": "assets/notification.wav",
    "popup_position": "bottom_right",
    "theme": "yumefuwa",
    "first_run": True,
    "kick": {
        "api_base_url": "https://api.kick.com/public/v1",
        "token_url": "https://id.kick.com/oauth/token",
        "service_name": "stream-popup-notifier",
        "client_id_key": "kick_client_id",
        "client_secret_key": "kick_client_secret",
    },
    "youtube": {
        "api_base_url": "https://www.googleapis.com/youtube/v3",
        "service_name": "stream-popup-notifier",
        "api_key_key": "youtube_api_key",
        "api_key_saved": False,
    },
    "twitcasting": {
        "api_base_url": "https://apiv2.twitcasting.tv",
        "authorize_url": "https://apiv2.twitcasting.tv/oauth2/authorize",
        "token_url": "https://apiv2.twitcasting.tv/oauth2/access_token",
        "service_name": "stream-popup-notifier",
        "access_token_key": "twitcasting_access_token",
        "client_id_env": "TWITCASTING_CLIENT_ID",
        "client_secret_env": "TWITCASTING_CLIENT_SECRET",
        "redirect_uri_env": "TWITCASTING_REDIRECT_URI",
        "access_token_saved": False,
    },
    "whowatch": {
        "api_base_url": "https://api.whowatch.tv",
        "min_request_interval_seconds": 300,
        "experimental": True,
    },
}

DEFAULT_STREAMERS: dict[str, Any] = {"streamers": []}
DEFAULT_STATE: dict[str, Any] = {"last_notified": {}}


@dataclass(frozen=True)
class AppPaths:
    root: Path
    data_dir: Path
    logs_dir: Path
    assets_dir: Path
    config_file: Path
    streamers_file: Path
    state_file: Path
    log_file: Path
    default_thumbnail_file: Path
    notification_sound_file: Path
    app_icon_file: Path
    decor_dir: Path

    @classmethod
    def discover(cls) -> "AppPaths":
        if getattr(sys, "frozen", False):
            root = Path(sys.executable).resolve().parent
            bundled_root = Path(getattr(sys, "_MEIPASS", root)).resolve()
        else:
            root = Path(__file__).resolve().parents[2]
            bundled_root = root
        data_dir = root / "data"
        logs_dir = root / "logs"
        external_assets_dir = root / "assets"
        bundled_assets_dir = bundled_root / "assets"
        assets_dir = external_assets_dir if external_assets_dir.exists() else bundled_assets_dir
        return cls(
            root=root,
            data_dir=data_dir,
            logs_dir=logs_dir,
            assets_dir=assets_dir,
            config_file=data_dir / "config.json",
            streamers_file=data_dir / "streamers.json",
            state_file=data_dir / "state.json",
            log_file=logs_dir / "app.log",
            default_thumbnail_file=assets_dir / "default_thumbnail.png",
            notification_sound_file=assets_dir / "notification.wav",
            app_icon_file=assets_dir / "app_icon.ico",
            decor_dir=assets_dir / "decor",
        )


class JsonStorage:
    def __init__(self, paths: AppPaths | None = None) -> None:
        self.paths = paths or AppPaths.discover()
        self._lock = threading.RLock()
        self.repair_events: list[tuple[Path, Path | None]] = []

    def ensure_files(self) -> None:
        self.paths.data_dir.mkdir(parents=True, exist_ok=True)
        self.paths.logs_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_json(self.paths.config_file, DEFAULT_CONFIG)
        self._ensure_json(self.paths.streamers_file, DEFAULT_STREAMERS)
        self._ensure_json(self.paths.state_file, DEFAULT_STATE)
        self.paths.log_file.touch(exist_ok=True)

    def load_config(self) -> dict[str, Any]:
        with self._lock:
            config = self._read_json(self.paths.config_file, DEFAULT_CONFIG)
            return self._merge_defaults(deepcopy(DEFAULT_CONFIG), config)

    def save_config(self, config: dict[str, Any]) -> None:
        config = deepcopy(config)
        config["check_interval_seconds"] = self._clamp_interval(
            config.get("check_interval_seconds", 60)
        )
        config["theme"] = self._normalize_theme(config.get("theme"))
        with self._lock:
            self._write_json(self.paths.config_file, config)

    def load_streamers(self) -> list[dict[str, Any]]:
        with self._lock:
            data = self._read_json(self.paths.streamers_file, DEFAULT_STREAMERS)
            streamers = data.get("streamers", [])
            if not isinstance(streamers, list):
                self._repair_json(self.paths.streamers_file, DEFAULT_STREAMERS)
                return []
            normalized = []
            for streamer in streamers:
                if not isinstance(streamer, dict):
                    continue
                item = deepcopy(streamer)
                item.setdefault("platform", "kick")
                item.setdefault("favorite", False)
                item.setdefault("memo", "")
                item.setdefault("screen_id", "")
                item.setdefault("user_path", "")
                normalized.append(item)
            return normalized

    def save_streamers(self, streamers: list[dict[str, Any]]) -> None:
        with self._lock:
            self._write_json(self.paths.streamers_file, {"streamers": streamers})

    def load_state(self) -> dict[str, Any]:
        with self._lock:
            state = self._read_json(self.paths.state_file, DEFAULT_STATE)
            if not isinstance(state.get("last_notified"), dict):
                self._repair_json(self.paths.state_file, DEFAULT_STATE)
                return deepcopy(DEFAULT_STATE)
            return state

    def save_state(self, state: dict[str, Any]) -> None:
        with self._lock:
            self._write_json(self.paths.state_file, state)

    def _ensure_json(self, path: Path, default: dict[str, Any]) -> None:
        if not path.exists():
            self._write_json(path, default)
            return
        self._read_json(path, default)

    def _read_json(self, path: Path, default: dict[str, Any]) -> dict[str, Any]:
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            self._write_json(path, default)
            return deepcopy(default)
        except json.JSONDecodeError:
            self._repair_json(path, default)
            return deepcopy(default)
        except OSError:
            return deepcopy(default)
        if not isinstance(data, dict):
            self._repair_json(path, default)
            return deepcopy(default)
        return data

    def _repair_json(self, path: Path, default: dict[str, Any]) -> None:
        backup_path: Path | None = None
        if path.exists():
            backup_path = self._broken_backup_path(path)
            try:
                path.replace(backup_path)
            except OSError:
                backup_path = None
        self.repair_events.append((path, backup_path))
        self._write_json(path, default)

    def _broken_backup_path(self, path: Path) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        candidate = path.with_name(f"{path.name}.{timestamp}.broken")
        index = 1
        while candidate.exists():
            candidate = path.with_name(f"{path.name}.{timestamp}.{index}.broken")
            index += 1
        return candidate

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_suffix(path.suffix + ".tmp")
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temp_path.replace(path)

    def _merge_defaults(
        self, defaults: dict[str, Any], loaded: dict[str, Any]
    ) -> dict[str, Any]:
        for key, value in loaded.items():
            default_value = defaults.get(key)
            if isinstance(default_value, dict):
                if not isinstance(value, dict):
                    continue
                defaults[key] = self._merge_defaults(defaults[key], value)
            elif key in defaults:
                defaults[key] = value
            else:
                defaults[key] = value
        defaults["check_interval_seconds"] = self._clamp_interval(
            defaults.get("check_interval_seconds", 60)
        )
        defaults["theme"] = self._normalize_theme(defaults.get("theme"))
        return defaults

    def _clamp_interval(self, value: Any) -> int:
        try:
            interval = int(value)
        except (TypeError, ValueError):
            interval = 60
        return max(30, min(300, interval))

    def _normalize_theme(self, value: Any) -> str:
        if isinstance(value, str) and value in {
            "yumefuwa",
            "yumefuwa_light",
            "yamikawa",
            "simple_dark",
            "retro_pc",
        }:
            return value
        return "yumefuwa"
