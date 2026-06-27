from __future__ import annotations

import threading
import tkinter
from collections.abc import Callable

import customtkinter as ctk
from tkinter import messagebox

from app.core.secrets import SecretStore
from app.platforms.base import LiveStatus
from app.ui.theme import BG, BG_SOFT, BUTTON_STYLE, SECONDARY_BUTTON_STYLE, TEXT, YELLOW


class SettingsWindow(ctk.CTkToplevel):
    def __init__(
        self,
        master: tkinter.Misc,
        *,
        config: dict,
        secrets: SecretStore,
        youtube_secrets: SecretStore,
        twitcasting_secrets: SecretStore,
        on_save: Callable[[dict], None],
        on_delete_kick_credentials: Callable[[], None],
        on_delete_youtube_api_key: Callable[[], None],
        on_delete_twitcasting_access_token: Callable[[], None],
        test_kick_api: Callable[[], tuple[bool, str]],
        test_youtube_api: Callable[[], tuple[bool, str]],
        test_twitcasting_api: Callable[[], tuple[bool, str]],
        notify_native: Callable[[LiveStatus], None],
        notify_popup: Callable[[LiveStatus, bool], None],
    ) -> None:
        super().__init__(master)
        self.config = config
        self.secrets = secrets
        self.youtube_secrets = youtube_secrets
        self.twitcasting_secrets = twitcasting_secrets
        self.on_save = on_save
        self.on_delete_kick_credentials = on_delete_kick_credentials
        self.on_delete_youtube_api_key = on_delete_youtube_api_key
        self.on_delete_twitcasting_access_token = on_delete_twitcasting_access_token
        self.test_kick_api = test_kick_api
        self.test_youtube_api = test_youtube_api
        self.test_twitcasting_api = test_twitcasting_api
        self.notify_native = notify_native
        self.notify_popup = notify_popup
        self.title("設定")
        self.configure(fg_color=BG)
        self.geometry("560x650")
        self.minsize(540, 560)
        self.transient(master)

        kick = self.config.get("kick", {})
        self.interval_var = tkinter.IntVar(value=int(self.config.get("check_interval_seconds", 60)))
        self.first_run_var = tkinter.BooleanVar(value=bool(self.config.get("first_run", False)))
        self.sound_enabled_var = tkinter.BooleanVar(
            value=bool(self.config.get("notification_sound_enabled", False))
        )
        self.client_id_var = tkinter.StringVar()
        self.client_secret_var = tkinter.StringVar()
        self.youtube_api_key_var = tkinter.StringVar()
        self.twitcasting_access_token_var = tkinter.StringVar()
        self.has_client_id = bool(self.secrets.get(str(kick.get("client_id_key", "kick_client_id"))))
        self.has_client_secret = bool(
            self.secrets.get(str(kick.get("client_secret_key", "kick_client_secret")))
        )
        youtube = self.config.get("youtube", {})
        self.has_youtube_api_key = bool(
            self.youtube_secrets.get(str(youtube.get("api_key_key", "youtube_api_key")))
        )
        twitcasting = self.config.get("twitcasting", {})
        self.has_twitcasting_access_token = bool(
            self.twitcasting_secrets.get(
                str(twitcasting.get("access_token_key", "twitcasting_access_token"))
            )
        )
        self.edit_credentials = not (self.has_client_id and self.has_client_secret)
        self.edit_youtube_api_key = not self.has_youtube_api_key
        self.edit_twitcasting_access_token = not self.has_twitcasting_access_token
        self.client_id_status_label: ctk.CTkLabel | None = None
        self.client_secret_status_label: ctk.CTkLabel | None = None
        self.credentials_edit_frame: ctk.CTkFrame | None = None
        self.change_button: ctk.CTkButton | None = None
        self.connection_test_button: ctk.CTkButton | None = None
        self.connection_status_label: ctk.CTkLabel | None = None
        self.credentials_note_label: ctk.CTkLabel | None = None
        self.youtube_status_label: ctk.CTkLabel | None = None
        self.youtube_edit_frame: ctk.CTkFrame | None = None
        self.youtube_change_button: ctk.CTkButton | None = None
        self.youtube_test_button: ctk.CTkButton | None = None
        self.youtube_status_message_label: ctk.CTkLabel | None = None
        self.youtube_note_label: ctk.CTkLabel | None = None
        self.twitcasting_status_label: ctk.CTkLabel | None = None
        self.twitcasting_edit_frame: ctk.CTkFrame | None = None
        self.twitcasting_change_button: ctk.CTkButton | None = None
        self.twitcasting_test_button: ctk.CTkButton | None = None
        self.twitcasting_status_message_label: ctk.CTkLabel | None = None
        self.twitcasting_note_label: ctk.CTkLabel | None = None

        self._build()

    def _build(self) -> None:
        self._build_footer()

        container = ctk.CTkScrollableFrame(self, fg_color=BG)
        container.pack(fill="both", expand=True, padx=14, pady=(14, 6), side="top")

        ctk.CTkLabel(
            container,
            text="設定",
            text_color=TEXT,
            font=ctk.CTkFont(size=26, weight="bold"),
        ).pack(anchor="w", padx=8, pady=(4, 12))

        interval_card = self._card(container)
        ctk.CTkLabel(
            interval_card,
            text="チェック間隔",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(16, 4))

        self.interval_label = ctk.CTkLabel(
            interval_card,
            text=f"{self.interval_var.get()} 秒",
            text_color=YELLOW,
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self.interval_label.pack(anchor="w", padx=18, pady=(0, 4))

        ctk.CTkSlider(
            interval_card,
            from_=30,
            to=300,
            number_of_steps=270,
            variable=self.interval_var,
            command=self._on_interval_change,
            progress_color="#FF8FC7",
            button_color=YELLOW,
        ).pack(fill="x", padx=18, pady=(8, 16))

        kick_card = self._card(container)
        ctk.CTkLabel(
            kick_card,
            text="Kick API設定",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(16, 10))

        self.client_id_status_label = ctk.CTkLabel(
            kick_card,
            text="",
            text_color=TEXT,
            anchor="w",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.client_id_status_label.pack(fill="x", padx=18, pady=(0, 4))

        self.client_secret_status_label = ctk.CTkLabel(
            kick_card,
            text="",
            text_color=TEXT,
            anchor="w",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.client_secret_status_label.pack(fill="x", padx=18, pady=(0, 10))

        action_row = ctk.CTkFrame(kick_card, fg_color="transparent")
        action_row.pack(fill="x", padx=18, pady=(0, 10))
        action_row.grid_columnconfigure((0, 1), weight=1, uniform="kick_actions")
        self.change_button = ctk.CTkButton(
            action_row,
            text="変更する",
            command=self._toggle_credentials_editor,
            **SECONDARY_BUTTON_STYLE,
        )
        self.change_button.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.connection_test_button = ctk.CTkButton(
            action_row,
            text="接続テスト",
            command=self._run_connection_test,
            **SECONDARY_BUTTON_STYLE,
        )
        self.connection_test_button.grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self.credentials_edit_frame = ctk.CTkFrame(kick_card, fg_color="transparent")
        ctk.CTkLabel(
            self.credentials_edit_frame,
            text="新しいClient ID",
            text_color=TEXT,
        ).pack(anchor="w", pady=(2, 4))
        ctk.CTkEntry(
            self.credentials_edit_frame,
            textvariable=self.client_id_var,
            placeholder_text="変更するときだけ入力",
            height=36,
        ).pack(fill="x")

        ctk.CTkLabel(
            self.credentials_edit_frame,
            text="新しいClient Secret",
            text_color=TEXT,
        ).pack(anchor="w", pady=(12, 4))
        ctk.CTkEntry(
            self.credentials_edit_frame,
            textvariable=self.client_secret_var,
            placeholder_text="変更するときだけ入力",
            show="*",
            height=36,
        ).pack(fill="x")

        self.credentials_note_label = ctk.CTkLabel(
            kick_card,
            text="秘密情報は再表示しません。変更するときだけ新しい値を入力してください。空欄で保存しても既存の保存値は消しません。",
            text_color="#CFCFCF",
            wraplength=460,
        )
        self.credentials_note_label.pack(anchor="w", padx=18, pady=(10, 8))

        self.connection_status_label = ctk.CTkLabel(
            kick_card,
            text="",
            text_color="#CFCFCF",
            wraplength=460,
            justify="left",
        )
        self.connection_status_label.pack(anchor="w", padx=18, pady=(0, 8))

        ctk.CTkButton(
            kick_card,
            text="保存済み情報を削除",
            command=self._delete_saved_credentials,
            fg_color="#3A3A3A",
            hover_color="#FF4D6D",
            text_color=TEXT,
            corner_radius=14,
        ).pack(fill="x", padx=18, pady=(0, 16))
        self._refresh_credential_status()
        self._set_credentials_editor_visible(self.edit_credentials)

        youtube_card = self._card(container)
        ctk.CTkLabel(
            youtube_card,
            text="YouTube API設定",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(16, 10))

        self.youtube_status_label = ctk.CTkLabel(
            youtube_card,
            text="",
            text_color=TEXT,
            anchor="w",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.youtube_status_label.pack(fill="x", padx=18, pady=(0, 10))

        youtube_action_row = ctk.CTkFrame(youtube_card, fg_color="transparent")
        youtube_action_row.pack(fill="x", padx=18, pady=(0, 10))
        youtube_action_row.grid_columnconfigure((0, 1), weight=1, uniform="youtube_actions")
        self.youtube_change_button = ctk.CTkButton(
            youtube_action_row,
            text="変更する",
            command=self._toggle_youtube_editor,
            **SECONDARY_BUTTON_STYLE,
        )
        self.youtube_change_button.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.youtube_test_button = ctk.CTkButton(
            youtube_action_row,
            text="接続テスト",
            command=self._run_youtube_connection_test,
            **SECONDARY_BUTTON_STYLE,
        )
        self.youtube_test_button.grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self.youtube_edit_frame = ctk.CTkFrame(youtube_card, fg_color="transparent")
        ctk.CTkLabel(
            self.youtube_edit_frame,
            text="新しいYouTube APIキー",
            text_color=TEXT,
        ).pack(anchor="w", pady=(2, 4))
        ctk.CTkEntry(
            self.youtube_edit_frame,
            textvariable=self.youtube_api_key_var,
            placeholder_text="変更するときだけ入力",
            show="*",
            height=36,
        ).pack(fill="x")

        self.youtube_note_label = ctk.CTkLabel(
            youtube_card,
            text=(
                "YouTube APIキーは再表示しません。空欄で保存しても既存の保存値は消しません。"
                " YouTubeチェックとハンドルURL登録はAPIクォータを消費するため、短い間隔や連続チェックは控えめがおすすめです。"
            ),
            text_color="#CFCFCF",
            wraplength=460,
        )
        self.youtube_note_label.pack(anchor="w", padx=18, pady=(10, 8))

        self.youtube_status_message_label = ctk.CTkLabel(
            youtube_card,
            text="",
            text_color="#CFCFCF",
            wraplength=460,
            justify="left",
        )
        self.youtube_status_message_label.pack(anchor="w", padx=18, pady=(0, 8))

        ctk.CTkButton(
            youtube_card,
            text="保存済み情報を削除",
            command=self._delete_youtube_api_key,
            fg_color="#3A3A3A",
            hover_color="#FF4D6D",
            text_color=TEXT,
            corner_radius=14,
        ).pack(fill="x", padx=18, pady=(0, 16))
        self._refresh_youtube_status()
        self._set_youtube_editor_visible(self.edit_youtube_api_key)

        twitcasting_card = self._card(container)
        ctk.CTkLabel(
            twitcasting_card,
            text="TwitCasting API設定",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(16, 10))

        self.twitcasting_status_label = ctk.CTkLabel(
            twitcasting_card,
            text="",
            text_color=TEXT,
            anchor="w",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.twitcasting_status_label.pack(fill="x", padx=18, pady=(0, 10))

        twitcasting_action_row = ctk.CTkFrame(twitcasting_card, fg_color="transparent")
        twitcasting_action_row.pack(fill="x", padx=18, pady=(0, 10))
        twitcasting_action_row.grid_columnconfigure((0, 1), weight=1, uniform="twitcasting_actions")
        self.twitcasting_change_button = ctk.CTkButton(
            twitcasting_action_row,
            text="変更する",
            command=self._toggle_twitcasting_editor,
            **SECONDARY_BUTTON_STYLE,
        )
        self.twitcasting_change_button.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.twitcasting_test_button = ctk.CTkButton(
            twitcasting_action_row,
            text="接続テスト",
            command=self._run_twitcasting_connection_test,
            **SECONDARY_BUTTON_STYLE,
        )
        self.twitcasting_test_button.grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self.twitcasting_edit_frame = ctk.CTkFrame(twitcasting_card, fg_color="transparent")
        ctk.CTkLabel(
            self.twitcasting_edit_frame,
            text="新しいAccess Token",
            text_color=TEXT,
        ).pack(anchor="w", pady=(2, 4))
        ctk.CTkEntry(
            self.twitcasting_edit_frame,
            textvariable=self.twitcasting_access_token_var,
            placeholder_text="変更するときだけ入力",
            show="*",
            height=36,
        ).pack(fill="x")

        self.twitcasting_note_label = ctk.CTkLabel(
            twitcasting_card,
            text="TwitCasting Access Tokenは再表示しません。空欄で保存しても既存の保存値は消しません。",
            text_color="#CFCFCF",
            wraplength=460,
        )
        self.twitcasting_note_label.pack(anchor="w", padx=18, pady=(10, 8))

        self.twitcasting_status_message_label = ctk.CTkLabel(
            twitcasting_card,
            text="",
            text_color="#CFCFCF",
            wraplength=460,
            justify="left",
        )
        self.twitcasting_status_message_label.pack(anchor="w", padx=18, pady=(0, 8))

        ctk.CTkButton(
            twitcasting_card,
            text="保存済み情報を削除",
            command=self._delete_twitcasting_access_token,
            fg_color="#3A3A3A",
            hover_color="#FF4D6D",
            text_color=TEXT,
            corner_radius=14,
        ).pack(fill="x", padx=18, pady=(0, 16))
        self._refresh_twitcasting_status()
        self._set_twitcasting_editor_visible(self.edit_twitcasting_access_token)

        misc_card = self._card(container)
        ctk.CTkSwitch(
            misc_card,
            text="次回起動時も設定画面を表示する",
            variable=self.first_run_var,
            progress_color="#FF8FC7",
            button_color=YELLOW,
            text_color=TEXT,
        ).pack(anchor="w", padx=18, pady=(16, 8))

        ctk.CTkSwitch(
            misc_card,
            text="通知音を鳴らす",
            variable=self.sound_enabled_var,
            progress_color="#FF8FC7",
            button_color=YELLOW,
            text_color=TEXT,
        ).pack(anchor="w", padx=18, pady=(8, 8))

        ctk.CTkButton(
            misc_card,
            text="通知テスト",
            command=self._test_notification,
            **SECONDARY_BUTTON_STYLE,
        ).pack(fill="x", padx=18, pady=(10, 16))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        footer.pack(fill="x", side="bottom", padx=14, pady=(0, 14))
        footer.grid_columnconfigure((0, 1), weight=1, uniform="settings_footer")

        ctk.CTkButton(
            footer,
            text="保存",
            command=self._save,
            height=42,
            **BUTTON_STYLE,
        ).grid(row=0, column=0, padx=(0, 8), sticky="ew")
        ctk.CTkButton(
            footer,
            text="キャンセル",
            command=self.destroy,
            height=42,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=(8, 0), sticky="ew")

    def _card(self, parent: ctk.CTkBaseClass) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=BG_SOFT, corner_radius=18)
        card.pack(fill="x", padx=8, pady=8)
        return card

    def _on_interval_change(self, _: float) -> None:
        value = int(self.interval_var.get())
        self.interval_label.configure(text=f"{value} 秒")

    def _refresh_credential_status(self) -> None:
        self.has_client_id = bool(
            self.secrets.get(str(self.config.get("kick", {}).get("client_id_key", "kick_client_id")))
        )
        self.has_client_secret = bool(
            self.secrets.get(
                str(self.config.get("kick", {}).get("client_secret_key", "kick_client_secret"))
            )
        )
        if self.client_id_status_label:
            self.client_id_status_label.configure(
                text=f"Client ID：{'保存済み' if self.has_client_id else '未保存'}",
                text_color=YELLOW if self.has_client_id else "#FF8FA3",
            )
        if self.client_secret_status_label:
            self.client_secret_status_label.configure(
                text=f"Client Secret：{'保存済み' if self.has_client_secret else '未保存'}",
                text_color=YELLOW if self.has_client_secret else "#FF8FA3",
            )

    def _toggle_credentials_editor(self) -> None:
        self._set_credentials_editor_visible(not self.edit_credentials)

    def _set_credentials_editor_visible(self, visible: bool) -> None:
        self.edit_credentials = visible
        if not self.credentials_edit_frame:
            return
        if visible:
            pack_options = {"fill": "x", "padx": 18, "pady": (0, 8)}
            if self.credentials_note_label:
                self.credentials_edit_frame.pack(**pack_options, before=self.credentials_note_label)
            else:
                self.credentials_edit_frame.pack(**pack_options)
        else:
            self.credentials_edit_frame.pack_forget()
        if self.change_button:
            self.change_button.configure(text="変更欄を隠す" if visible else "変更する")

    def _run_connection_test(self) -> None:
        if self.connection_test_button:
            self.connection_test_button.configure(state="disabled", text="テスト中...")
        if self.connection_status_label:
            self.connection_status_label.configure(
                text="Kick APIへ接続テスト中です...",
                text_color="#CFCFCF",
            )

        def worker() -> None:
            ok, message = self.test_kick_api()
            self.after(0, lambda: self._finish_connection_test(ok, message))

        threading.Thread(target=worker, name="kick-api-test", daemon=True).start()

    def _finish_connection_test(self, ok: bool, message: str) -> None:
        if self.connection_test_button:
            self.connection_test_button.configure(state="normal", text="接続テスト")
        if self.connection_status_label:
            self.connection_status_label.configure(
                text=message,
                text_color=YELLOW if ok else "#FF8FA3",
            )
        self._refresh_credential_status()

    def _delete_saved_credentials(self) -> None:
        if not messagebox.askyesno(
            "保存済み情報を削除",
            "保存済みのKick Client ID / Client Secretを削除しますか？",
            parent=self,
        ):
            return
        self.on_delete_kick_credentials()
        self.client_id_var.set("")
        self.client_secret_var.set("")
        self._refresh_credential_status()
        self._set_credentials_editor_visible(True)
        if self.connection_status_label:
            self.connection_status_label.configure(
                text="保存済みのKick API情報を削除しました。",
                text_color="#CFCFCF",
            )

    def _refresh_youtube_status(self) -> None:
        youtube = self.config.setdefault("youtube", {})
        self.has_youtube_api_key = bool(
            self.youtube_secrets.get(str(youtube.get("api_key_key", "youtube_api_key")))
        )
        youtube["api_key_saved"] = self.has_youtube_api_key
        if self.youtube_status_label:
            self.youtube_status_label.configure(
                text=f"YouTube APIキー：{'保存済み' if self.has_youtube_api_key else '未保存'}",
                text_color=YELLOW if self.has_youtube_api_key else "#FF8FA3",
            )

    def _toggle_youtube_editor(self) -> None:
        self._set_youtube_editor_visible(not self.edit_youtube_api_key)

    def _set_youtube_editor_visible(self, visible: bool) -> None:
        self.edit_youtube_api_key = visible
        if not self.youtube_edit_frame:
            return
        if visible:
            pack_options = {"fill": "x", "padx": 18, "pady": (0, 8)}
            if self.youtube_note_label:
                self.youtube_edit_frame.pack(**pack_options, before=self.youtube_note_label)
            else:
                self.youtube_edit_frame.pack(**pack_options)
        else:
            self.youtube_edit_frame.pack_forget()
        if self.youtube_change_button:
            self.youtube_change_button.configure(text="変更欄を隠す" if visible else "変更する")

    def _run_youtube_connection_test(self) -> None:
        if self.youtube_test_button:
            self.youtube_test_button.configure(state="disabled", text="テスト中...")
        if self.youtube_status_message_label:
            self.youtube_status_message_label.configure(
                text="YouTube APIへ接続テスト中です...",
                text_color="#CFCFCF",
            )

        def worker() -> None:
            ok, message = self.test_youtube_api()
            self.after(0, lambda: self._finish_youtube_connection_test(ok, message))

        threading.Thread(target=worker, name="youtube-api-test", daemon=True).start()

    def _finish_youtube_connection_test(self, ok: bool, message: str) -> None:
        if self.youtube_test_button:
            self.youtube_test_button.configure(state="normal", text="接続テスト")
        if self.youtube_status_message_label:
            self.youtube_status_message_label.configure(
                text=message,
                text_color=YELLOW if ok else "#FF8FA3",
            )
        self._refresh_youtube_status()

    def _delete_youtube_api_key(self) -> None:
        if not messagebox.askyesno(
            "保存済み情報を削除",
            "保存済みのYouTube APIキーを削除しますか？",
            parent=self,
        ):
            return
        self.on_delete_youtube_api_key()
        self.youtube_api_key_var.set("")
        self._refresh_youtube_status()
        self._set_youtube_editor_visible(True)
        if self.youtube_status_message_label:
            self.youtube_status_message_label.configure(
                text="保存済みのYouTube APIキーを削除しました。",
                text_color="#CFCFCF",
            )

    def _refresh_twitcasting_status(self) -> None:
        twitcasting = self.config.setdefault("twitcasting", {})
        self.has_twitcasting_access_token = bool(
            self.twitcasting_secrets.get(
                str(twitcasting.get("access_token_key", "twitcasting_access_token"))
            )
        )
        twitcasting["access_token_saved"] = self.has_twitcasting_access_token
        if self.twitcasting_status_label:
            self.twitcasting_status_label.configure(
                text=(
                    "TwitCasting Access Token："
                    f"{'保存済み' if self.has_twitcasting_access_token else '未保存'}"
                ),
                text_color=YELLOW if self.has_twitcasting_access_token else "#FF8FA3",
            )

    def _toggle_twitcasting_editor(self) -> None:
        self._set_twitcasting_editor_visible(not self.edit_twitcasting_access_token)

    def _set_twitcasting_editor_visible(self, visible: bool) -> None:
        self.edit_twitcasting_access_token = visible
        if not self.twitcasting_edit_frame:
            return
        if visible:
            pack_options = {"fill": "x", "padx": 18, "pady": (0, 8)}
            if self.twitcasting_note_label:
                self.twitcasting_edit_frame.pack(**pack_options, before=self.twitcasting_note_label)
            else:
                self.twitcasting_edit_frame.pack(**pack_options)
        else:
            self.twitcasting_edit_frame.pack_forget()
        if self.twitcasting_change_button:
            self.twitcasting_change_button.configure(
                text="変更欄を隠す" if visible else "変更する"
            )

    def _run_twitcasting_connection_test(self) -> None:
        if self.twitcasting_test_button:
            self.twitcasting_test_button.configure(state="disabled", text="テスト中...")
        if self.twitcasting_status_message_label:
            self.twitcasting_status_message_label.configure(
                text="TwitCasting APIへ接続テスト中です...",
                text_color="#CFCFCF",
            )

        def worker() -> None:
            ok, message = self.test_twitcasting_api()
            self.after(0, lambda: self._finish_twitcasting_connection_test(ok, message))

        threading.Thread(target=worker, name="twitcasting-api-test", daemon=True).start()

    def _finish_twitcasting_connection_test(self, ok: bool, message: str) -> None:
        if self.twitcasting_test_button:
            self.twitcasting_test_button.configure(state="normal", text="接続テスト")
        if self.twitcasting_status_message_label:
            self.twitcasting_status_message_label.configure(
                text=message,
                text_color=YELLOW if ok else "#FF8FA3",
            )
        self._refresh_twitcasting_status()

    def _delete_twitcasting_access_token(self) -> None:
        if not messagebox.askyesno(
            "保存済み情報を削除",
            "保存済みのTwitCasting Access Tokenを削除しますか？",
            parent=self,
        ):
            return
        self.on_delete_twitcasting_access_token()
        self.twitcasting_access_token_var.set("")
        self._refresh_twitcasting_status()
        self._set_twitcasting_editor_visible(True)
        if self.twitcasting_status_message_label:
            self.twitcasting_status_message_label.configure(
                text="保存済みのTwitCasting Access Tokenを削除しました。",
                text_color="#CFCFCF",
            )

    def _save(self) -> None:
        self.config["check_interval_seconds"] = int(self.interval_var.get())
        self.config["first_run"] = bool(self.first_run_var.get())
        self.config["notification_sound_enabled"] = bool(self.sound_enabled_var.get())
        kick = self.config.setdefault("kick", {})
        service_name = str(kick.get("service_name", "stream-popup-notifier"))
        secret_store = SecretStore(service_name)

        client_id = self.client_id_var.get().strip()
        client_secret = self.client_secret_var.get().strip()
        if client_id:
            secret_store.set(str(kick.get("client_id_key", "kick_client_id")), client_id)
        if client_secret:
            secret_store.set(str(kick.get("client_secret_key", "kick_client_secret")), client_secret)

        youtube = self.config.setdefault("youtube", {})
        youtube_service_name = str(youtube.get("service_name", "stream-popup-notifier"))
        youtube_secret_store = SecretStore(youtube_service_name)
        youtube_api_key = self.youtube_api_key_var.get().strip()
        if youtube_api_key:
            youtube_secret_store.set(str(youtube.get("api_key_key", "youtube_api_key")), youtube_api_key)
        youtube["api_key_saved"] = bool(
            youtube_secret_store.get(str(youtube.get("api_key_key", "youtube_api_key")))
        )

        twitcasting = self.config.setdefault("twitcasting", {})
        twitcasting_service_name = str(
            twitcasting.get("service_name", "stream-popup-notifier")
        )
        twitcasting_secret_store = SecretStore(twitcasting_service_name)
        twitcasting_access_token = self.twitcasting_access_token_var.get().strip()
        if twitcasting_access_token:
            twitcasting_secret_store.set(
                str(twitcasting.get("access_token_key", "twitcasting_access_token")),
                twitcasting_access_token,
            )
        twitcasting["access_token_saved"] = bool(
            twitcasting_secret_store.get(
                str(twitcasting.get("access_token_key", "twitcasting_access_token"))
            )
        )

        self.on_save(self.config)
        self.destroy()

    def _test_notification(self) -> None:
        status = LiveStatus(
            platform="kick",
            streamer_id="test",
            streamer_name="ふんわり配信者",
            is_live=True,
            live_id="test-live",
            title="v0.2の通知テストです",
            url="https://kick.com/",
            thumbnail_url=None,
            checked_at="",
        )
        self.notify_native(status)
        self.notify_popup(status, bool(self.sound_enabled_var.get()))
