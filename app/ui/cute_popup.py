from __future__ import annotations

import io
import logging
import threading
import tkinter
from pathlib import Path
from urllib.parse import urlparse

import customtkinter as ctk
import httpx
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.core.browser import open_url
from app.platforms.base import LiveStatus, platform_display_name
from app.ui import theme as theme_module
from app.ui.decor import load_decor_image
from app.ui.theme import (
    BG,
    BG_CARD,
    BG_ELEVATED,
    BG_SOFT,
    BORDER,
    BUTTON_HEIGHT,
    BUTTON_STYLE,
    CREAM,
    GLOW_BORDER,
    PINK,
    PINK_DEEP,
    SECONDARY_BUTTON_STYLE,
    SOFT_GLOW,
    STAR,
    TEXT,
    TEXT_MUTED,
    apply_window_typography,
    font_tuple,
    ui_font,
)


def _sync_theme_globals() -> None:
    globals().update(theme_module.legacy_theme_values())


class CutePopup(ctk.CTkToplevel):
    WIDTH = 480
    HEIGHT = 520

    def __init__(
        self,
        master: tkinter.Misc,
        status: LiveStatus,
        default_thumbnail_path: Path | None = None,
        *,
        decor_dir: Path | None = None,
        popup_position: str = "bottom_right",
    ) -> None:
        _sync_theme_globals()
        super().__init__(master)
        apply_window_typography(self)
        self.status = status
        self.default_thumbnail_path = default_thumbnail_path
        self.decor_dir = decor_dir
        self.popup_position = popup_position
        self.logger = logging.getLogger("stream_popup_notifier")
        self.title("配信開始のお知らせ")
        self.configure(fg_color=BG)
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.after(1800, self._release_topmost)

        self._thumbnail_label: ctk.CTkLabel | None = None
        self._thumbnail_image: ctk.CTkImage | None = None
        self._decor_image: ctk.CTkImage | None = None

        self._build()
        self._position_popup()
        self._set_thumbnail(self._load_default_thumbnail())
        if status.thumbnail_url:
            self._load_thumbnail_async(status.thumbnail_url)

    def _release_topmost(self) -> None:
        try:
            if self.winfo_exists():
                self.attributes("-topmost", False)
        except tkinter.TclError:
            pass

    def _build(self) -> None:
        frame = ctk.CTkFrame(
            self,
            fg_color=BG_CARD,
            corner_radius=24,
            border_width=2,
            border_color=GLOW_BORDER,
        )
        frame.pack(fill="both", expand=True, padx=14, pady=14)

        glow = ctk.CTkFrame(
            frame,
            fg_color=BG_SOFT,
            corner_radius=20,
            border_width=1,
            border_color=BORDER,
        )
        glow.pack(fill="both", expand=True, padx=10, pady=10)

        header = ctk.CTkFrame(glow, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 6))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text="配信開始のお知らせ",
            text_color=TEXT,
            font=ui_font(18, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        active_theme = theme_module.get_theme()
        self._decor_image = None
        if active_theme.use_decor:
            self._decor_image = load_decor_image(
                self.decor_dir,
                size=(70, 50),
                logger=self.logger,
                preferred_names=("kumo_kado.png", "kumo_Sm.png", "neon_set.png"),
            )
        if self._decor_image:
            ctk.CTkLabel(header, text="", image=self._decor_image).grid(
                row=0, column=1, sticky="e", padx=(10, 0)
            )

        platform_fg, platform_text = theme_module.platform_badge_colors(self.status.platform)
        ctk.CTkLabel(
            glow,
            text=platform_display_name(self.status.platform),
            text_color=platform_text,
            fg_color=platform_fg,
            corner_radius=13,
            width=106,
            height=26,
            font=font_tuple(12, "bold"),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        self._thumbnail_label = ctk.CTkLabel(
            glow,
            text="",
            fg_color=BG,
            corner_radius=16,
            width=360,
            height=180,
            text_color=TEXT,
        )
        self._thumbnail_label.pack(padx=22, pady=(0, 10))

        ctk.CTkLabel(
            glow,
            text=self.status.streamer_name,
            text_color=TEXT,
            font=ui_font(21, "bold"),
        ).pack(padx=22, pady=(4, 3))

        title = self._short_title(self.status.title or "配信中です")
        ctk.CTkLabel(
            glow,
            text=title,
            text_color=TEXT_MUTED,
            wraplength=370,
            justify="center",
            font=ui_font(13, "bold"),
        ).pack(padx=22, pady=(0, 8))

        ctk.CTkLabel(
            glow,
            text="✦",
            text_color=TEXT_MUTED,
            font=ui_font(14),
        ).pack(padx=18, pady=(0, 4))

        button_row = ctk.CTkFrame(glow, fg_color="transparent")
        button_row.pack(fill="x", padx=20, pady=(6, 18), side="bottom")
        button_row.grid_columnconfigure((0, 1, 2), weight=1, uniform="popup_buttons")

        ctk.CTkButton(
            button_row,
            text="いますぐ見る",
            command=self._watch_now,
            height=BUTTON_HEIGHT,
            **BUTTON_STYLE,
        ).grid(row=0, column=0, padx=4, sticky="ew")
        ctk.CTkButton(
            button_row,
            text="あとで",
            command=self.destroy,
            height=BUTTON_HEIGHT,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=4, sticky="ew")
        ctk.CTkButton(
            button_row,
            text="閉じる",
            command=self.destroy,
            height=BUTTON_HEIGHT,
            fg_color=BG_ELEVATED,
            hover_color=theme_module.get_theme().secondary_hover,
            text_color=TEXT,
            corner_radius=16,
            font=font_tuple(13, "bold"),
        ).grid(row=0, column=2, padx=4, sticky="ew")

    def _watch_now(self) -> None:
        open_url(self.status.url)
        self.destroy()

    def _short_title(self, title: str) -> str:
        title = title.strip()
        if len(title) <= 76:
            return title
        return f"{title[:73]}..."

    def _position_popup(self) -> None:
        self.update_idletasks()
        width = self.WIDTH
        height = self.HEIGHT
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        position = self.popup_position
        if position not in {"bottom_right", "top_right", "bottom_left", "top_left"}:
            position = "bottom_right"

        x = 28 if position.endswith("left") else screen_width - width - 28
        y = 32 if position.startswith("top") else screen_height - height - 70
        max_x = max(20, screen_width - width - 20)
        max_y = max(20, screen_height - height - 20)
        x = min(max(20, x), max_x)
        y = min(max(20, y), max_y)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _load_thumbnail_async(self, url: str) -> None:
        thread = threading.Thread(
            target=self._download_thumbnail,
            args=(url,),
            name="thumbnail-loader",
            daemon=True,
        )
        thread.start()

    def _download_thumbnail(self, url: str) -> None:
        try:
            image = self._open_thumbnail(url)
            image.thumbnail((360, 180), Image.Resampling.LANCZOS)
        except Exception as exc:
            self.logger.warning("サムネイル取得に失敗しました url=%s error=%s", url, exc)
            self.after(0, lambda: self._set_thumbnail(self._load_default_thumbnail()))
            return
        self.after(0, self._set_thumbnail, image)

    def _open_thumbnail(self, url: str) -> Image.Image:
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"}:
            with httpx.Client(timeout=10, follow_redirects=True) as client:
                response = client.get(url)
                response.raise_for_status()
            return Image.open(io.BytesIO(response.content)).convert("RGB")

        path = Path(url)
        if parsed.scheme == "file":
            path = Path(parsed.path)
        return Image.open(path).convert("RGB")

    def _set_thumbnail(self, image: Image.Image) -> None:
        if not self._thumbnail_label.winfo_exists():
            return
        self._thumbnail_image = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
        self._thumbnail_label.configure(image=self._thumbnail_image, text="")

    def _load_default_thumbnail(self) -> Image.Image:
        if self.default_thumbnail_path and self.default_thumbnail_path.exists():
            try:
                image = Image.open(self.default_thumbnail_path).convert("RGB")
                image.thumbnail((360, 180), Image.Resampling.LANCZOS)
                return image
            except Exception as exc:
                self.logger.warning(
                    "デフォルトサムネイルの読み込みに失敗しました path=%s error=%s",
                    self.default_thumbnail_path,
                    exc,
                )
        elif self.default_thumbnail_path:
            self.logger.warning(
                "デフォルトサムネイルファイルが見つかりません path=%s",
                self.default_thumbnail_path,
            )
        return self._generate_default_thumbnail()

    def _generate_default_thumbnail(self) -> Image.Image:
        image = Image.new("RGB", (360, 180), BG)
        draw = ImageDraw.Draw(image)
        glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow)
        glow_draw.ellipse((64, -18, 296, 198), fill=(255, 143, 199, 90))
        glow_draw.ellipse((130, 18, 350, 178), fill=(200, 182, 255, 55))
        glow = glow.filter(ImageFilter.GaussianBlur(20))
        image = Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((38, 28, 322, 126), radius=28, fill=BG_CARD, outline=GLOW_BORDER, width=3)
        draw.ellipse((82, 70, 170, 142), fill="#FFF7F1")
        draw.ellipse((138, 48, 242, 142), fill="#FFF7F1")
        draw.ellipse((216, 72, 288, 142), fill="#FFF7F1")
        draw.rounded_rectangle((92, 96, 276, 146), radius=24, fill="#FFF7F1")
        draw.ellipse((146, 62, 202, 118), fill=PINK)
        draw.polygon([(184, 76), (184, 104), (212, 90)], fill="#FFFFFF")
        draw.polygon([(58, 52), (70, 78), (98, 80), (76, 96), (84, 124), (58, 108), (32, 124), (40, 96), (18, 80), (46, 78)], fill=STAR)
        draw.line((302, 50, 334, 50), fill=SOFT_GLOW, width=4)
        draw.line((318, 34, 318, 66), fill=SOFT_GLOW, width=4)
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/YuGothR.ttc", 20)
        except OSError:
            font = ImageFont.load_default()
        text = "配信スタート"
        bbox = draw.textbbox((0, 0), text, font=font)
        draw.text(((360 - (bbox[2] - bbox[0])) / 2, 150), text, fill=TEXT, font=font)
        return image
