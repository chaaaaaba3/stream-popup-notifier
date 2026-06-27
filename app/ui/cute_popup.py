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
from app.ui.theme import BG, BG_SOFT, BUTTON_STYLE, PINK, SECONDARY_BUTTON_STYLE, TEXT, YELLOW


class CutePopup(ctk.CTkToplevel):
    WIDTH = 440
    HEIGHT = 500

    def __init__(
        self,
        master: tkinter.Misc,
        status: LiveStatus,
        default_thumbnail_path: Path | None = None,
    ) -> None:
        super().__init__(master)
        self.status = status
        self.default_thumbnail_path = default_thumbnail_path
        self.logger = logging.getLogger("stream_popup_notifier")
        self.title("配信開始のお知らせ")
        self.configure(fg_color=BG)
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.resizable(False, False)
        self.attributes("-topmost", True)

        self._thumbnail_label: ctk.CTkLabel | None = None
        self._thumbnail_image: ctk.CTkImage | None = None

        self._build()
        self._position_near_bottom_right()
        self._set_thumbnail(self._load_default_thumbnail())
        if status.thumbnail_url:
            self._load_thumbnail_async(status.thumbnail_url)

    def _build(self) -> None:
        frame = ctk.CTkFrame(
            self,
            fg_color=BG_SOFT,
            corner_radius=22,
            border_width=2,
            border_color=PINK,
        )
        frame.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            frame,
            text=f"★ {platform_display_name(self.status.platform)}配信スタート ★",
            text_color=YELLOW,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(padx=18, pady=(18, 8))

        self._thumbnail_label = ctk.CTkLabel(
            frame,
            text="",
            fg_color=BG,
            corner_radius=16,
            width=340,
            height=170,
            text_color=TEXT,
        )
        self._thumbnail_label.pack(padx=20, pady=8)

        ctk.CTkLabel(
            frame,
            text=self.status.streamer_name,
            text_color=TEXT,
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(padx=20, pady=(8, 2))

        title = self._short_title(self.status.title or "配信中です")
        ctk.CTkLabel(
            frame,
            text=title,
            text_color=TEXT,
            wraplength=360,
            justify="center",
            font=ctk.CTkFont(size=14),
        ).pack(padx=20, pady=(0, 8))

        button_row = ctk.CTkFrame(frame, fg_color="transparent")
        button_row.pack(fill="x", padx=20, pady=(8, 18), side="bottom")
        button_row.grid_columnconfigure((0, 1, 2), weight=1, uniform="popup_buttons")

        ctk.CTkButton(
            button_row,
            text="いますぐ見る",
            command=self._watch_now,
            height=38,
            **BUTTON_STYLE,
        ).grid(row=0, column=0, padx=4, sticky="ew")
        ctk.CTkButton(
            button_row,
            text="あとで",
            command=self.destroy,
            height=38,
            **SECONDARY_BUTTON_STYLE,
        ).grid(row=0, column=1, padx=4, sticky="ew")
        ctk.CTkButton(
            button_row,
            text="閉じる",
            command=self.destroy,
            height=38,
            fg_color="#3A3A3A",
            hover_color="#4A4A4A",
            text_color=TEXT,
            corner_radius=14,
        ).grid(row=0, column=2, padx=4, sticky="ew")

    def _watch_now(self) -> None:
        open_url(self.status.url)
        self.destroy()

    def _short_title(self, title: str) -> str:
        title = title.strip()
        if len(title) <= 76:
            return title
        return f"{title[:73]}..."

    def _position_near_bottom_right(self) -> None:
        self.update_idletasks()
        width = self.WIDTH
        height = self.HEIGHT
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = max(20, screen_width - width - 28)
        y = max(20, screen_height - height - 70)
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
            image.thumbnail((340, 170), Image.Resampling.LANCZOS)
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
                image.thumbnail((340, 170), Image.Resampling.LANCZOS)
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
        image = Image.new("RGB", (340, 170), BG)
        draw = ImageDraw.Draw(image)
        glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow)
        glow_draw.ellipse((70, -10, 270, 190), fill=(255, 143, 199, 85))
        glow = glow.filter(ImageFilter.GaussianBlur(18))
        image = Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((46, 28, 294, 118), radius=18, fill=BG_SOFT, outline=PINK, width=3)
        draw.rounded_rectangle((72, 48, 268, 98), radius=12, fill="#202020", outline=YELLOW, width=2)
        draw.ellipse((140, 55, 178, 93), fill=PINK)
        draw.polygon([(164, 61), (164, 88), (190, 74)], fill="#FFFFFF")
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
        except OSError:
            font = ImageFont.load_default()
        text = "配信スタート"
        bbox = draw.textbbox((0, 0), text, font=font)
        draw.text(((340 - (bbox[2] - bbox[0])) / 2, 128), text, fill=TEXT, font=font)
        return image
