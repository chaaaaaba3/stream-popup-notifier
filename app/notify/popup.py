from __future__ import annotations

import logging
import tkinter
from collections.abc import Callable
from pathlib import Path

from app.platforms.base import LiveStatus
from app.ui.cute_popup import CutePopup


class PopupNotifier:
    def __init__(
        self,
        root: tkinter.Misc,
        logger: logging.Logger,
        *,
        default_thumbnail_path: Path | None = None,
        decor_dir: Path | None = None,
        position_getter: Callable[[], str] | None = None,
        on_popup_shown: Callable[[bool | None], None] | None = None,
    ) -> None:
        self.root = root
        self.logger = logger
        self.default_thumbnail_path = default_thumbnail_path
        self.decor_dir = decor_dir
        self.position_getter = position_getter
        self.on_popup_shown = on_popup_shown

    def notify(
        self,
        status: LiveStatus,
        *,
        sound_enabled: bool | None = None,
        popup_position: str | None = None,
    ) -> None:
        self.root.after(0, self._show, status, sound_enabled, popup_position)

    def _show(
        self,
        status: LiveStatus,
        sound_enabled: bool | None,
        popup_position: str | None,
    ) -> None:
        try:
            position = popup_position
            if not position and self.position_getter:
                position = self.position_getter()
            CutePopup(
                self.root,
                status,
                self.default_thumbnail_path,
                decor_dir=self.decor_dir,
                popup_position=position or "bottom_right",
            )
            if self.on_popup_shown:
                self.on_popup_shown(sound_enabled)
        except Exception:
            self.logger.exception("独自ポップアップの表示に失敗しました")
