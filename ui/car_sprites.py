"""Sprite loader, aspect-preserving scaler, and tinting helper for car silhouettes."""

from pathlib import Path
from typing import Optional
import pygame

from logic.parking_types import DEFAULT_CAR_MODELS
from ui import theme


DISPLAY_NAME_OVERRIDES: dict[str, str] = {
    "bmw": "BMW",
    "f1": "F1",
    "gtr": "GT-R",
    "mclaren": "McLaren",
}


def format_model_name(filename_stem: str) -> str:
    """Turn a sprite filename stem into a readable car model label."""
    lowered = filename_stem.strip().lower()
    if lowered in DISPLAY_NAME_OVERRIDES:
        return DISPLAY_NAME_OVERRIDES[lowered]
    return filename_stem.replace("_", " ").replace("-", " ").title()


class CarSpriteBank:
    """Scans assets/cars/ at startup and caches tinted/scaled car surfaces.

    If assets/cars/ is empty or a PNG fails to load, falls back cleanly to
    labeled rectangles using DEFAULT_CAR_MODELS without crashing.
    """

    def __init__(self, cars_dir: Path = theme.ASSETS_CARS_DIR) -> None:
        self._raw_sprites: dict[str, pygame.Surface] = {}
        self._model_names: list[str] = []
        self._tinted_cache: dict[tuple[str, tuple[int, int, int], int, int], pygame.Surface] = {}
        self._load_directory(cars_dir)

    @property
    def model_names(self) -> list[str]:
        """Ordered list of car model names discovered at startup (or fallback list)."""
        return list(self._model_names)

    def _load_directory(self, cars_dir: Path) -> None:
        if cars_dir.exists() and cars_dir.is_dir():
            for png_path in sorted(cars_dir.glob("*.png")):
                model_name = format_model_name(png_path.stem)
                try:
                    surface = pygame.image.load(str(png_path)).convert_alpha()
                    self._raw_sprites[model_name] = surface
                    self._model_names.append(model_name)
                except pygame.error:
                    # Skip corrupted files gracefully; fallback rectangle handles rendering.
                    continue

        if not self._model_names:
            self._model_names = list(DEFAULT_CAR_MODELS)

    def get_car_surface(
        self,
        model_name: str,
        tint_color: tuple[int, int, int],
        max_width: int,
        max_height: int,
    ) -> Optional[pygame.Surface]:
        """Return a scaled and tinted silhouette Surface, or None for rectangle fallback."""
        raw_surface = self._raw_sprites.get(model_name)
        if raw_surface is None:
            return None

        cache_key = (model_name, tint_color, max_width, max_height)
        if cache_key in self._tinted_cache:
            return self._tinted_cache[cache_key]

        raw_w, raw_h = raw_surface.get_size()
        if raw_w <= 0 or raw_h <= 0:
            return None

        scale = min(max_width / raw_w, max_height / raw_h)
        target_w = max(1, int(round(raw_w * scale)))
        target_h = max(1, int(round(raw_h * scale)))

        scaled = pygame.transform.smoothscale(raw_surface, (target_w, target_h))
        tinted = scaled.copy()
        # Multiply pure-white RGB channels by tint_color while preserving original alpha.
        tinted.fill((*tint_color, 255), special_flags=pygame.BLEND_RGBA_MULT)

        self._tinted_cache[cache_key] = tinted
        return tinted
