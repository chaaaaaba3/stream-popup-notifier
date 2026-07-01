from __future__ import annotations

import sys
import threading
import uuid
import asyncio
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from queue import Empty, Queue
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.audio import NotificationSoundPlayer
from app.core.logger import register_secret_value, setup_logging
from app.core.secrets import SecretStore
from app.core.scheduler import MonitorScheduler
from app.core.single_instance import SingleInstanceLock
from app.core.storage import JsonStorage
from app.core.state import StateStore
from app.notify.native import NativeNotifier
from app.notify.popup import PopupNotifier
from app.platforms.base import (
    LiveStatus,
    ProviderAuthError,
    ProviderError,
    ProviderNetworkError,
    ProviderRateLimitError,
)
from app.platforms.kick import KickProvider
from app.platforms.twitcasting import TwitCastingProvider
from app.platforms.whowatch import WhowatchProvider
from app.platforms.youtube import YouTubeProvider
from app.tray.tray_app import TrayApp
from app.ui.main_window import MainWindow
from app.ui.settings_window import SettingsWindow
from app.ui.theme import active_theme_label, set_active_theme


MANUAL_CHECK_COOLDOWN_SECONDS = 15


def _log_storage_repairs(storage: JsonStorage, logger: Any) -> None:
    for path, backup_path in storage.repair_events:
        if backup_path:
            logger.warning(
                "JSONファイルを初期化しました path=%s backup=%s",
                path,
                backup_path,
            )
        else:
            logger.warning("JSONファイルを初期化しました path=%s", path)
    storage.repair_events.clear()


