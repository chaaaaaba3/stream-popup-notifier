from __future__ import annotations

import tkinter
import tkinter.font as tkfont
from dataclasses import dataclass

import customtkinter as ctk


FONT_FAMILY = "Yu Gothic UI"
FONT_FAMILY_ALT = "Meiryo UI"
BODY_FONT_SIZE = 13
BUTTON_HEIGHT = 40
BUTTON_WIDTH = 132
SMALL_BUTTON_WIDTH = 92
DEFAULT_THEME_KEY = "yumefuwa"


@dataclass(frozen=True)
class AppTheme:
    key: str
    label: str
    description: str
    appearance_mode: str
    bg: str
    bg_soft: str
    bg_card: str
    bg_elevated: str
    text: str
    text_muted: str
    primary: str
    primary_text: str
    primary_hover: str
    primary_deep: str
    cream: str
    soft_glow: str
    lavender: str
    lavender_deep: str
    accent: str
    danger: str
    success: str
    border: str
    glow_border: str
    star: str
    section_header: str
    section_header_text: str
    memo_text: str
    live_card: str
    idle_card: str
    secondary_hover: str
    delete_button: str
    delete_hover: str
    option_hover: str
    use_decor: bool
    platform_badges: dict[str, tuple[str, str]]
    status_badges: dict[str, tuple[str, str]]


