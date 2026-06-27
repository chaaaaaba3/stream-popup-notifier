from __future__ import annotations

import threading

from app.core.storage import JsonStorage


class StateStore:
    def __init__(self, storage: JsonStorage) -> None:
        self._storage = storage
        self._lock = threading.RLock()

    def last_notified(self, platform: str, streamer_id: str) -> str | None:
        with self._lock:
            state = self._storage.load_state()
            value = state.get("last_notified", {}).get(self._key(platform, streamer_id))
            return str(value) if value else None

    def mark_notified(self, platform: str, streamer_id: str, live_id: str) -> None:
        with self._lock:
            state = self._storage.load_state()
            last_notified = state.setdefault("last_notified", {})
            last_notified[self._key(platform, streamer_id)] = live_id
            self._storage.save_state(state)

    def _key(self, platform: str, streamer_id: str) -> str:
        return f"{platform}:{streamer_id}"
