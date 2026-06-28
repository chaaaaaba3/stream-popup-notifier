from __future__ import annotations

import tkinter
import tkinter.font as tkfont

import customtkinter as ctk


PINK = "#F37DB9"
PINK_HOVER = "#FF9BCD"
PINK_DEEP = "#D95699"
CREAM = "#FFF7F1"
SOFT_GLOW = "#FFEAF6"
LAVENDER = "#C8B6FF"
LAVENDER_DEEP = "#8D6BFF"
YELLOW = "#FFE98A"
BG = "#15131A"
BG_SOFT = "#211D27"
BG_CARD = "#2B2632"
BG_ELEVATED = "#37313F"
TEXT = "#FFFFFF"
TEXT_MUTED = "#D8CFDA"
DANGER = "#FF4D6D"
GREEN = "#9DFFCB"
BORDER = "#504758"
GLOW_BORDER = "#F4C9E1"
STAR = "#FFF3A6"

FONT_FAMILY = "Yu Gothic UI"
FONT_FAMILY_ALT = "Meiryo UI"
BODY_FONT_SIZE = 13
BUTTON_HEIGHT = 40
BUTTON_WIDTH = 132
SMALL_BUTTON_WIDTH = 92

YUMEFUWA_COLORS = {
    "bg": BG,
    "card": BG_CARD,
    "pink": PINK,
    "cream": CREAM,
    "glow": SOFT_GLOW,
    "lavender": LAVENDER,
    "star": STAR,
}

YAMIKAWA_COLORS = {
    "bg": "#15101D",
    "card": "#2D223A",
    "pink": "#FF6BB5",
    "purple": "#A56BFF",
    "glow": "#F0D6FF",
    "text": TEXT,
}


def apply_theme() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")


def apply_window_typography(widget: tkinter.Misc) -> None:
    """Prefer Windows Japanese UI fonts over CustomTkinter's Latin default."""
    try:
        widget.option_add("*Font", f"{{{FONT_FAMILY}}} {BODY_FONT_SIZE}")
        for name, size in {
            "TkDefaultFont": BODY_FONT_SIZE,
            "TkTextFont": BODY_FONT_SIZE,
            "TkMenuFont": BODY_FONT_SIZE,
            "TkHeadingFont": BODY_FONT_SIZE + 1,
            "TkCaptionFont": BODY_FONT_SIZE,
            "TkSmallCaptionFont": BODY_FONT_SIZE - 1,
        }.items():
            try:
                named_font = tkfont.nametofont(name)
            except tkinter.TclError:
                continue
            try:
                named_font.configure(family=FONT_FAMILY, size=size)
            except tkinter.TclError:
                named_font.configure(family=FONT_FAMILY_ALT, size=size)
    except tkinter.TclError:
        pass


def ui_font(size: int = BODY_FONT_SIZE, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def font_tuple(size: int = BODY_FONT_SIZE, weight: str = "normal") -> tuple[str, int, str]:
    return (FONT_FAMILY, size, weight)


BUTTON_STYLE = {
    "fg_color": PINK,
    "hover_color": PINK_HOVER,
    "text_color": "#FFFFFF",
    "corner_radius": 16,
    "border_width": 1,
    "border_color": GLOW_BORDER,
    "font": font_tuple(13, "bold"),
}

SECONDARY_BUTTON_STYLE = {
    "fg_color": BG_ELEVATED,
    "hover_color": "#463B4E",
    "border_color": GLOW_BORDER,
    "border_width": 1,
    "text_color": TEXT,
    "corner_radius": 16,
    "font": font_tuple(13, "bold"),
}