THEMES: dict[str, AppTheme] = {
    "yumefuwa": AppTheme(
        key="yumefuwa",
        label="ゆめふわ",
        description="ピンク、白、淡い光、雲ときらめきを控えめに使うメインテーマです。",
        appearance_mode="dark",
        bg="#15131A",
        bg_soft="#211D27",
        bg_card="#2B2632",
        bg_elevated="#37313F",
        text="#FFFFFF",
        text_muted="#D8CFDA",
        primary="#F37DB9",
        primary_text="#FFFFFF",
        primary_hover="#FF9BCD",
        primary_deep="#D95699",
        cream="#FFF7F1",
        soft_glow="#FFEAF6",
        lavender="#C8B6FF",
        lavender_deep="#8D6BFF",
        accent="#FFE98A",
        danger="#FF4D6D",
        success="#9DFFCB",
        border="#504758",
        glow_border="#F4C9E1",
        star="#FFF3A6",
        section_header="#333333",
        section_header_text="#FFFFFF",
        memo_text="#F7C6DC",
        live_card="#332B38",
        idle_card="#2B2632",
        secondary_hover="#463B4E",
        delete_button="#3A3A3A",
        delete_hover="#FF4D6D",
        option_hover="#3A3342",
        use_decor=True,
        platform_badges={
            "kick": ("#FFE2F1", "#D95699"),
            "youtube": ("#FFE7F0", "#B34062"),
            "twitcasting": ("#D8F3FF", "#245E77"),
            "whowatch": ("#FFF0C8", "#7A5200"),
            "default": ("#E8DDFF", "#5F3AA8"),
        },
        status_badges={
            "live": ("#F37DB9", "#FFFFFF"),
            "disabled": ("#4A4A4A", "#D8CFDA"),
            "idle": ("#403747", "#FFEAF6"),
            "warning": ("#705238", "#FFF3A6"),
            "error": ("#71465A", "#FFFFFF"),
            "rate": ("#4E4268", "#FFEAF6"),
            "unknown": ("#65405C", "#FFFFFF"),
        },
    ),
    "yumefuwa_light": AppTheme(
        key="yumefuwa_light",
        label="ゆめふわライト",
        description="白に近い淡いピンクとやさしいクリーム色でまとめた明るいゆめふわテーマです。",
        appearance_mode="light",
        bg="#FFF0F5",
        bg_soft="#FFF0F5",
        bg_card="#FFF8FB",
        bg_elevated="#FFFFFF",
        text="#696969",
        text_muted="#696969",
        primary="#F37DB9",
        primary_text="#FFFFFF",
        primary_hover="#FF9BCD",
        primary_deep="#D95699",
        cream="#FFFFFF",
        soft_glow="#FFFACD",
        lavender="#D9C7FF",
        lavender_deep="#8A6FD6",
        accent="#FFFACD",
        danger="#D95678",
        success="#4C8C68",
        border="#E8C6D4",
        glow_border="#F3A8C8",
        star="#F0D96C",
        section_header="#FFFACD",
        section_header_text="#696969",
        memo_text="#696969",
        live_card="#FFF4FA",
        idle_card="#FFFACD",
        secondary_hover="#FFE3EF",
        delete_button="#F3E7ED",
        delete_hover="#FFD1DF",
        option_hover="#FFE3EF",
        use_decor=True,
        platform_badges={
            "kick": ("#FFE2F1", "#D95699"),
            "youtube": ("#FFE7F0", "#B34062"),
            "twitcasting": ("#D8F3FF", "#245E77"),
            "whowatch": ("#FFF0C8", "#7A5200"),
            "default": ("#E8DDFF", "#5F3AA8"),
        },
        status_badges={
            "live": ("#F37DB9", "#FFFFFF"),
            "disabled": ("#E8E0C8", "#696969"),
            "idle": ("#FFFACD", "#696969"),
            "warning": ("#FFF2BD", "#696969"),
            "error": ("#F2B6C4", "#696969"),
            "rate": ("#E9DFFF", "#696969"),
            "unknown": ("#F1DDE9", "#696969"),
        },
    ),
    "yamikawa": AppTheme(
        key="yamikawa",
        label="病みかわ",
        description="紫とピンクのネオン感を足した暗背景テーマです。文字の読みやすさを優先しています。",
        appearance_mode="dark",
        bg="#120D19",
        bg_soft="#1C1327",
        bg_card="#261A35",
        bg_elevated="#342245",
        text="#FFFFFF",
        text_muted="#D9CBE8",
        primary="#6A5ACD",
        primary_text="#FFFFFF",
        primary_hover="#7B6DE0",
        primary_deep="#5142AF",
        cream="#FFF4FB",
        soft_glow="#F2D8FF",
        lavender="#B98CFF",
        lavender_deep="#8B55E8",
        accent="#C9A8FF",
        danger="#FF477E",
        success="#95FFD3",
        border="#5D4672",
        glow_border="#D598FF",
        star="#F6C6FF",
        section_header="#333333",
        section_header_text="#FFFFFF",
        memo_text="#E9B7E8",
        live_card="#322041",
        idle_card="#261A35",
        secondary_hover="#432B58",
        delete_button="#3A283F",
        delete_hover="#FF477E",
        option_hover="#3A274D",
        use_decor=False,
        platform_badges={
            "kick": ("#FFBFE2", "#9F2F76"),
            "youtube": ("#FFC3D4", "#8F294A"),
            "twitcasting": ("#D8C7FF", "#4E2C8A"),
            "whowatch": ("#FFE0A8", "#5A3B00"),
            "default": ("#E4D4FF", "#4E2C8A"),
        },
        status_badges={
            "live": ("#FF5DB8", "#FFFFFF"),
            "disabled": ("#463E50", "#D9CBE8"),
            "idle": ("#39264A", "#F2D8FF"),
            "warning": ("#51406A", "#F6C6FF"),
            "error": ("#8A315B", "#FFFFFF"),
            "rate": ("#403260", "#F2D8FF"),
            "unknown": ("#5A355D", "#FFFFFF"),
        },
    ),
    "simple_dark": AppTheme(
        key="simple_dark",
        label="シンプルダーク",
        description="装飾を抑えた実用重視の暗色テーマです。長時間の確認に向いています。",
        appearance_mode="dark",
        bg="#101114",
        bg_soft="#181A1F",
        bg_card="#20232A",
        bg_elevated="#2B2F38",
        text="#F6F7FB",
        text_muted="#C7CBD4",
        primary="#F5F5F5",
        primary_text="#696969",
        primary_hover="#FFFFFF",
        primary_deep="#D8D8D8",
        cream="#F4F4F6",
        soft_glow="#E3E6EE",
        lavender="#A9B7D6",
        lavender_deep="#6F7FA2",
        accent="#D7DEEA",
        danger="#FF647D",
        success="#9EE6BC",
        border="#3A3F49",
        glow_border="#7B8391",
        star="#D7DEEA",
        section_header="#333333",
        section_header_text="#FFFFFF",
        memo_text="#D0D3DB",
        live_card="#272A33",
        idle_card="#20232A",
        secondary_hover="#343944",
        delete_button="#30333A",
        delete_hover="#A94555",
        option_hover="#303642",
        use_decor=False,
        platform_badges={
            "kick": ("#E7D2DF", "#8A3A65"),
            "youtube": ("#EACED5", "#87364A"),
            "twitcasting": ("#D3E3EA", "#315A68"),
            "whowatch": ("#E8D8B7", "#5A4A27"),
            "default": ("#D8DCE6", "#46516A"),
        },
        status_badges={
            "live": ("#D96BA8", "#FFFFFF"),
            "disabled": ("#3A3D43", "#C7CBD4"),
            "idle": ("#30343E", "#D7DEEA"),
            "warning": ("#4B4634", "#E9DDAF"),
            "error": ("#5C3641", "#FFFFFF"),
            "rate": ("#37364B", "#D7DEEA"),
            "unknown": ("#423A48", "#FFFFFF"),
        },
    ),
    "retro_pc": AppTheme(
        key="retro_pc",
        label="レトロPC",
        description="青い見出し、淡いパネル、ぷっくりしたボタンを使うオリジナルのレトロPC風テーマです。",
        appearance_mode="light",
        bg="#CFC9B8",
        bg_soft="#DDD8CA",
        bg_card="#EEE8D8",
        bg_elevated="#F7F1E4",
        text="#1E2228",
        text_muted="#4D5663",
        primary="#2E67B1",
        primary_text="#FFFFFF",
        primary_hover="#3D7DCE",
        primary_deep="#1F4C88",
        cream="#FFF9E8",
        soft_glow="#EAF1FF",
        lavender="#8EA6D8",
        lavender_deep="#365C9B",
        accent="#F5D36C",
        danger="#B8334A",
        success="#26734D",
        border="#7F7A6E",
        glow_border="#2E67B1",
        star="#2E67B1",
        section_header="#D5D0C4",
        section_header_text="#1E2228",
        memo_text="#4D5663",
        live_card="#E7EEF9",
        idle_card="#EEE8D8",
        secondary_hover="#E2DCCF",
        delete_button="#D5D0C4",
        delete_hover="#C45A65",
        option_hover="#DAD4C8",
        use_decor=False,
        platform_badges={
            "kick": ("#F4D4E3", "#8A2E5B"),
            "youtube": ("#F1D0D5", "#863246"),
            "twitcasting": ("#D5EAF2", "#24576B"),
            "whowatch": ("#F6E2B7", "#684A12"),
            "default": ("#DCE4F5", "#2F4E83"),
        },
        status_badges={
            "live": ("#2E67B1", "#FFFFFF"),
            "disabled": ("#BEB8AA", "#4D5663"),
            "idle": ("#E4DCCB", "#2F4E83"),
            "warning": ("#B58A2A", "#1E2228"),
            "error": ("#B8334A", "#FFFFFF"),
            "rate": ("#D4C6E8", "#365C9B"),
            "unknown": ("#CFB8C8", "#1E2228"),
        },
    ),
}

