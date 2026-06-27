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
        on_popup_shown: Callable[[bool | None], None] | None = None,
    ) -> None:
        self.root = root
        self.logger = logger
        self.default_thumbnail_path = default_thumbnail_path
        self.on_popup_shown = on_popup_shown

    def notify(self, status: LiveStatus, *, sound_enabled: bool | None = None) -> None:
        self.root.after(0, self._show, status, sound_enabled)

    def _show(self, status: LiveStatus, sound_enabled: bool | None) -> None:
        try:
            CutePopup(self.root, status, self.default_thumbnail_path)
            if self.on_popup_shown:
                self.on_popup_shown(sound_enabled)
        except Exception:
            self.logger.exception("独自ポップアップの表示に失敗しました")
