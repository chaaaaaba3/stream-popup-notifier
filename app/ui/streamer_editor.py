from __future__ import annotations

import tkinter
from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk

from app.ui import theme as theme_module
from app.ui.theme import (
    BG,
    BG_CARD,
    BUTTON_HEIGHT,
    BUTTON_STYLE,
    SECONDARY_BUTTON_STYLE,
    SOFT_GLOW,
    STAR,
    TEXT,
    apply_window_typography,
    ui_font,
)


def _sync_theme_globals() -> None:
    globals().update(theme_module.legacy_theme_values())


class StreamerEditor(ctk.CTkToplevel):
    def __init__(
        self,
        master: tkinter.Misc,
        *,
        on_save: Callable[[str | None, str, str, str, bool, bool, str], bool],
        streamer: dict | None = None,
        app_icon_file: Path | None = None,
    ) -> None:
        _sync_theme_globals()
        super().__init__(master)
        apply_window_typography(self)
        self.on_save = on_save
        self.streamer = streamer
        self.app_icon_file = app_icon_file
        self.title("配信者を編集" if streamer else "配信者を追加")
        self.configure(fg_color=BG)
        self.geometry("500x600")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        self._apply_window_icon()

        platform = (streamer or {}).get("platform", "kick")
        platform_label = {
            "youtube": "YouTube",
            "twitcasting": "TwitCasting",
            "whowatch": "ふわっち",
        }.get(platform, "Kick")
        self.platform_var = tkinter.StringVar(value=platform_label)
        identifier_value = self._identifier_from_streamer(streamer or {})
        self.identifier_var = tkinter.StringVar(value=identifier_value)
        self.display_name_var = tkinter.StringVar(value=(streamer or {}).get("display_name", ""))
        self.enabled_var = tkinter.BooleanVar(value=(streamer or {}).get("enabled", True))
        self.favorite_var = tkinter.BooleanVar(value=(streamer or {}).get("favorite", False))
        self.memo_var = tkinter.StringVar(value=(streamer or {}).get("memo", ""))
        self.identifier_label: ctk.CTkLabel | None = None
        self.identifier_entry: ctk.CTkEntry | None = None

        self._build()

    def _build(self) -> None:
        self._build_footer()

        card = ctk.CTkScrollableFrame(self, fg_color=BG_CARD, corner_radius=20)
        card.pack(fill="both", expand=True, padx=20, pady=(20, 10), side="top")

        ctk.CTkLabel(
            card,
            text="配信者",
            text_color=TEXT,
            font=ui_font(22, "bold"),
        ).pack(anchor="w", padx=20, pady=(20, 10))

        ctk.CTkLabel(card, text="プラットフォーム", text_color=TEXT).pack(
            anchor="w", padx=20, pady=(8, 4)
        )
        ctk.CTkOptionMenu(
            card,
            values=["Kick", "YouTube", "TwitCasting", "ふわっち"],
            variable=self.platform_var,
            command=self._on_platform_change,
            fg_color=theme_module.get_theme().primary,
            button_color=STAR,
            button_hover_color=SOFT_GLOW,
            text_color=TEXT,
            dropdown_fg_color=BG_CARD,
            dropdown_hover_color=theme_module.get_theme().option_hover,
            dropdown_text_color=TEXT,
        ).pack(fill="x", padx=20)

        self.identifier_label = ctk.CTkLabel(card, text="", text_color=TEXT)
        self.identifier_label.pack(
            anchor="w", padx=20, pady=(10, 4)
        )
        self.identifier_entry = ctk.CTkEntry(
            card,
            textvariable=self.identifier_var,
            placeholder_text="例: https://kick.com/example または example",
            height=38,
        )
        self.identifier_entry.pack(fill="x", padx=20)
        self._on_platform_change(self.platform_var.get())

        ctk.CTkLabel(card, text="表示名", text_color=TEXT).pack(
            anchor="w", padx=20, pady=(14, 4)
        )
        ctk.CTkEntry(
            card,
            textvariable=self.display_name_var,
            placeholder_text="空ならslugを表示します",
            height=38,
        ).pack(fill="x", padx=20)

        ctk.CTkSwitch(
            card,
            text="有効",
            variable=self.enabled_var,
            progress_color=theme_module.get_theme().primary,
            button_color=STAR,
            text_color=TEXT,
        ).pack(anchor="w", padx=20, pady=(16, 6))

        ctk.CTkSwitch(
            card,
            text="お気に入り",
            variable=self.favorite_var,
            progress_color=theme_module.get_theme().primary,
            button_color=STAR,
            text_color=TEXT,
        ).pack(anchor="w", padx=20, pady=(4, 8))

        ctk.CTkLabel(card, text="メモ", text_color=TEXT).pack(
            anchor="w", padx=20, pady=(8, 4)
        )
        ctk.CTkEntry(
            card,
            textvariable=self.memo_var,
            placeholder_text="例: 朝配信多め、イベント用など",
            height=38,
        ).pack(fill="x", padx=20)

        self.identifier_entry.focus_set()

    def _apply_window_icon(self) -> None:
        if not self.app_icon_file or not self.app_icon_file.exists():
            return
        try:
            self.iconbitmap(str(self.app_icon_file))
        except tkinter.TclError:
            pass

    def _build_footer(self) -> None:
        button_row = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        button_row.pack(fill="x", padx=20, pady=(0, 18), side="bottom")
        button_row.grid_columnconfigure((0, 1), weight=1, uniform="editor_buttons")

        ctk.CTkButton(
            button_row,
            text="保存",
            command=self._save,
            height=BUTTON_HEIGHT,
            **BUTTON_STYLE,
        ).grid(row=0, column=0, padx=(0, 8), sticky="ew")
        ctk.CTkButton(
            button_row,
            text="キャンセル",
            command=self.destroy,
            height=BUTTON_HEIGHT,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=(8, 0), sticky="ew")

    def _save(self) -> None:
        streamer_id = self.streamer.get("id") if self.streamer else None
        saved = self.on_save(
            streamer_id,
            self._platform_value(),
            self.identifier_var.get(),
            self.display_name_var.get().strip(),
            bool(self.enabled_var.get()),
            bool(self.favorite_var.get()),
            self.memo_var.get().strip(),
        )
        if saved:
            self.destroy()

    def _on_platform_change(self, _: str) -> None:
        platform = self._platform_value()
        if self.identifier_label:
            labels = {
                "kick": "Kick URL または slug",
                "youtube": "YouTubeチャンネルID または @handle URL",
                "twitcasting": "TwitCasting URL または ID",
                "whowatch": "ふわっちURL または ユーザーID",
            }
            self.identifier_label.configure(text=labels[platform])
        if self.identifier_entry:
            placeholders = {
                "kick": "例: https://kick.com/example または example",
                "youtube": "例: UCxxxxxxxxxxxxxxxxxxxxxx または https://www.youtube.com/@example",
                "twitcasting": "例: https://twitcasting.tv/example または c:example",
                "whowatch": "例: https://whowatch.tv/profile/w:example または w:example",
            }
            self.identifier_entry.configure(placeholder_text=placeholders[platform])

    def _platform_value(self) -> str:
        value = self.platform_var.get().strip().lower()
        if value == "youtube":
            return "youtube"
        if value == "twitcasting":
            return "twitcasting"
        if value == "ふわっち" or value == "whowatch":
            return "whowatch"
        return "kick"

    def _identifier_from_streamer(self, streamer: dict) -> str:
        if streamer.get("platform") == "youtube":
            return streamer.get("channel_id", "")
        if streamer.get("platform") == "twitcasting":
            return streamer.get("screen_id", "")
        if streamer.get("platform") == "whowatch":
            return streamer.get("user_path", "")
        return streamer.get("slug", "")
