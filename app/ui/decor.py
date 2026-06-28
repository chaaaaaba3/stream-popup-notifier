from __future__ import annotations

import logging
from pathlib import Path

import customtkinter as ctk
from PIL import Image


def load_decor_image(
    decor_dir: Path | None,
    *,
    size: tuple[int, int],
    logger: logging.Logger | None = None,
    preferred_names: tuple[str, ...] = (),
) -> ctk.CTkImage | None:
    if not decor_dir or not decor_dir.exists():
        return None

    candidates: list[Path] = []
    for name in preferred_names:
        path = decor_dir / name
        if path.exists():
            candidates.append(path)
    candidates.extend(path for path in sorted(decor_dir.glob("*.png")) if path not in candidates)

    for path in candidates:
        try:
            image = Image.open(path).convert("RGBA")
            image.thumbnail(size, Image.Resampling.LANCZOS)
            return ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
        except Exception as exc:
            if logger:
                logger.warning("装飾PNGの読み込みに失敗しました path=%s error=%s", path, exc)
    return None
