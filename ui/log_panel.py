"""Reusable live-updating LogPanel with integrated SpeedControl for parking lots."""

import html
from typing import Optional, Sequence
import pygame
import pygame_gui

from logic.parking_types import ParkingEvent
from ui import theme
from ui.widgets import SpeedControl, draw_card


class LogPanel:
    """Scrollable live event log panel that auto-scrolls to the newest entry.

    Reused by both Case Study #1 (Stack Lot) and Case Study #2 (Queue Lot).
    Includes an optional SpeedControl slider docked in its footer so the
    controls stay visually grouped on the right/bottom of the 1920x1080 layout.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        title: str = "Live Activity Log",
        include_speed_slider: bool = True,
    ) -> None:
        self.rect: pygame.Rect = rect
        self.title: str = title
        self._entries_html: list[str] = []

        footer_height = 104 if include_speed_slider else 16
        text_box_rect = pygame.Rect(
            rect.x + 16,
            rect.y + 52,
            rect.width - 32,
            rect.height - 52 - footer_height,
        )
        self.text_box = pygame_gui.elements.UITextBox(
            html_text="<i>Waiting for car arrivals...</i>",
            relative_rect=text_box_rect,
            manager=manager,
        )

        self.speed_control: Optional[SpeedControl] = None
        if include_speed_slider:
            slider_rect = pygame.Rect(
                rect.x + 20,
                rect.bottom - 94,
                rect.width - 40,
                84,
            )
            self.speed_control = SpeedControl(slider_rect, manager)

    @staticmethod
    def _format_event_html(event: ParkingEvent) -> str:
        """Render a single ParkingEvent into color-coded HTML for UITextBox."""
        escaped_line = html.escape(event.format_line())
        if event.action == "LOT FULL":
            return f"<font color='#B91C1C'><b>{escaped_line}</b></font>"
        if event.action == "EXIT" and event.reason == "departed":
            return f"<font color='#B91C1C'>{escaped_line}</font>"
        if event.action == "EXIT":
            return f"<font color='#9A6700'>{escaped_line}</font>"
        if event.reason == "re-entered":
            return f"<font color='#1E56A0'>{escaped_line}</font>"
        return f"<font color='#15803D'>{escaped_line}</font>"

    def append_event(self, event: ParkingEvent) -> None:
        """Append one event and auto-scroll to the newest line."""
        self._entries_html.append(self._format_event_html(event))
        self._refresh_text_box()

    def append_events(self, events: Sequence[ParkingEvent]) -> None:
        """Append multiple events and scroll to the newest line."""
        if not events:
            return
        for event in events:
            self._entries_html.append(self._format_event_html(event))
        self._refresh_text_box()

    def set_events(self, events: Sequence[ParkingEvent]) -> None:
        """Replace all displayed entries with the given event sequence."""
        self._entries_html = [self._format_event_html(event) for event in events]
        self._refresh_text_box()

    def clear(self) -> None:
        """Clear all entries from the log display."""
        self._entries_html.clear()
        self.text_box.set_text("<i>Waiting for car arrivals...</i>")

    def _refresh_text_box(self) -> None:
        if not self._entries_html:
            self.text_box.set_text("<i>Waiting for car arrivals...</i>")
            return

        self.text_box.set_text("<br>".join(self._entries_html))
        if self.text_box.scroll_bar is not None:
            self.text_box.scroll_bar.set_scroll_from_start_percentage(1.0)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the outer card frame, title, entry counter, and speed slider labels."""
        draw_card(surface, self.rect, title=self.title)

        count_font = theme.get_font(16, bold=False)
        count_surf = count_font.render(
            f"{len(self._entries_html)} entries", True, theme.TEXT_SECONDARY
        )
        surface.blit(
            count_surf,
            (self.rect.right - count_surf.get_width() - 20, self.rect.y + 18),
        )

        if self.speed_control is not None:
            self.speed_control.draw_label(surface)
