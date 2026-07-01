from __future__ import annotations

import tkinter
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import customtkinter as ctk
from tkinter import messagebox

from app.core.browser import open_file, open_url
from app.core.version import APP_NAME, APP_VERSION
from app.platforms.base import LiveStatus, platform_display_name
from app.ui import theme as theme_module
from app.ui.decor import load_decor_image
from app.ui.streamer_editor import StreamerEditor
from app.ui.theme import (
    BG,
    BG_CARD,
    BG_ELEVATED,
    BG_SOFT,
    BORDER,
    BUTTON_STYLE,
    BUTTON_HEIGHT,
    BUTTON_WIDTH,
    CREAM,
    DANGER,
    GLOW_BORDER,
    PINK,
    PINK_DEEP,
    SECONDARY_BUTTON_STYLE,
    SMALL_BUTTON_WIDTH,
    SOFT_GLOW,
    STAR,
    TEXT,
    TEXT_MUTED,
    apply_theme,
    apply_window_typography,
    font_tuple,
    ui_font,
)


def _sync_theme_globals() -> None:
    globals().update(theme_module.legacy_theme_values())


class MainWindow(ctk.CTk):
    def __init__(
        self,
        *,
        callbacks: dict[str, Callable[..., Any]],
        log_file: Path,
        app_icon_file: Path | None = None,
        decor_dir: Path | None = None,
    ) -> None:
        apply_theme()
        _sync_theme_globals()
        super().__init__()
        apply_window_typography(self)
        self.callbacks = callbacks
        self.log_file = log_file
        self.app_icon_file = app_icon_file
        self.decor_dir = decor_dir
        self.logger = logging.getLogger("stream_popup_notifier")
        self.streamers: list[dict[str, Any]] = []
        self.statuses: dict[str, LiveStatus] = {}
        self.check_results: dict[str, dict[str, Any]] = {}
        self.cards: dict[str, StreamerCard] = {}
        self.empty_frame: ctk.CTkFrame | None = None
        self.empty_decor_image: ctk.CTkImage | None = None
        self.notifications_paused = False
        self._last_global_check_at: str | None = None
        self._last_global_check_failed = False
        self.title(APP_NAME)
        self.geometry("980x700")
        self.minsize(900, 600)
        self.configure(fg_color=BG)
        self._apply_window_icon()
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self._build()

    def apply_runtime_theme(self) -> None:
        apply_theme()
        _sync_theme_globals()
        for child in self.winfo_children():
            child.destroy()
        self.cards.clear()
        self.empty_frame = None
        self.empty_decor_image = None
        self.configure(fg_color=BG)
        self._build()
        self.set_data(
            self.streamers,
            self.statuses,
            self.check_results,
            self._last_global_check_at,
            self._last_global_check_failed,
            self.notifications_paused,
        )

    def _apply_window_icon(self) -> None:
        if not self.app_icon_file or not self.app_icon_file.exists():
            return
        try:
            self.iconbitmap(str(self.app_icon_file))
        except tkinter.TclError:
            pass

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(24, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=f"☁ {APP_NAME}",
            text_color=PINK,
            font=ui_font(26, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text=f"{APP_VERSION}  ゆめふわ配信通知",
            text_color=TEXT_MUTED,
            font=ui_font(13),
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.grid(row=0, column=1, rowspan=2, sticky="e")
        header_actions.grid_columnconfigure((0, 1, 2), weight=0)

        self.pause_button = ctk.CTkButton(
            header_actions,
            text="通知一時停止",
            width=150,
            height=BUTTON_HEIGHT,
            command=lambda: self.callbacks["toggle_pause"](),
            **SECONDARY_BUTTON_STYLE,
        )
        self.pause_button.grid(row=0, column=0, padx=(0, 8), sticky="e")
        ctk.CTkButton(
            header_actions,
            text="ログ",
            width=SMALL_BUTTON_WIDTH,
            height=BUTTON_HEIGHT,
            command=self.open_log_window,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=8, sticky="e")
        ctk.CTkButton(
            header_actions,
            text="完全終了",
            width=112,
            height=BUTTON_HEIGHT,
            command=self.request_shutdown,
            fg_color=BG_ELEVATED,
            hover_color=DANGER,
            text_color=TEXT,
            corner_radius=16,
            font=font_tuple(13, "bold"),
        ).grid(row=0, column=2, padx=(8, 0), sticky="e")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=32, pady=(6, 14))
        toolbar.grid_columnconfigure((0, 1, 2), weight=0)
        toolbar.grid_columnconfigure(3, weight=1)

        ctk.CTkButton(
            toolbar,
            text="配信者を追加",
            width=BUTTON_WIDTH + 18,
            height=BUTTON_HEIGHT,
            command=self.open_add_streamer,
            **BUTTON_STYLE,
        ).grid(row=0, column=0, padx=(0, 10))
        ctk.CTkButton(
            toolbar,
            text="今すぐチェック",
            width=BUTTON_WIDTH + 18,
            height=BUTTON_HEIGHT,
            command=lambda: self.callbacks["check_now"](),
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=(0, 10))
        ctk.CTkButton(
            toolbar,
            text="設定",
            width=BUTTON_WIDTH,
            height=BUTTON_HEIGHT,
            command=lambda: self.callbacks["open_settings"](),
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=2, padx=(0, 10))

        status_bar = ctk.CTkFrame(
            self,
            fg_color=BG_SOFT,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        status_bar.pack(fill="x", padx=32, pady=(0, 14))
        status_bar.grid_columnconfigure(0, weight=1)
        status_bar.grid_columnconfigure(1, weight=0)

        self.message_label = ctk.CTkLabel(
            status_bar,
            text="準備できました",
            text_color=TEXT_MUTED,
            anchor="w",
            font=ui_font(13),
        )
        self.message_label.grid(row=0, column=0, sticky="ew", padx=(16, 8), pady=10)
        self.global_check_label = ctk.CTkLabel(
            status_bar,
            text="最後の全体チェック: 未実行",
            text_color=TEXT_MUTED,
            anchor="e",
            font=ui_font(13),
        )
        self.global_check_label.grid(row=0, column=1, sticky="e", padx=(8, 16), pady=10)

        self.list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=BG,
            label_text="配信者一覧",
            label_fg_color=theme_module.get_theme().section_header,
            label_text_color=theme_module.get_theme().section_header_text,
            label_font=font_tuple(14, "bold"),
        )
        self.list_frame.pack(fill="both", expand=True, padx=32, pady=(0, 26))
        self.list_frame.grid_columnconfigure(0, weight=1)

    def set_data(
        self,
        streamers: list[dict[str, Any]],
        statuses: dict[str, LiveStatus] | None = None,
        check_results: dict[str, dict[str, Any]] | None = None,
        last_global_check_at: str | None = None,
        last_global_check_failed: bool = False,
        notifications_paused: bool | None = None,
    ) -> None:
        self.streamers = streamers
        if statuses is not None:
            self.statuses = statuses
        if check_results is not None:
            self.check_results = check_results
        self._last_global_check_at = last_global_check_at
        self._last_global_check_failed = last_global_check_failed
        if last_global_check_at:
            checked_text = self._format_time(last_global_check_at)
            suffix = " / 一部失敗" if last_global_check_failed else ""
            self.global_check_label.configure(
                text=f"最後の全体チェック: {checked_text}{suffix}",
                text_color=DANGER if last_global_check_failed else TEXT_MUTED,
            )
        if notifications_paused is not None:
            self.notifications_paused = notifications_paused
            self.pause_button.configure(
                text="通知再開" if notifications_paused else "通知一時停止"
            )
        self.refresh_streamers()

    def refresh_streamers(self) -> None:
        if not self.streamers:
            for card in self.cards.values():
                card.destroy()
            self.cards.clear()
            if not self.empty_frame:
                self.empty_frame = ctk.CTkFrame(
                    self.list_frame,
                    fg_color=BG_CARD,
                    corner_radius=24,
                    border_width=1,
                    border_color=GLOW_BORDER,
                )
                active_theme = theme_module.get_theme()
                self.empty_decor_image = None
                if active_theme.use_decor:
                    self.empty_decor_image = load_decor_image(
                        self.decor_dir,
                        size=(128, 72),
                        logger=self.logger,
                        preferred_names=("kumo_Sm.png", "kumo01.png", "kumo_kado.png"),
                    )
                if self.empty_decor_image:
                    ctk.CTkLabel(
                        self.empty_frame,
                        text="",
                        image=self.empty_decor_image,
                    ).pack(padx=28, pady=(24, 4))
                ctk.CTkLabel(
                    self.empty_frame,
                    text="まだ配信者が登録されていません",
                    text_color=TEXT,
                    font=ui_font(21, "bold"),
                ).pack(padx=28, pady=((28 if not self.empty_decor_image else 8), 6))
                ctk.CTkLabel(
                    self.empty_frame,
                    text=(
                        "「配信者を追加」から登録できます。\n"
                        "まずは設定画面でAPI情報を保存してください。"
                    ),
                    text_color=TEXT_MUTED,
                    wraplength=560,
                    justify="center",
                    font=ui_font(13),
                ).pack(padx=28, pady=(0, 8))
                ctk.CTkLabel(
                    self.empty_frame,
                    text="✦",
                    text_color=STAR,
                    font=ui_font(18, "bold"),
                ).pack(padx=28, pady=(0, 26))
            self.empty_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=24)
            return

        if self.empty_frame:
            self.empty_frame.grid_forget()

        sorted_streamers = sorted(self.streamers, key=self._streamer_sort_key)
        live_ids = {streamer.get("id", "") for streamer in sorted_streamers}
        for streamer_id, card in list(self.cards.items()):
            if streamer_id not in live_ids:
                card.destroy()
                self.cards.pop(streamer_id, None)

        for row, streamer in enumerate(sorted_streamers):
            streamer_id = streamer.get("id", "")
            status = self.statuses.get(streamer_id)
            check_result = self.check_results.get(streamer_id, {})
            card = self.cards.get(streamer_id)
            if not card:
                card = StreamerCard(
                    self.list_frame,
                    on_edit=self.open_edit_streamer,
                    on_delete=self.delete_streamer,
                    on_open=lambda s: open_url(self._streamer_url(s)),
                )
                self.cards[streamer_id] = card
            card.update_data(streamer=streamer, status=status, check_result=check_result)
            card.grid(row=row, column=0, sticky="ew", padx=8, pady=8)

    def _streamer_sort_key(self, streamer: dict[str, Any]) -> tuple[int, str]:
        streamer_id = streamer.get("id", "")
        enabled = bool(streamer.get("enabled", True))
        status = self.statuses.get(streamer_id)
        check_result = self.check_results.get(streamer_id, {})
        is_failed = check_result.get("status") == "failed"
        is_live = enabled and not is_failed and bool(status and status.is_live)
        favorite = bool(streamer.get("favorite", False))
        if is_live:
            group = 0
        elif enabled and favorite:
            group = 1
        elif enabled:
            group = 2
        else:
            group = 3
        name = str(
            streamer.get("display_name")
            or streamer.get("slug")
            or streamer.get("channel_id")
            or streamer.get("screen_id")
            or streamer.get("user_path")
            or ""
        ).lower()
        return group, name

    def _streamer_url(self, streamer: dict[str, Any]) -> str:
        platform = streamer.get("platform", "kick")
        if platform == "youtube":
            channel_id = streamer.get("channel_id", "")
            return f"https://www.youtube.com/channel/{channel_id}/live"
        if platform == "twitcasting":
            screen_id = streamer.get("screen_id", "")
            return f"https://twitcasting.tv/{screen_id}"
        if platform == "whowatch":
            user_path = streamer.get("user_path", "")
            return f"https://whowatch.tv/profile/{user_path}"
        return f"https://kick.com/{streamer.get('slug', '')}"

    def _format_time(self, value: str) -> str:
        try:
            parsed = datetime.fromisoformat(value)
            return parsed.astimezone().strftime("%H:%M")
        except ValueError:
            return "--:--"

    def set_message(self, message: str, *, error: bool = False) -> None:
        self.message_label.configure(text=message, text_color=DANGER if error else TEXT_MUTED)

    def show_info(self, message: str) -> None:
        messagebox.showinfo("お知らせ", message, parent=self)

    def show_error(self, message: str) -> None:
        messagebox.showerror("エラー", message, parent=self)

    def show_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def hide_to_tray(self) -> None:
        self.withdraw()
        self.set_message("ウィンドウを閉じてもトレイで監視を続けます。")

    def request_shutdown(self) -> None:
        if messagebox.askyesno(
            "完全終了",
            "監視を停止してアプリを完全終了しますか？",
            parent=self,
        ):
            self.callbacks["shutdown"]()

    def open_add_streamer(self) -> None:
        StreamerEditor(self, on_save=self.callbacks["save_streamer"], app_icon_file=self.app_icon_file)

    def open_edit_streamer(self, streamer: dict[str, Any]) -> None:
        StreamerEditor(
            self,
            streamer=streamer,
            on_save=self.callbacks["save_streamer"],
            app_icon_file=self.app_icon_file,
        )

    def delete_streamer(self, streamer: dict[str, Any]) -> None:
        name = streamer.get("display_name") or streamer.get("slug")
        if messagebox.askyesno("削除", f"{name} を削除しますか？", parent=self):
            self.callbacks["delete_streamer"](streamer.get("id"))

    def open_log_window(self) -> None:
        LogWindow(self, self.log_file)


