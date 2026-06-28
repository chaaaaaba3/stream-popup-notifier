from __future__ import annotations

import logging
from pathlib import Path

from plyer import notification

from app.platforms.base import LiveStatus, platform_display_name


class NativeNotifier:
    def __init__(self, logger: logging.Logger, app_icon_file: Path | None = None) -> None:
        self.logger = logger
        self.app_icon_file = app_icon_file

    def notify(self, status: LiveStatus) -> None:
        try:
            platform_name = platform_display_name(status.platform)
            options = {}
            if self.app_icon_file and self.app_icon_file.exists():
                options["app_icon"] = str(self.app_icon_file)
            notification.notify(
                title=f"{status.streamer_name} が配信開始！",
                message=status.title or f"{platform_name}で配信中です。",
                app_name="Stream Popup Notifier",
                timeout=8,
                **options,
            )
        except Exception:
            self.logger.exception("OSネイティブ通知の表示に失敗しました")