THEME_LABELS = [theme.label for theme in THEMES.values()]
_LABEL_TO_KEY = {theme.label: theme.key for theme in THEMES.values()}
_active_theme_key = DEFAULT_THEME_KEY


def normalize_theme_name(value: str | None) -> str:
    if not value:
        return DEFAULT_THEME_KEY
    cleaned = str(value).strip()
    if cleaned in THEMES:
        return cleaned
    return _LABEL_TO_KEY.get(cleaned, DEFAULT_THEME_KEY)


def set_active_theme(value: str | None) -> AppTheme:
    global _active_theme_key
    _active_theme_key = normalize_theme_name(value)
    theme = THEMES[_active_theme_key]
    _update_legacy_exports(theme)
    return theme


def get_theme(value: str | None = None) -> AppTheme:
    return THEMES[normalize_theme_name(value) if value else _active_theme_key]


def active_theme_key() -> str:
    return _active_theme_key


def active_theme_label() -> str:
    return get_theme().label


def theme_key_from_label(label: str) -> str:
    return normalize_theme_name(label)


def theme_label_from_key(key: str | None) -> str:
    return get_theme(key).label


def theme_options() -> list[str]:
    return list(THEME_LABELS)


def apply_theme(value: str | None = None) -> None:
    theme = set_active_theme(value) if value else get_theme()
    ctk.set_appearance_mode(theme.appearance_mode)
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


def platform_badge_colors(platform: str, theme: AppTheme | None = None) -> tuple[str, str]:
    selected = theme or get_theme()
    return selected.platform_badges.get(platform, selected.platform_badges["default"])