class StreamerCard(ctk.CTkFrame):
    def __init__(
        self,
        master: tkinter.Misc,
        *,
        on_edit: Callable[[dict[str, Any]], None],
        on_delete: Callable[[dict[str, Any]], None],
        on_open: Callable[[dict[str, Any]], None],
    ) -> None:
        _sync_theme_globals()
        super().__init__(
            master,
            fg_color=BG_CARD,
            corner_radius=22,
            border_width=1,
            border_color=BORDER,
        )
        self.streamer: dict[str, Any] = {}
        self.status: LiveStatus | None = None
        self.check_result: dict[str, Any] = {}
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_open = on_open
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, minsize=150)
        self.grid_columnconfigure(3, minsize=238)

        self.favorite_label = ctk.CTkLabel(
            self,
            text="★",
            text_color=STAR,
            font=ui_font(28, "bold"),
            width=40,
        )
        self.favorite_label.grid(row=0, column=0, rowspan=3, padx=(18, 8), pady=18, sticky="n")

        self.name_label = ctk.CTkLabel(
            self,
            text="",
            text_color=TEXT,
            anchor="w",
            font=ui_font(18, "bold"),
        )
        self.name_label.grid(row=0, column=1, sticky="ew", padx=(8, 10), pady=(18, 4))

        self.meta_row = ctk.CTkFrame(self, fg_color="transparent")
        self.meta_row.grid(row=1, column=1, sticky="ew", padx=(8, 10), pady=(0, 5))
        self.meta_row.grid_columnconfigure(1, weight=1)
        self.platform_label = ctk.CTkLabel(
            self.meta_row,
            text="Kick",
            text_color="#111111",
            fg_color=PINK,
            corner_radius=12,
            width=88,
            height=26,
            font=font_tuple(12, "bold"),
        )
        self.platform_label.grid(row=0, column=0, padx=(0, 10), sticky="w")
        self.slug_label = ctk.CTkLabel(
            self.meta_row,
            text="",
            text_color=TEXT_MUTED,
            anchor="w",
            font=ui_font(12),
        )
        self.slug_label.grid(row=0, column=1, sticky="ew")

        self.memo_label = ctk.CTkLabel(
            self,
            text="",
            text_color=theme_module.get_theme().memo_text,
            anchor="w",
            font=ui_font(12),
        )
        self.memo_label.grid(row=2, column=1, sticky="ew", padx=(8, 10), pady=(0, 18))

        status_frame = ctk.CTkFrame(self, fg_color="transparent")
        status_frame.grid(row=0, column=2, rowspan=3, sticky="e", padx=(8, 12), pady=16)
        status_frame.grid_columnconfigure(0, weight=1)
        self.check_label = ctk.CTkLabel(
            status_frame,
            text="最終確認 未確認",
            text_color=TEXT_MUTED,
            anchor="e",
            width=134,
            font=ui_font(12),
        )
        self.check_label.grid(row=0, column=0, sticky="e", pady=(2, 10))

        self.badge_label = ctk.CTkLabel(
            status_frame,
            text="",
            text_color="#111111",
            fg_color=SOFT_GLOW,
            corner_radius=13,
            width=112,
            height=30,
            font=font_tuple(12, "bold"),
        )
        self.badge_label.grid(row=1, column=0, sticky="e")

        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.grid(row=0, column=3, rowspan=3, sticky="e", padx=(0, 16), pady=16)
        action_frame.grid_columnconfigure((0, 1, 2), weight=0)

        ctk.CTkButton(
            action_frame,
            text="開く",
            width=72,
            height=36,
            command=self._open,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=0, padx=(0, 8), sticky="e")
        ctk.CTkButton(
            action_frame,
            text="編集",
            width=72,
            height=36,
            command=self._edit,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=(0, 8), sticky="e")
        ctk.CTkButton(
            action_frame,
            text="削除",
            width=72,
            height=36,
            command=self._delete,
            fg_color=theme_module.get_theme().delete_button,
            hover_color=theme_module.get_theme().delete_hover,
            text_color=TEXT,
            corner_radius=16,
            font=font_tuple(13, "bold"),
        ).grid(row=0, column=2, sticky="e")

    def update_data(
        self,
        *,
        streamer: dict[str, Any],
        status: LiveStatus | None,
        check_result: dict[str, Any],
    ) -> None:
        self.streamer = streamer
        self.status = status
        self.check_result = check_result
        favorite = bool(streamer.get("favorite", False))
        self.favorite_label.configure(
            text="★" if favorite else "☆",
            text_color=STAR if favorite else TEXT_MUTED,
        )
        name = streamer.get("display_name") or streamer.get("slug", "unknown")
        platform = streamer.get("platform", "kick")
        identifier = self._display_identifier(streamer)
        memo = str(streamer.get("memo") or "").strip()
        if len(memo) > 46:
            memo = memo[:45] + "..."
        self.name_label.configure(text=name)
        platform_name = platform_display_name(platform)
        platform_fg, platform_text_color = self._platform_colors(platform)
        self.platform_label.configure(
            text=platform_name,
            fg_color=platform_fg,
            text_color=platform_text_color,
        )
        self.slug_label.configure(text=identifier)
        self.memo_label.configure(
            text=memo or "メモなし",
            text_color=theme_module.get_theme().memo_text if memo else TEXT_MUTED,
        )
        status_text, status_color, status_text_color = self._status_badge()
        self.badge_label.configure(
            text=status_text,
            fg_color=status_color,
            text_color=status_text_color,
        )
        check_text, check_color = self._check_text()
        self.check_label.configure(text=check_text, text_color=check_color)
        is_failed = self.check_result.get("status") == "failed"
        enabled = bool(streamer.get("enabled", True))
        is_live = bool(enabled and not is_failed and status and status.is_live)
        is_idle = bool(enabled and not is_failed and status and not status.is_live)
        self.configure(
            fg_color=(
                theme_module.get_theme().live_card
                if is_live
                else theme_module.get_theme().idle_card
                if is_idle
                else BG_CARD
            ),
            border_width=2 if is_live else 1,
            border_color=GLOW_BORDER if is_live else BORDER,
        )

    def _open(self) -> None:
        self.on_open(self.streamer)

    def _edit(self) -> None:
        self.on_edit(self.streamer)

    def _delete(self) -> None:
        self.on_delete(self.streamer)

    def _status_badge(self) -> tuple[str, str, str]:
        if not self.streamer.get("enabled", True):
            color, text = theme_module.status_badge_colors("disabled")
            return "無効", color, text
        if self.check_result.get("status") == "failed":
            label = str(self.check_result.get("status_label") or "確認失敗")
            color, text = self._failure_badge_color(label)
            return label[:8], color, text
        if self.status and self.status.is_live:
            color, text = theme_module.status_badge_colors("live")
            return "配信中", color, text
        if self.status and not self.status.is_live:
            color, text = theme_module.status_badge_colors("idle")
            return "配信なし", color, text
        color, text = theme_module.status_badge_colors("idle")
        return "おやすみ中", color, text

    def _display_identifier(self, streamer: dict[str, Any]) -> str:
        platform = streamer.get("platform", "kick")
        if platform == "youtube":
            channel_id = str(streamer.get("channel_id", ""))
            if len(channel_id) > 18:
                channel_id = f"{channel_id[:10]}...{channel_id[-6:]}"
            return f"YouTube ID: {channel_id}"
        if platform == "twitcasting":
            return f"twitcasting.tv/{streamer.get('screen_id', '')}"
        if platform == "whowatch":
            return f"whowatch.tv/{streamer.get('user_path', '')}"
        return f"kick.com/{streamer.get('slug', '')}"

    def _platform_colors(self, platform: str) -> tuple[str, str]:
        return theme_module.platform_badge_colors(platform)

    def _failure_badge_color(self, label: str) -> tuple[str, str]:
        if label in {"APIキー未設定", "Token未設定"}:
            return theme_module.status_badge_colors("warning")
        if label in {"クォータ超過", "制限中"}:
            return theme_module.status_badge_colors("error")
        if label in {"通信エラー"}:
            return theme_module.status_badge_colors("rate")
        if label in {"ID確認"}:
            return theme_module.status_badge_colors("unknown")
        return theme_module.status_badge_colors("error")

    def _check_text(self) -> tuple[str, str]:
        if self.check_result.get("status") == "failed":
            return "最終確認 失敗", DANGER
        checked_at = self.check_result.get("checked_at")
        if not checked_at:
            return "最終確認 未確認", TEXT_MUTED
        try:
            parsed = datetime.fromisoformat(str(checked_at))
            return f"最終確認 {parsed.astimezone().strftime('%H:%M')}", TEXT_MUTED
        except ValueError:
            return "最終確認 --:--", TEXT_MUTED


class LogWindow(ctk.CTkToplevel):
    def __init__(self, master: tkinter.Misc, log_file: Path) -> None:
        _sync_theme_globals()
        super().__init__(master)
        apply_window_typography(self)
        self.log_file = log_file
        self.title("ログ")
        self.configure(fg_color=BG)
        self.geometry("760x520")
        self.transient(master)
        self._build()
        self.refresh()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(18, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text="最新ログ",
            text_color=TEXT,
            font=ui_font(22, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            header,
            text="更新",
            width=90,
            command=self.refresh,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=6)
        ctk.CTkButton(
            header,
            text="ログファイルを開く",
            width=150,
            command=lambda: open_file(self.log_file),
            **BUTTON_STYLE,
        ).grid(row=0, column=2, padx=(6, 0))

        self.textbox = ctk.CTkTextbox(self, fg_color=BG_SOFT, text_color=TEXT, wrap="none")
        self.textbox.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    def refresh(self) -> None:
        try:
            text = self.log_file.read_text(encoding="utf-8")
        except OSError:
            text = "ログファイルを読み込めませんでした。"
        lines = text.splitlines()[-300:]
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", "\n".join(lines) or "ログはまだありません。")
        self.textbox.configure(state="disabled")
