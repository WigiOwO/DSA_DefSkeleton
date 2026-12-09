"""Main menu scene for selecting any of the 5 DSA case studies or quitting."""

from typing import Optional
import pygame
import pygame_gui

from ui import theme
from ui.widgets import BaseScene, draw_card


MENU_ITEMS: list[tuple[str, str, str]] = [
    (
        "stack_lot",
        "1. Parking Lot — Stack (LIFO)",
        "10-slot single-opening lane where blocking cars exit and re-enter.",
    ),
    (
        "queue_lot",
        "2. Parking Lot — Queue (FIFO)",
        "10-slot lane where front departures shift rear cars forward.",
    ),
    (
        "binary_tree",
        "3. Binary Tree (Expression)",
        "Infix expression tree builder up to 31 nodes with animated traversals.",
    ),
    (
        "bst",
        "4. Binary Search Tree",
        "Integer BST (duplicates go right) with animated build and In-order.",
    ),
    (
        "hanoi",
        "5. Towers of Hanoi",
        "Interactive 1 to 10 disk puzzle with move counter and animation speed.",
    ),
]


class MenuScene(BaseScene):
    """Main menu displaying the 5 case studies and Quit button."""

    def __init__(self) -> None:
        super().__init__()
        self._buttons: dict[pygame_gui.elements.UIButton, str] = {}
        self._card_rects: list[tuple[pygame.Rect, str]] = []

        start_y = 240
        card_width = 1040
        card_height = 106
        gap = 20
        card_x = (theme.WINDOW_WIDTH - card_width) // 2

        for index, (scene_key, label, description) in enumerate(MENU_ITEMS):
            row_y = start_y + index * (card_height + gap)
            card_rect = pygame.Rect(card_x, row_y, card_width, card_height)
            self._card_rects.append((card_rect, description))

            button = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(card_x + 24, row_y + 21, 380, 64),
                text=label,
                manager=self.manager,
                object_id="#primary_button",
            )
            self._buttons[button] = scene_key

        quit_y = start_y + len(MENU_ITEMS) * (card_height + gap) + 18
        self.quit_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(
                (theme.WINDOW_WIDTH - 260) // 2, quit_y, 260, 60
            ),
            text="Quit Application",
            manager=self.manager,
            object_id="#danger_button",
        )

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        super().handle_event(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.quit_button:
                return "quit"
            if event.ui_element in self._buttons:
                return self._buttons[event.ui_element]
        return None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG_COLOR)

        title_font = theme.get_font(52, bold=True)
        subtitle_font = theme.get_font(24, bold=False)

        title_surf = title_font.render(
            "Data Structures & Algorithms — Case Studies",
            True,
            theme.TEXT_PRIMARY,
        )
        subtitle_surf = subtitle_font.render(
            "Select a case study below to launch its interactive visualization.",
            True,
            theme.TEXT_SECONDARY,
        )

        surface.blit(
            title_surf,
            ((theme.WINDOW_WIDTH - title_surf.get_width()) // 2, 74),
        )
        surface.blit(
            subtitle_surf,
            ((theme.WINDOW_WIDTH - subtitle_surf.get_width()) // 2, 148),
        )

        desc_font = theme.get_font(21, bold=False)
        for card_rect, description in self._card_rects:
            draw_card(surface, card_rect)
            desc_surf = desc_font.render(description, True, theme.TEXT_SECONDARY)
            surface.blit(
                desc_surf,
                (card_rect.x + 430, card_rect.centery - desc_surf.get_height() // 2),
            )

        self.manager.draw_ui(surface)
