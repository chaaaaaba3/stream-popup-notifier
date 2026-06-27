from __future__ import annotations

import tkinter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import customtkinter as ctk
from tkinter import messagebox

from app.core.browser import open_file, open_url
from app.platforms.base import LiveStatus, platform_display_name
from app.ui.streamer_editor import StreamerEditor
from app.ui.theme import (
    BG,
    BG_SOFT,
    BUTTON_STYLE,
    DANGER,
    GREEN,
    PINK,
    SECONDARY_BUTTON_STYLE,
    TEXT,
    TEXT_MUTED,
    YELLOW,
    apply_theme,
)


class MainWindow(ctk.CTk):
    def __init__(
        self,
        *,
        callbacks: dict[str, Callable[..., Any]],
        log_file: Path,
    ) -> None:
        apply_theme()
        super().__init__()
        self.callbacks = callbacks
        self.log_file = log_file
        self.streamers: list[dict[str, Any]] = []
        self.statuses: dict[str, LiveStatus] = {}
        self.check_results: dict[str, dict[str, Any]] = {}
        self.cards: dict[str, StreamerCard] = {}
        self.empty_frame: ctk.CTkFrame | None = None
        self.notifications_paused = False
        self.title("Stream Popup Notifier")
        self.geometry("940x680")
        self.minsize(840, 560)
        self.configure(fg_color=BG)
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self._build()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="★ Stream Popup Notifier",
            text_color=PINK,
            font=ctk.CTkFont(size=26, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        self.pause_button = ctk.CTkButton(
            header,
            text="通知一時停止",
            width=150,
            height=38,
            command=lambda: self.callbacks["toggle_pause"](),
            **SECONDARY_BUTTON_STYLE,
        )
        self.pause_button.grid(row=0, column=1, padx=(12, 0))
        ctk.CTkButton(
            header,
            text="完全終了",
            width=110,
            height=38,
            command=self.request_shutdown,
            fg_color="#3A3A3A",
            hover_color=DANGER,
            text_color=TEXT,
            corner_radius=14,
        ).grid(row=0, column=2, padx=(8, 0))

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=28, pady=(8, 16))
        toolbar.grid_columnconfigure((0, 1, 2), weight=0)
        toolbar.grid_columnconfigure(3, weight=1)

        ctk.CTkButton(
            toolbar,
            text="＋ 配信者追加",
            height=40,
            command=self.open_add_streamer,
            **BUTTON_STYLE,
        ).grid(row=0, column=0, padx=(0, 8))
        ctk.CTkButton(
            toolbar,
            text="今すぐチェック",
            height=40,
            command=lambda: self.callbacks["check_now"](),
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=8)
        ctk.CTkButton(
            toolbar,
            text="設定",
            height=40,
            command=lambda: self.callbacks["open_settings"](),
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=2, padx=8)
        ctk.CTkButton(
            toolbar,
            text="ログ",
            width=90,
            height=40,
            command=self.open_log_window,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=4, padx=(8, 0))

        self.message_label = ctk.CTkLabel(
            self,
            text="準備できました",
            text_color=TEXT_MUTED,
            anchor="w",
        )
        self.message_label.pack(fill="x", padx=28, pady=(0, 8))

        self.global_check_label = ctk.CTkLabel(
            self,
            text="最後の全体チェック: 未実行",
            text_color=TEXT_MUTED,
            anchor="w",
        )
        self.global_check_label.pack(fill="x", padx=28, pady=(0, 8))

        self.list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=BG,
            label_text="配信者一覧",
            label_text_color=TEXT,
        )
        self.list_frame.pack(fill="both", expand=True, padx=28, pady=(0, 26))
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
        if last_global_check_at:
            checked_text = self._format_time(last_global_check_at)
            suffix = " / 一部失敗" if last_global_check_failed else ""
            self.global_check_label.configure(
                text=f"最後の全体チェック: {checked_text}{suffix}",
                text_color="#FF8FA3" if last_global_check_failed else TEXT_MUTED,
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
                    fg_color=BG_SOFT,
                    corner_radius=18,
                    border_width=1,
                    border_color="#3A3A3A",
                )
                ctk.CTkLabel(
                    self.empty_frame,
                    text="まだ配信者が登録されていません",
                    text_color=TEXT,
                    font=ctk.CTkFont(size=20, weight="bold"),
                ).pack(padx=22, pady=(24, 6))
                ctk.CTkLabel(
                    self.empty_frame,
                    text="＋ 配信者追加ボタンからKick、YouTube、TwitCastingの配信者を追加できます。",
                    text_color=TEXT_MUTED,
                    wraplength=560,
                    justify="center",
                ).pack(padx=22, pady=(0, 24))
            self.empty_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=24)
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
            card.grid(row=row, column=0, sticky="ew", padx=8, pady=10)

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
        StreamerEditor(self, on_save=self.callbacks["save_streamer"])

    def open_edit_streamer(self, streamer: dict[str, Any]) -> None:
        StreamerEditor(self, streamer=streamer, on_save=self.callbacks["save_streamer"])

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
        super().__init__(
            master,
            fg_color=BG_SOFT,
            corner_radius=18,
            border_width=1,
            border_color="#3A3A3A",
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

        self.favorite_label = ctk.CTkLabel(
            self,
            text="★",
            text_color=YELLOW,
            font=ctk.CTkFont(size=28, weight="bold"),
            width=44,
        )
        self.favorite_label.grid(row=0, column=0, rowspan=3, padx=(16, 8), pady=16)

        self.name_label = ctk.CTkLabel(
            self,
            text="",
            text_color=TEXT,
            anchor="w",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.name_label.grid(row=0, column=1, sticky="ew", padx=8, pady=(18, 4))

        self.meta_row = ctk.CTkFrame(self, fg_color="transparent")
        self.meta_row.grid(row=1, column=1, sticky="ew", padx=8, pady=(0, 4))
        self.meta_row.grid_columnconfigure(1, weight=1)
        self.platform_label = ctk.CTkLabel(
            self.meta_row,
            text="Kick",
            text_color="#111111",
            fg_color=PINK,
            corner_radius=12,
            width=92,
            height=28,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.platform_label.grid(row=0, column=0, padx=(0, 10), sticky="w")
        self.slug_label = ctk.CTkLabel(
            self.meta_row,
            text="",
            text_color=TEXT_MUTED,
            anchor="w",
            font=ctk.CTkFont(size=12),
        )
        self.slug_label.grid(row=0, column=1, sticky="ew")

        self.memo_label = ctk.CTkLabel(
            self,
            text="",
            text_color="#F7C6DC",
            anchor="w",
        )
        self.memo_label.grid(row=2, column=1, sticky="ew", padx=8, pady=(0, 18))

        self.check_label = ctk.CTkLabel(
            self,
            text="最終確認 未確認",
            text_color=TEXT_MUTED,
            anchor="e",
            width=120,
        )
        self.check_label.grid(row=0, column=2, padx=10, pady=(18, 4), sticky="e")

        self.badge_label = ctk.CTkLabel(
            self,
            text="",
            text_color="#111111",
            fg_color=YELLOW,
            corner_radius=12,
            width=100,
            height=30,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.badge_label.grid(row=1, column=2, rowspan=2, padx=10, pady=(2, 18))

        ctk.CTkButton(
            self,
            text="開く",
            width=72,
            height=36,
            command=self._open,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=3, rowspan=3, padx=(8, 4), pady=16)
        ctk.CTkButton(
            self,
            text="編集",
            width=72,
            height=36,
            command=self._edit,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=4, rowspan=3, padx=4, pady=16)
        ctk.CTkButton(
            self,
            text="削除",
            width=72,
            height=36,
            command=self._delete,
            fg_color="#3A3A3A",
            hover_color=DANGER,
            text_color=TEXT,
            corner_radius=14,
        ).grid(row=0, column=5, rowspan=3, padx=(4, 16), pady=16)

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
            text_color=YELLOW if favorite else "#7A6A77",
        )
        name = streamer.get("display_name") or streamer.get("slug", "unknown")
        platform = streamer.get("platform", "kick")
        identifier = self._display_identifier(streamer)
        memo = str(streamer.get("memo") or "").strip()
        if len(memo) > 52:
            memo = memo[:51] + "..."
        self.name_label.configure(text=name)
        platform_name = platform_display_name(platform)
        platform_fg, platform_text_color = self._platform_colors(platform)
        self.platform_label.configure(
            text=platform_name,
            fg_color=platform_fg,
            text_color=platform_text_color,
        )
        self.slug_label.configure(text=identifier)
        self.memo_label.configure(text=memo or "メモなし", text_color="#F7C6DC" if memo else TEXT_MUTED)
        status_text, status_color, status_text_color = self._status_badge()
        self.badge_label.configure(
            text=status_text,
            fg_color=status_color,
            text_color=status_text_color,
        )
        check_text, check_color = self._check_text()
        self.check_label.configure(text=check_text, text_color=check_color)

    def _open(self) -> None:
        self.on_open(self.streamer)

    def _edit(self) -> None:
        self.on_edit(self.streamer)

    def _delete(self) -> None:
        self.on_delete(self.streamer)

    def _status_badge(self) -> tuple[str, str, str]:
        if not self.streamer.get("enabled", True):
            return "無効", "#4A4A4A", TEXT_MUTED
        if self.check_result.get("status") == "failed":
            label = str(self.check_result.get("status_label") or "確認失敗")
            color = self._failure_badge_color(label)
            return label[:8], color, TEXT
        if self.status and self.status.is_live:
            return "配信中", GREEN, "#111111"
        if self.status and not self.status.is_live:
            return "配信なし", "#3A3426", YELLOW
        return "おやすみ中", "#3A3426", YELLOW

    def _display_identifier(self, streamer: dict[str, Any]) -> str:
        platform = streamer.get("platform", "kick")
        if platform == "youtube":
            channel_id = str(streamer.get("channel_id", ""))
            if len(channel_id) > 18:
                channel_id = f"{channel_id[:10]}...{channel_id[-6:]}"
            return f"YouTube ID: {channel_id}"
        if platform == "twitcasting":
            return f"twitcasting.tv/{streamer.get('screen_id', '')}"
        return f"kick.com/{streamer.get('slug', '')}"

    def _platform_colors(self, platform: str) -> tuple[str, str]:
        if platform == "youtube":
            return "#FFE2F1", "#B4235E"
        if platform == "twitcasting":
            return "#DFF5FF", "#155E75"
        return PINK, "#111111"

    def _failure_badge_color(self, label: str) -> str:
        if label in {"APIキー未設定", "Token未設定"}:
            return "#664A1E"
        if label in {"クォータ超過", "制限中"}:
            return "#6A3A12"
        if label in {"通信エラー"}:
            return "#423F66"
        if label in {"ID確認"}:
            return "#5C2E47"
        return DANGER

    def _check_text(self) -> tuple[str, str]:
        if self.check_result.get("status") == "failed":
            return "最終確認 失敗", "#FF8FA3"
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
        super().__init__(master)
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
            font=ctk.CTkFont(size=22, weight="bold"),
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
