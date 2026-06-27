from __future__ import annotations

import customtkinter as ctk


PINK = "#FF8FC7"
YELLOW = "#FFE98A"
BG = "#1A1A1A"
BG_SOFT = "#2D2D2D"
TEXT = "#FFFFFF"
TEXT_MUTED = "#CFCFCF"
DANGER = "#FF4D6D"
GREEN = "#31D158"


def apply_theme() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")


BUTTON_STYLE = {
    "fg_color": PINK,
    "hover_color": "#FFA6D4",
    "text_color": "#FFFFFF",
    "corner_radius": 14,
}

SECONDARY_BUTTON_STYLE = {
    "fg_color": BG_SOFT,
    "hover_color": "#3A3A3A",
    "border_color": YELLOW,
    "border_width": 1,
    "text_color": TEXT,
    "corner_radius": 14,
}
