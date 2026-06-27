from __future__ import annotations

import logging

from plyer import notification

from app.platforms.base import LiveStatus, platform_display_name


class NativeNotifier:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def notify(self, status: LiveStatus) -> None:
        try:
            platform_name = platform_display_name(status.platform)
            notification.notify(
                title=f"{status.streamer_name} が配信開始！",
                message=status.title or f"{platform_name}で配信中です。",
                app_name="Stream Popup Notifier",
                timeout=8,
            )
        except Exception:
            self.logger.exception("OSネイティブ通知の表示に失敗しました")
