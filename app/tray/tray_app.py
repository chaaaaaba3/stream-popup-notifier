from __future__ import annotations

import logging
import threading
from typing import Protocol

import pystray
from PIL import Image, ImageDraw

from app.ui.theme import BG, PINK, YELLOW


class TrayController(Protocol):
    def show_main_window(self) -> None: ...
    def check_now(self) -> None: ...
    def toggle_pause(self) -> None: ...
    def open_settings(self) -> None: ...
    def open_log_window(self) -> None: ...
    def shutdown(self) -> None: ...
    def is_notifications_paused(self) -> bool: ...


class TrayApp:
    def __init__(self, controller: TrayController, logger: logging.Logger) -> None:
        self.controller = controller
        self.logger = logger
        self.icon: pystray.Icon | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self.icon = pystray.Icon(
            "stream-popup-notifier",
            self._create_icon(),
            "Stream Popup Notifier",
            self._menu(),
        )
        self._thread = threading.Thread(
            target=self.icon.run,
            name="system-tray",
            daemon=True,
        )
        self._thread.start()
        self.logger.info("システムトレイを開始しました")

    def stop(self) -> None:
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                self.logger.exception("システムトレイ停止に失敗しました")
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def refresh(self) -> None:
        if self.icon:
            self.icon.menu = self._menu()
            try:
                self.icon.update_menu()
            except Exception:
                self.logger.debug("トレイメニュー更新をスキップしました", exc_info=True)

    def _menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("開く", lambda *_: self.controller.show_main_window()),
            pystray.MenuItem("今すぐチェック", lambda *_: self.controller.check_now()),
            pystray.MenuItem(self._pause_label, lambda *_: self.controller.toggle_pause()),
            pystray.MenuItem("設定", lambda *_: self.controller.open_settings()),
            pystray.MenuItem("ログを開く", lambda *_: self.controller.open_log_window()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("完全終了", lambda *_: self.controller.shutdown()),
        )

    def _pause_label(self, _: pystray.MenuItem | None = None) -> str:
        return "通知を再開" if self.controller.is_notifications_paused() else "通知を一時停止"

    def _create_icon(self) -> Image.Image:
        image = Image.new("RGBA", (64, 64), BG)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((6, 6, 58, 58), radius=14, fill=PINK)
        points = [
            (32, 13),
            (37, 26),
            (51, 26),
            (40, 35),
            (44, 49),
            (32, 41),
            (20, 49),
            (24, 35),
            (13, 26),
            (27, 26),
        ]
        draw.polygon(points, fill=YELLOW)
        return image
