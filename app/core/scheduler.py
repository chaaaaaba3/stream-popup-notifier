from __future__ import annotations

import asyncio
import logging
import threading
from collections.abc import Awaitable, Callable


class MonitorScheduler:
    def __init__(
        self,
        interval_seconds: int,
        on_tick: Callable[[], Awaitable[None]],
        logger: logging.Logger,
    ) -> None:
        self.interval_seconds = interval_seconds
        self._on_tick = on_tick
        self._logger = logger
        self._loop: asyncio.AbstractEventLoop | None = None
        self._wake_event: asyncio.Event | None = None
        self._stop_event: asyncio.Event | None = None
        self._thread: threading.Thread | None = None
        self._started = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(
            target=self._run_loop,
            name="stream-monitor",
            daemon=True,
        )
        self._thread.start()
        self._started.wait(timeout=5)

    def stop(self) -> None:
        if self._loop and self._stop_event:
            try:
                self._loop.call_soon_threadsafe(self._request_stop)
            except RuntimeError:
                self._logger.debug("監視スケジューラーの停止要求をスキップしました", exc_info=True)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def trigger_now(self) -> None:
        if self._loop and self._wake_event:
            self._loop.call_soon_threadsafe(self._wake_event.set)

    def set_interval(self, seconds: int) -> None:
        self.interval_seconds = max(30, min(300, int(seconds)))
        self.trigger_now()

    def _request_stop(self) -> None:
        if self._stop_event:
            self._stop_event.set()
        if self._wake_event:
            self._wake_event.set()

    def _run_loop(self) -> None:
        asyncio.run(self._runner())

    async def _runner(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._wake_event = asyncio.Event()
        self._stop_event = asyncio.Event()
        self._started.set()
        self._logger.info("監視スケジューラーを開始しました")

        while not self._stop_event.is_set():
            try:
                await asyncio.wait_for(
                    self._wake_event.wait(), timeout=self.interval_seconds
                )
                self._wake_event.clear()
            except asyncio.TimeoutError:
                pass

            if self._stop_event.is_set():
                break

            try:
                await self._on_tick()
            except Exception:
                self._logger.exception("監視ループで予期しないエラーが発生しました")

        self._logger.info("監視スケジューラーを停止しました")
