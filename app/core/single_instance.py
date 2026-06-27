from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes


ERROR_ALREADY_EXISTS = 183


class SingleInstanceLock:
    def __init__(self, name: str = "StreamPopupNotifier") -> None:
        self.name = name
        self._handle: int | None = None

    def acquire(self) -> bool:
        if not sys.platform.startswith("win"):
            return True

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateMutexW.restype = wintypes.HANDLE

        handle = kernel32.CreateMutexW(None, False, f"Local\\{self.name}")
        if not handle:
            return True

        self._handle = int(handle)
        if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
            self.release()
            return False
        return True

    def release(self) -> None:
        if not self._handle or not sys.platform.startswith("win"):
            self._handle = None
            return

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.CloseHandle(self._handle)
        self._handle = None
