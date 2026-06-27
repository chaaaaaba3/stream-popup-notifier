from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path
from typing import Any

from app.core.storage import AppPaths


class NotificationSoundPlayer:
    def __init__(self, paths: AppPaths, logger: logging.Logger) -> None:
        self.paths = paths
        self.logger = logger

    def play(self, config: dict[str, Any], *, enabled_override: bool | None = None) -> None:
        enabled = (
            bool(enabled_override)
            if enabled_override is not None
            else bool(config.get("notification_sound_enabled", False))
        )
        if not enabled:
            return

        path = self._sound_path(config)
        if not path.exists():
            self.logger.warning("通知音ファイルが見つかりません path=%s", path)
            return

        try:
            if sys.platform.startswith("win"):
                import winsound

                winsound.PlaySound(
                    str(path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC,
                )
            elif sys.platform == "darwin":
                subprocess.Popen(["afplay", str(path)])
            else:
                subprocess.Popen(["paplay", str(path)])
        except Exception:
            self.logger.exception("通知音の再生に失敗しました")

    def _sound_path(self, config: dict[str, Any]) -> Path:
        value = str(config.get("notification_sound_file") or "assets/notification.wav")
        path = Path(value)
        if not path.is_absolute():
            parts = path.parts
            if parts and parts[0].lower() == "assets":
                path = self.paths.assets_dir.joinpath(*parts[1:])
            else:
                path = self.paths.root / path
        return path
