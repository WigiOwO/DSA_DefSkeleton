"""Shared pygame / pygame_gui helpers, base scene class, and SpeedControl."""

from typing import Optional
import pygame
import pygame_gui

from ui import theme


def create_ui_manager() -> pygame_gui.UIManager:
    """Create a fresh UIManager configured with the shared light theme."""
    theme_path = str(theme.THEME_JSON_PATH) if theme.THEME_JSON_PATH.exists() else None
    manager = pygame_gui.UIManager((theme.WINDOW_WIDTH, theme.WINDOW_HEIGHT), theme_path)
    # Preload bold/italic variants used by HTML log entries to avoid runtime warnings.
    manager.preload_fonts(
        [
            {"name": "consolas", "point_size": 16, "style": "bold", "antialiased": "1"},
            {"name": "consolas", "point_size": 16, "style": "italic", "antialiased": "1"},
        ]
    )
    return manager


def create_back_button(manager: pygame_gui.UIManager) -> pygame_gui.elements.UIButton:
    """Create the standard top-left Back button present on every case study scene."""
    return pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect(32, 24, 190, 48),
        text="< Back to Menu",
        manager=manager,
    )


def draw_header(
    surface: pygame.Surface,
    title: str,
    subtitle: str = "",
) -> None:
    """Render the consistent top navigation banner across scenes."""
    header_rect = pygame.Rect(0, 0, theme.WINDOW_WIDTH, 96)
    pygame.draw.rect(surface, theme.SURFACE_COLOR, header_rect)
    pygame.draw.line(
        surface,
        theme.BORDER_COLOR,
        (0, 96),
        (theme.WINDOW_WIDTH, 96),
        2,
    )

    title_font = theme.get_font(34, bold=True)
    title_surf = title_font.render(title, True, theme.TEXT_PRIMARY)
    surface.blit(title_surf, (250, 18))

    if subtitle:
        sub_font = theme.get_font(20, bold=False)
        sub_surf = sub_font.render(subtitle, True, theme.TEXT_SECONDARY)
        surface.blit(sub_surf, (250, 58))


def draw_card(
    surface: pygame.Surface,
    rect: pygame.Rect,
    title: Optional[str] = None,
    fill_color: tuple[int, int, int] = theme.SURFACE_COLOR,
    border_color: tuple[int, int, int] = theme.BORDER_COLOR,
    radius: int = 12,
) -> None:
    """Draw a rounded card panel with an optional header title."""
    pygame.draw.rect(surface, fill_color, rect, border_radius=radius)
    pygame.draw.rect(surface, border_color, rect, width=2, border_radius=radius)

    if title:
        title_font = theme.get_font(22, bold=True)
        title_surf = title_font.render(title, True, theme.TEXT_PRIMARY)
        surface.blit(title_surf, (rect.x + 20, rect.y + 14))


class SpeedControl:
    """Reusable animation speed slider (Slow -> Normal -> Instant).

    Slider values map cleanly:
    - 0.00 .. 0.34 -> Slow (great for 15-minute video demo)
    - 0.35 .. 0.89 -> Normal
    - 0.90 .. 1.00 -> Instant (0s animation duration)
    """

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        initial_value: float = 0.50,
    ) -> None:
        self.rect: pygame.Rect = rect
        self.slider = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(rect.x, rect.y + 28, rect.width, 34),
            start_value=initial_value,
            value_range=(0.0, 1.0),
            manager=manager,
        )

    @property
    def value(self) -> float:
        """Current slider value in [0.0, 1.0]."""
        return float(self.slider.get_current_value())

    def is_instant(self) -> bool:
        """Return True when the slider is set to Instant mode."""
        return self.value >= 0.90

    def speed_label(self) -> str:
        """Human-readable speed tier shown above the slider."""
        current = self.value
        if current >= 0.90:
            return "Instant"
        if current >= 0.35:
            return "Normal"
        return "Slow"

    def duration_seconds(self, base_seconds: float) -> float:
        """Scale a base animation duration by the current slider setting."""
        if self.is_instant():
            return 0.0
        # 0.0 -> 2.4x slower, 0.5 -> ~1.0x, 0.89 -> ~0.35x faster.
        multiplier = max(0.30, 2.4 - (self.value * 2.35))
        return base_seconds * multiplier

    def draw_label(self, surface: pygame.Surface) -> None:
        """Render the speed caption and tier markers around the slider."""
        label_font = theme.get_font(18, bold=True)
        caption = label_font.render(
            f"Animation Speed: {self.speed_label()}", True, theme.TEXT_PRIMARY
        )
        surface.blit(caption, (self.rect.x, self.rect.y))

        hint_font = theme.get_font(14, bold=False)
        slow_surf = hint_font.render("Slow", True, theme.TEXT_SECONDARY)
        norm_surf = hint_font.render("Normal", True, theme.TEXT_SECONDARY)
        inst_surf = hint_font.render("Instant", True, theme.TEXT_SECONDARY)
        hints_y = self.rect.y + 64
        surface.blit(slow_surf, (self.rect.x, hints_y))
        surface.blit(
            norm_surf,
            (self.rect.centerx - norm_surf.get_width() // 2, hints_y),
        )
        surface.blit(
            inst_surf,
            (self.rect.right - inst_surf.get_width(), hints_y),
        )


class BaseScene:
    """Base interface implemented by every scene in the application."""

    def __init__(self) -> None:
        self.manager: pygame_gui.UIManager = create_ui_manager()

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Process a pygame event. Return next scene key, 'quit', or None."""
        self.manager.process_events(event)
        return None

    def update(self, dt: float) -> Optional[str]:
        """Update scene state and UIManager. Return next scene key or None."""
        self.manager.update(dt)
        return None

    def draw(self, surface: pygame.Surface) -> None:
        """Render scene contents and pygame_gui widgets onto surface."""
        surface.fill(theme.BG_COLOR)
        self.manager.draw_ui(surface)

    def cleanup(self) -> None:
        """Release UI elements when switching away from this scene."""
        self.manager.clear_and_reset()


class PlaceholderScene(BaseScene):
    """Temporary stub scene used before each case study scene is implemented."""

    def __init__(self, scene_title: str, description: str) -> None:
        super().__init__()
        self.scene_title = scene_title
        self.description = description
        self.back_button = create_back_button(self.manager)

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        super().handle_event(event)
        if (
            event.type == pygame_gui.UI_BUTTON_PRESSED
            and event.ui_element == self.back_button
        ):
            return "menu"
        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG_COLOR)
        draw_header(surface, self.scene_title, "Pending implementation step")

        card_rect = pygame.Rect(460, 320, 1000, 360)
        draw_card(surface, card_rect)

        heading = theme.get_font(32, bold=True).render(
            self.scene_title, True, theme.TEXT_PRIMARY
        )
        body = theme.get_font(22, bold=False).render(
            self.description, True, theme.TEXT_SECONDARY
        )
        surface.blit(
            heading,
            (card_rect.centerx - heading.get_width() // 2, card_rect.y + 110),
        )
        surface.blit(
            body,
            (card_rect.centerx - body.get_width() // 2, card_rect.y + 180),
        )
        self.manager.draw_ui(surface)