class AppController:
    def __init__(self) -> None:
        self.storage = JsonStorage()
        self.storage.ensure_files()
        self.logger = setup_logging(self.storage.paths.log_file)
        self._log_storage_repairs()
        self.config = self.storage.load_config()
        set_active_theme(str(self.config.get("theme", "yumefuwa")))
        self._log_storage_repairs()
        self.state = StateStore(self.storage)
        self.statuses: dict[str, LiveStatus] = {}
        self.check_results: dict[str, dict[str, Any]] = {}
        self.last_global_check_at: str | None = None
        self.last_global_check_failed = False
        self._checking = threading.Lock()
        self._shutting_down = False
        self._ui_thread = threading.current_thread()
        self._ui_queue: Queue[Callable[[], None]] = Queue()
        self._last_manual_check_requested_at: datetime | None = None

        self.secret_store = SecretStore(self.config["kick"]["service_name"])
        self.youtube_secret_store = SecretStore(self.config["youtube"]["service_name"])
        self.twitcasting_secret_store = SecretStore(self.config["twitcasting"]["service_name"])
        self._sync_youtube_saved_state()
        self._sync_twitcasting_saved_state()
        self._register_saved_secrets_for_redaction()
        self.kick_provider = KickProvider(self.config["kick"], self.secret_store, self.logger)
        self.youtube_provider = YouTubeProvider(
            self.config["youtube"],
            self.youtube_secret_store,
            self.logger,
        )
        self.twitcasting_provider = TwitCastingProvider(
            self.config["twitcasting"],
            self.twitcasting_secret_store,
            self.logger,
        )
        self.whowatch_provider = WhowatchProvider(
            self.config["whowatch"],
            self.logger,
        )
        self.providers = {
            "kick": self.kick_provider,
            "youtube": self.youtube_provider,
            "twitcasting": self.twitcasting_provider,
            "whowatch": self.whowatch_provider,
        }

        callbacks = {
            "check_now": self.check_now,
            "toggle_pause": self.toggle_pause,
            "open_settings": self.open_settings,
            "save_streamer": self.save_streamer,
            "delete_streamer": self.delete_streamer,
            "shutdown": self.shutdown,
        }
        self.window = MainWindow(
            callbacks=callbacks,
            log_file=self.storage.paths.log_file,
            app_icon_file=self.storage.paths.app_icon_file,
            decor_dir=self.storage.paths.decor_dir,
        )
        self.native_notifier = NativeNotifier(
            self.logger,
            app_icon_file=self.storage.paths.app_icon_file,
        )
        self.sound_player = NotificationSoundPlayer(self.storage.paths, self.logger)
        self.popup_notifier = PopupNotifier(
            self.window,
            self.logger,
            default_thumbnail_path=self.storage.paths.default_thumbnail_file,
            decor_dir=self.storage.paths.decor_dir,
            position_getter=lambda: str(self.config.get("popup_position", "bottom_right")),
            on_popup_shown=self._on_custom_popup_shown,
        )
        self.scheduler = MonitorScheduler(
            int(self.config.get("check_interval_seconds", 60)),
            self._check_all_streamers,
            self.logger,
        )
        self.tray = TrayApp(self, self.logger, icon_file=self.storage.paths.app_icon_file)
        self.window.after(50, self._drain_ui_queue)

    def _log_storage_repairs(self) -> None:
        _log_storage_repairs(self.storage, self.logger)

    def run(self) -> None:
        self.refresh_window()
        self.scheduler.start()
        self.tray.start()
        if bool(self.config.get("first_run", False)):
            self.window.after(400, self.open_settings)
        self.window.mainloop()

    def refresh_window(self) -> None:
        self.call_ui(
            lambda: self.window.set_data(
                self._load_streamers(),
                self.statuses,
                self.check_results,
                self.last_global_check_at,
                self.last_global_check_failed,
                bool(self.config.get("notifications_paused", False)),
            ),
        )

    def _load_streamers(self) -> list[dict[str, Any]]:
        streamers = self.storage.load_streamers()
        self._log_storage_repairs()
        return streamers

    def call_ui(self, callback: Callable[[], None]) -> None:
        if self._shutting_down and threading.current_thread() is not self._ui_thread:
            return
        if threading.current_thread() is self._ui_thread:
            callback()
            return
        self._ui_queue.put(callback)

    def _drain_ui_queue(self) -> None:
        while True:
            try:
                callback = self._ui_queue.get_nowait()
            except Empty:
                break
            try:
                callback()
            except Exception:
                self.logger.exception("UI処理で予期しないエラーが発生しました")
            if self._shutting_down:
                while True:
                    try:
                        self._ui_queue.get_nowait()
                    except Empty:
                        break
                break
        if not self._shutting_down:
            self.window.after(50, self._drain_ui_queue)

    def show_main_window(self) -> None:
        self.call_ui(self.window.show_window)

    def check_now(self) -> None:
        now = datetime.now(timezone.utc)
        if self._last_manual_check_requested_at:
            elapsed = (now - self._last_manual_check_requested_at).total_seconds()
            if elapsed < MANUAL_CHECK_COOLDOWN_SECONDS:
                remaining = max(1, int(MANUAL_CHECK_COOLDOWN_SECONDS - elapsed))
                self.logger.info(
                    "今すぐチェックの連打を抑制しました remaining_seconds=%s",
                    remaining,
                )
                self.call_ui(
                    lambda: self.window.set_message(
                        f"YouTube APIクォータ保護のため、あと{remaining}秒ほど待ってください。",
                        error=True,
                    )
                )
                return
        self._last_manual_check_requested_at = now
        self.call_ui(lambda: self.window.set_message("今すぐチェックします..."))
        self.scheduler.trigger_now()

    def is_notifications_paused(self) -> bool:
        return bool(self.config.get("notifications_paused", False))

    def toggle_pause(self) -> None:
        def apply_toggle() -> None:
            paused = not bool(self.config.get("notifications_paused", False))
            self.config["notifications_paused"] = paused
            self.storage.save_config(self.config)
            self.refresh_window()
            self.tray.refresh()
            message = "通知を一時停止しました。" if paused else "通知を再開しました。"
            self.window.set_message(message)

        self.call_ui(apply_toggle)

    def open_settings(self) -> None:
        def show() -> None:
            self.window.show_window()
            SettingsWindow(
                self.window,
                config=self.storage.load_config(),
                secrets=self.secret_store,
                youtube_secrets=self.youtube_secret_store,
                twitcasting_secrets=self.twitcasting_secret_store,
                on_save=self.save_config,
                on_delete_kick_credentials=self.delete_kick_credentials,
                on_delete_youtube_api_key=self.delete_youtube_api_key,
                on_delete_twitcasting_access_token=self.delete_twitcasting_access_token,
                test_kick_api=self.test_kick_api_connection,
                test_youtube_api=self.test_youtube_api_connection,
                test_twitcasting_api=self.test_twitcasting_api_connection,
                notify_native=self.native_notifier.notify,
                notify_popup=self.notify_test_popup,
                app_icon_file=self.storage.paths.app_icon_file,
                decor_dir=self.storage.paths.decor_dir,
            )

        self.call_ui(show)

    def save_config(self, config: dict[str, Any]) -> None:
        previous_theme = str(self.config.get("theme", "yumefuwa"))
        self.config = config
        set_active_theme(str(self.config.get("theme", "yumefuwa")))
        self.secret_store = SecretStore(self.config["kick"]["service_name"])
        self.youtube_secret_store = SecretStore(self.config["youtube"]["service_name"])
        self.twitcasting_secret_store = SecretStore(self.config["twitcasting"]["service_name"])
        self._sync_youtube_saved_state()
        self._sync_twitcasting_saved_state()
        self.storage.save_config(self.config)
        self._register_saved_secrets_for_redaction()
        self.kick_provider.config = self.config["kick"]
        self.kick_provider.secrets = self.secret_store
        self.kick_provider.clear_cached_token()
        self.youtube_provider.config = self.config["youtube"]
        self.youtube_provider.secrets = self.youtube_secret_store
        self.twitcasting_provider.config = self.config["twitcasting"]
        self.twitcasting_provider.secrets = self.twitcasting_secret_store
        self.whowatch_provider.config = self.config["whowatch"]
        self.scheduler.set_interval(int(self.config.get("check_interval_seconds", 60)))
        self.window.apply_runtime_theme()
        self.refresh_window()
        if str(self.config.get("theme", "yumefuwa")) != previous_theme:
            self.window.set_message(
                f"設定を保存しました。テーマを「{active_theme_label()}」に変更しました。"
            )
        else:
            self.window.set_message("設定を保存しました。")
        self.tray.refresh()

    def _sync_youtube_saved_state(self) -> None:
        youtube = self.config.setdefault("youtube", {})
        key_name = str(youtube.get("api_key_key", "youtube_api_key"))
        youtube["api_key_saved"] = bool(self.youtube_secret_store.get(key_name))

    def _sync_twitcasting_saved_state(self) -> None:
        twitcasting = self.config.setdefault("twitcasting", {})
        key_name = str(twitcasting.get("access_token_key", "twitcasting_access_token"))
        twitcasting["access_token_saved"] = bool(
            self.twitcasting_secret_store.get(key_name)
        )

    def _register_saved_secrets_for_redaction(self) -> None:
        kick = self.config.get("kick", {})
        for key in [
            str(kick.get("client_id_key", "kick_client_id")),
            str(kick.get("client_secret_key", "kick_client_secret")),
        ]:
            register_secret_value(self.secret_store.get(key))
        youtube = self.config.get("youtube", {})
        register_secret_value(
            self.youtube_secret_store.get(str(youtube.get("api_key_key", "youtube_api_key")))
        )
        twitcasting = self.config.get("twitcasting", {})
        register_secret_value(
            self.twitcasting_secret_store.get(
                str(twitcasting.get("access_token_key", "twitcasting_access_token"))
            )
        )

    def delete_kick_credentials(self) -> None:
        kick = self.config.get("kick", {})
        self.secret_store.delete(str(kick.get("client_id_key", "kick_client_id")))
        self.secret_store.delete(str(kick.get("client_secret_key", "kick_client_secret")))
        self.kick_provider.clear_cached_token()
        self.window.set_message("Kick APIの保存済み情報を削除しました。")

    def delete_youtube_api_key(self) -> None:
        youtube = self.config.get("youtube", {})
        self.youtube_secret_store.delete(str(youtube.get("api_key_key", "youtube_api_key")))
        youtube["api_key_saved"] = False
        self.storage.save_config(self.config)
        self.window.set_message("YouTube APIキーを削除しました。")

    def delete_twitcasting_access_token(self) -> None:
        twitcasting = self.config.get("twitcasting", {})
        self.twitcasting_secret_store.delete(
            str(twitcasting.get("access_token_key", "twitcasting_access_token"))
        )
        twitcasting["access_token_saved"] = False
        self.storage.save_config(self.config)
        self.window.set_message("TwitCasting Access Tokenを削除しました。")

    def test_kick_api_connection(self) -> tuple[bool, str]:
        try:
            asyncio.run(self.kick_provider.test_connection())
        except ProviderAuthError as exc:
            self.logger.warning("Kick API接続テスト 認証エラー: %s", exc)
            return False, exc.user_message
        except ProviderNetworkError as exc:
            self.logger.warning("Kick API接続テスト 通信エラー: %s", exc)
            return False, exc.user_message
        except ProviderError as exc:
            self.logger.warning("Kick API接続テスト エラー: %s", exc)
            return False, exc.user_message
        except Exception:
            self.logger.exception("Kick API接続テストで予期しないエラーが発生しました")
            return False, "Kick API接続テストで予期しないエラーが発生しました。"
        return True, "Kick APIに接続できました"

    def test_youtube_api_connection(self) -> tuple[bool, str]:
        try:
            asyncio.run(self.youtube_provider.test_connection())
        except ProviderAuthError as exc:
            self.logger.warning("YouTube API接続テスト 認証エラー: %s", exc)
            return False, exc.user_message
        except ProviderNetworkError as exc:
            self.logger.warning("YouTube API接続テスト 通信エラー: %s", exc)
            return False, exc.user_message
        except ProviderError as exc:
            self.logger.warning("YouTube API接続テスト エラー: %s", exc)
            return False, exc.user_message
        except Exception:
            self.logger.exception("YouTube API接続テストで予期しないエラーが発生しました")
            return False, "YouTube API接続テストで予期しないエラーが発生しました。"
        return True, "YouTube APIに接続できました"

    def test_twitcasting_api_connection(self) -> tuple[bool, str]:
        try:
            asyncio.run(self.twitcasting_provider.test_connection())
        except ProviderAuthError as exc:
            self.logger.warning("TwitCasting API接続テスト 認証エラー: %s", exc)
            return False, exc.user_message
        except ProviderNetworkError as exc:
            self.logger.warning("TwitCasting API接続テスト 通信エラー: %s", exc)
            return False, exc.user_message
        except ProviderError as exc:
            self.logger.warning("TwitCasting API接続テスト エラー: %s", exc)
            return False, exc.user_message
        except Exception:
            self.logger.exception("TwitCasting API接続テストで予期しないエラーが発生しました")
            return False, "TwitCasting API接続テストで予期しないエラーが発生しました。"
        return True, "TwitCasting APIに接続できました"

    def open_log_window(self) -> None:
        self.call_ui(self.window.open_log_window)

    def notify_test_popup(
        self,
        status: LiveStatus,
        sound_enabled: bool,
        popup_position: str | None = None,
    ) -> None:
        self.popup_notifier.notify(
            status,
            sound_enabled=sound_enabled,
            popup_position=popup_position,
        )

    def save_streamer(
        self,
        streamer_id: str | None,
        platform: str,
        identifier: str,
        display_name: str,
        enabled: bool,
        favorite: bool,
        memo: str,
    ) -> bool:
        platform = platform if platform in self.providers else "kick"
        provider = self.providers[platform]
        resolution_warning = ""
        auto_display_name = ""
        try:
            if platform == "youtube":
                resolution = asyncio.run(self.youtube_provider.resolve_channel(identifier))
                normalized_identifier = resolution.channel_id
                auto_display_name = resolution.title or ""
                resolution_warning = resolution.warning or ""
            else:
                normalized_identifier = provider.normalize_identifier(identifier)
        except ValueError as exc:
            self.logger.warning(
                "配信者ID入力エラー platform=%s error=%s",
                platform,
                exc,
            )
            self.window.show_error(str(exc))
            return False
        except ProviderAuthError as exc:
            self.logger.warning("配信者登録 認証エラー platform=%s error=%s", platform, exc)
            self.window.show_error(exc.user_message)
            return False
        except ProviderNetworkError as exc:
            self.logger.warning("配信者登録 通信エラー platform=%s error=%s", platform, exc)
            self.window.show_error(exc.user_message)
            return False
        except ProviderRateLimitError as exc:
            self.logger.warning("配信者登録 レート制限 platform=%s error=%s", platform, exc)
            self.window.show_error(exc.user_message)
            return False
        except ProviderError as exc:
            self.logger.warning("配信者登録 エラー platform=%s error=%s", platform, exc)
            self.window.show_error(exc.user_message)
            return False

        saved_display_name = display_name or auto_display_name or normalized_identifier

        streamers = self._load_streamers()
        now = datetime.now(timezone.utc).isoformat()
        for streamer in streamers:
            same_id = streamer_id and streamer.get("id") == streamer_id
            duplicate_identifier = (
                streamer.get("platform", "kick") == platform
                and self._streamer_identifier(streamer) == normalized_identifier
            )
            if duplicate_identifier and not same_id:
                self.window.show_error("この配信者はすでに登録されています。")
                return False

        if streamer_id:
            for streamer in streamers:
                if streamer.get("id") == streamer_id:
                    streamer.update(
                        {
                            "platform": platform,
                            "slug": normalized_identifier if platform == "kick" else "",
                            "channel_id": normalized_identifier if platform == "youtube" else "",
                            "screen_id": normalized_identifier if platform == "twitcasting" else "",
                            "user_path": normalized_identifier if platform == "whowatch" else "",
                            "display_name": saved_display_name,
                            "enabled": enabled,
                            "favorite": favorite,
                            "memo": memo,
                            "updated_at": now,
                        }
                    )
                    break
        else:
            streamers.append(
                {
                    "id": str(uuid.uuid4()),
                    "platform": platform,
                    "slug": normalized_identifier if platform == "kick" else "",
                    "channel_id": normalized_identifier if platform == "youtube" else "",
                    "screen_id": normalized_identifier if platform == "twitcasting" else "",
                    "user_path": normalized_identifier if platform == "whowatch" else "",
                    "display_name": saved_display_name,
                    "enabled": enabled,
                    "favorite": favorite,
                    "memo": memo,
                    "created_at": now,
                    "updated_at": now,
                }
            )

        self.storage.save_streamers(streamers)
        self.refresh_window()
        message = "配信者を保存しました。"
        if platform == "youtube" and not display_name and auto_display_name:
            message = f"配信者を保存しました。表示名に「{auto_display_name}」を使いました。"
        if resolution_warning:
            message = f"{message} {resolution_warning}"
        self.window.set_message(message)
        return True

    def _streamer_identifier(self, streamer: dict[str, Any]) -> str:
        platform = streamer.get("platform", "kick")
        if platform == "youtube":
            return str(streamer.get("channel_id") or "")
        if platform == "twitcasting":
            return str(streamer.get("screen_id") or "")
        if platform == "whowatch":
            return str(streamer.get("user_path") or "")
        return str(streamer.get("slug") or "")

    def delete_streamer(self, streamer_id: str) -> None:
        streamers = [
            streamer
            for streamer in self._load_streamers()
            if streamer.get("id") != streamer_id
        ]
        self.statuses.pop(streamer_id, None)
        self.check_results.pop(streamer_id, None)
        self.storage.save_streamers(streamers)
        self.refresh_window()
        self.window.set_message("配信者を削除しました。")

    async def _check_all_streamers(self) -> None:
        if self._shutting_down:
            return
        if not self._checking.acquire(blocking=False):
            self.logger.info("前回のチェックが続いているためスキップしました")
            return
        try:
            await self._perform_check()
        finally:
            self._checking.release()

    async def _perform_check(self) -> None:
        streamers = [s for s in self._load_streamers() if s.get("enabled", True)]
        self.last_global_check_at = datetime.now(timezone.utc).isoformat()
        self.last_global_check_failed = False
        if not streamers:
            self.refresh_window()
            self.call_ui(lambda: self.window.set_message("登録済み配信者はまだありません。"))
            return

        self.logger.info("配信チェックを開始します 対象=%s", len(streamers))
        errors: list[str] = []
        for streamer in streamers:
            platform = streamer.get("platform", "kick")
            provider = self.providers.get(platform)
            if not provider:
                continue

            try:
                status = await provider.check_live(streamer)
            except ProviderError as exc:
                self._mark_check_failed(streamer, exc.user_message, exc.status_label)
                self.logger.warning(
                    "配信チェック失敗 platform=%s identifier=%s error=%s",
                    platform,
                    self._streamer_identifier(streamer),
                    exc,
                )
                errors.append(exc.user_message)
                continue
            except Exception:
                self._mark_check_failed(streamer, "予期しないエラー", "確認失敗")
                self.logger.exception("配信チェックで予期しないエラーが発生しました")
                errors.append("配信チェックで予期しないエラーが発生しました。")
                continue

            streamer_key = str(streamer.get("id"))
            self.statuses[streamer_key] = status
            self.check_results[streamer_key] = {
                "status": "ok",
                "checked_at": status.checked_at,
                "message": "",
            }
            self.logger.info(
                "配信チェック結果 platform=%s streamer=%s live=%s",
                status.platform,
                status.streamer_name,
                status.is_live,
            )
            if status.is_live:
                self._maybe_notify(status)

        if self._shutting_down:
            return
        self.refresh_window()
        if errors:
            self.call_ui(lambda: self.window.set_message(errors[-1], error=True))
        else:
            self.call_ui(lambda: self.window.set_message("チェックが完了しました。"))

    def _mark_check_failed(
        self,
        streamer: dict[str, Any],
        message: str,
        status_label: str = "確認失敗",
    ) -> None:
        streamer_key = str(streamer.get("id"))
        self.last_global_check_failed = True
        self.check_results[streamer_key] = {
            "status": "failed",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "message": message,
            "status_label": status_label,
        }

    def _maybe_notify(self, status: LiveStatus) -> None:
        if not status.live_id:
            return
        if self.config.get("notifications_paused", False):
            return
        last_live_id = self.state.last_notified(status.platform, status.streamer_id)
        self._log_storage_repairs()
        if last_live_id == status.live_id:
            return
        self.native_notifier.notify(status)
        self.call_ui(lambda: self.popup_notifier.notify(status))
        self.state.mark_notified(status.platform, status.streamer_id, status.live_id)
        self._log_storage_repairs()
        self.logger.info(
            "配信開始通知を送信しました platform=%s streamer=%s",
            status.platform,
            status.streamer_name,
        )

    def _on_custom_popup_shown(self, sound_enabled: bool | None = None) -> None:
        self.sound_player.play(self.config, enabled_override=sound_enabled)

    def shutdown(self) -> None:
        self.call_ui(self._shutdown_on_ui_thread)

    def _shutdown_on_ui_thread(self) -> None:
        if self._shutting_down:
            return
        self._shutting_down = True
        self.logger.info("完全終了を開始しました")
        try:
            self.scheduler.stop()
            self.logger.info("監視ループを停止しました")
        except Exception:
            self.logger.exception("監視スケジューラー停止中にエラーが発生しました")
        try:
            self.tray.stop()
            self.logger.info("トレイを停止しました")
        except Exception:
            self.logger.exception("システムトレイ停止中にエラーが発生しました")
        try:
            self.window.quit()
            self.window.destroy()
            self.logger.info("GUIを終了しました")
        finally:
            self.logger.info("完全終了しました")


def main() -> None:
    if "--self-check" in sys.argv:
        raise SystemExit(run_self_check())

    instance_lock = SingleInstanceLock()
    if not instance_lock.acquire():
        return
    try:
        controller = AppController()
        controller.run()
    finally:
        instance_lock.release()


def run_self_check() -> int:
    storage = JsonStorage()
    storage.ensure_files()
    logger = setup_logging(storage.paths.log_file)
    _log_storage_repairs(storage, logger)
    storage.load_config()
    storage.load_streamers()
    storage.load_state()
    _log_storage_repairs(storage, logger)
    logger.info("セルフチェックが完了しました root=%s", storage.paths.root)
    return 0


if __name__ == "__main__":
    main()
