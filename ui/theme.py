"""Shared theme constants, light color palette, and font helpers for 1920x1080."""

from pathlib import Path
import pygame


WINDOW_WIDTH: int = 1920
WINDOW_HEIGHT: int = 1080
FPS: int = 60
APP_TITLE: str = "DSA Case Studies"

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
THEME_JSON_PATH: Path = PROJECT_ROOT / "ui" / "pygame_gui_theme.json"
ASSETS_CARS_DIR: Path = PROJECT_ROOT / "assets" / "cars"

# Light, clean, high-contrast color scheme for 1080p video recording.
BG_COLOR: tuple[int, int, int] = (245, 247, 250)
SURFACE_COLOR: tuple[int, int, int] = (255, 255, 255)
SURFACE_ALT_COLOR: tuple[int, int, int] = (232, 237, 244)
LANE_BG_COLOR: tuple[int, int, int] = (224, 230, 238)
BORDER_COLOR: tuple[int, int, int] = (196, 205, 218)

TEXT_PRIMARY: tuple[int, int, int] = (22, 30, 46)
TEXT_SECONDARY: tuple[int, int, int] = (82, 96, 118)

ACCENT_PRIMARY: tuple[int, int, int] = (30, 86, 160)
ACCENT_HOVER: tuple[int, int, int] = (22, 66, 128)
ACCENT_SOFT: tuple[int, int, int] = (230, 238, 248)

SUCCESS_COLOR: tuple[int, int, int] = (21, 128, 61)
ERROR_COLOR: tuple[int, int, int] = (185, 28, 28)
WARNING_COLOR: tuple[int, int, int] = (180, 108, 8)

# Car sprite tint colors (dark/high-contrast against the light background).
CAR_DEFAULT_TINT: tuple[int, int, int] = (28, 43, 72)
CAR_DEPARTING_TINT: tuple[int, int, int] = (185, 32, 42)
CAR_UNBLOCKING_TINT: tuple[int, int, int] = (186, 122, 12)
CAR_UNBLOCKING_BORDER: tuple[int, int, int] = (92, 56, 0)

# Tree node & edge colors.
NODE_FILL_COLOR: tuple[int, int, int] = (236, 243, 255)
NODE_BORDER_COLOR: tuple[int, int, int] = (30, 86, 160)
NODE_DUPLICATE_FILL: tuple[int, int, int] = (254, 243, 199)
EDGE_COLOR: tuple[int, int, int] = (100, 116, 139)

# Towers of Hanoi colors.
PEG_COLOR: tuple[int, int, int] = (71, 85, 105)
PEG_SELECTED_COLOR: tuple[int, int, int] = (30, 86, 160)
DISK_PALETTE: list[tuple[int, int, int]] = [
    (30, 86, 160),
    (37, 99, 235),
    (13, 148, 136),
    (22, 163, 74),
    (202, 138, 4),
    (234, 88, 12),
    (220, 38, 38),
    (147, 51, 234),
    (219, 39, 119),
    (79, 70, 229),
]

_FONT_CACHE: dict[tuple[str, int, bool], pygame.font.Font] = {}


def get_font(size: int, bold: bool = False, family: str = "segoeui") -> pygame.font.Font:
    """Return a cached pygame font sized for 1920x1080 readability."""
    cache_key = (family, size, bold)
    if cache_key not in _FONT_CACHE:
        _FONT_CACHE[cache_key] = pygame.font.SysFont(family, size, bold=bold)
    return _FONT_CACHE[cache_key]
