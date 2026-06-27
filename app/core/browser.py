from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path


def open_url(url: str) -> None:
    if url:
        webbrowser.open(url, new=2)


def open_file(path: Path) -> None:
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