def status_badge_colors(kind: str, theme: AppTheme | None = None) -> tuple[str, str]:
    selected = theme or get_theme()
    return selected.status_badges.get(kind, selected.status_badges["unknown"])


def legacy_theme_values() -> dict[str, object]:
    theme = get_theme()
    return {
        "PINK": theme.primary,
        "PINK_HOVER": theme.primary_hover,
        "PINK_DEEP": theme.primary_deep,
        "CREAM": theme.cream,
        "SOFT_GLOW": theme.soft_glow,
        "LAVENDER": theme.lavender,
        "LAVENDER_DEEP": theme.lavender_deep,
        "YELLOW": theme.accent,
        "BG": theme.bg,
        "BG_SOFT": theme.bg_soft,
        "BG_CARD": theme.bg_card,
        "BG_ELEVATED": theme.bg_elevated,
        "TEXT": theme.text,
        "TEXT_MUTED": theme.text_muted,
        "DANGER": theme.danger,
        "GREEN": theme.success,
        "BORDER": theme.border,
        "GLOW_BORDER": theme.glow_border,
        "STAR": theme.star,
        "SECTION_HEADER": theme.section_header,
        "SECTION_HEADER_TEXT": theme.section_header_text,
        "BUTTON_STYLE": BUTTON_STYLE,
        "SECONDARY_BUTTON_STYLE": SECONDARY_BUTTON_STYLE,
    }


BUTTON_STYLE: dict[str, object] = {}
SECONDARY_BUTTON_STYLE: dict[str, object] = {}


def _update_legacy_exports(theme: AppTheme) -> None:
    global PINK, PINK_HOVER, PINK_DEEP, CREAM, SOFT_GLOW, LAVENDER, LAVENDER_DEEP
    global YELLOW, BG, BG_SOFT, BG_CARD, BG_ELEVATED, TEXT, TEXT_MUTED, DANGER
    global GREEN, BORDER, GLOW_BORDER, STAR, YUMEFUWA_COLORS, YAMIKAWA_COLORS

    PINK = theme.primary
    PINK_HOVER = theme.primary_hover
    PINK_DEEP = theme.primary_deep
    CREAM = theme.cream
    SOFT_GLOW = theme.soft_glow
    LAVENDER = theme.lavender
    LAVENDER_DEEP = theme.lavender_deep
    YELLOW = theme.accent
    BG = theme.bg
    BG_SOFT = theme.bg_soft
    BG_CARD = theme.bg_card
    BG_ELEVATED = theme.bg_elevated
    TEXT = theme.text
    TEXT_MUTED = theme.text_muted
    DANGER = theme.danger
    GREEN = theme.success
    BORDER = theme.border
    GLOW_BORDER = theme.glow_border
    STAR = theme.star

    YUMEFUWA_COLORS = {
        "bg": THEMES["yumefuwa"].bg,
        "card": THEMES["yumefuwa"].bg_card,
        "pink": THEMES["yumefuwa"].primary,
        "cream": THEMES["yumefuwa"].cream,
        "glow": THEMES["yumefuwa"].soft_glow,
        "lavender": THEMES["yumefuwa"].lavender,
        "star": THEMES["yumefuwa"].star,
    }
    YAMIKAWA_COLORS = {
        "bg": THEMES["yamikawa"].bg,
        "card": THEMES["yamikawa"].bg_card,
        "pink": THEMES["yamikawa"].primary,
        "purple": THEMES["yamikawa"].lavender_deep,
        "glow": THEMES["yamikawa"].soft_glow,
        "text": THEMES["yamikawa"].text,
    }

    BUTTON_STYLE.clear()
    BUTTON_STYLE.update(
        {
            "fg_color": theme.primary,
            "hover_color": theme.primary_hover,
            "text_color": theme.primary_text,
            "corner_radius": 16,
            "border_width": 1,
            "border_color": theme.glow_border,
            "font": font_tuple(13, "bold"),
        }
    )

    SECONDARY_BUTTON_STYLE.clear()
    SECONDARY_BUTTON_STYLE.update(
        {
            "fg_color": theme.bg_elevated,
            "hover_color": theme.secondary_hover,
            "border_color": theme.glow_border,
            "border_width": 1,
            "text_color": theme.text,
            "corner_radius": 16,
            "font": font_tuple(13, "bold"),
        }
    )


_update_legacy_exports(THEMES[DEFAULT_THEME_KEY])
