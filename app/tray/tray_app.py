from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Protocol

import pystray
from PIL import Image, ImageDraw

from app.ui import theme as theme_module
from app.ui.theme import BG, BG_CARD, GLOW_BORDER, PINK, STAR


def _sync_theme_globals() -> None:
    globals().update(theme_module.legacy_theme_values())


class TrayController(Protocol):
    def show_main_window(self) -> None: ...
    def check_now(self) -> None: ...
    def toggle_pause(self) -> None: ...
    def open_settings(self) -> None: ...
    def open_log_window(self) -> None: ...
    def shutdown(self) -> None: ...
    def is_notifications_paused(self) -> bool: ...


class TrayApp:
    def __init__(
        self,
        controller: TrayController,
        logger: logging.Logger,
        icon_file: Path | None = None,
    ) -> None:
        self.controller = controller
        self.logger = logger
        self.icon_file = icon_file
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
        _sync_theme_globals()
        if self.icon_file and self.icon_file.exists():
            try:
                return Image.open(self.icon_file).convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
            except Exception:
                self.logger.exception("トレイアイコンの読み込みに失敗しました")

        image = Image.new("RGBA", (64, 64), BG)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((5, 5, 59, 59), radius=14, fill=BG_CARD, outline=GLOW_BORDER, width=2)
        draw.ellipse((12, 31, 30, 49), fill="#FFF7F1")
        draw.ellipse((24, 24, 45, 50), fill="#FFF7F1")
        draw.ellipse((39, 32, 55, 49), fill="#FFF7F1")
        draw.rounded_rectangle((16, 39, 52, 52), radius=7, fill="#FFF7F1")
        draw.ellipse((38, 12, 56, 30), fill=PINK)
        draw.polygon([(49, 17), (49, 25), (56, 21)], fill="#FFFFFF")
        points = [(20, 11), (23, 19), (31, 19), (25, 24), (27, 32), (20, 27), (13, 32), (15, 24), (9, 19), (17, 19)]
        draw.polygon(points, fill=STAR)
        return image
