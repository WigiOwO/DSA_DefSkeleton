"""Case Study #1: Parking Lot (Stack — LIFO) scene."""

import pygame

from logic.stack import StackParkingLot
from scenes.parking_base_scene import ParkingBaseScene
from ui import theme


class ParkingStackScene(ParkingBaseScene):
    """Visualizes the 10-slot single-opening LIFO stack parking lot."""

    def __init__(self) -> None:
        super().__init__(
            scene_title="Case Study #1: Parking Lot (Stack — LIFO)",
            scene_subtitle="Dead end on the left, single gate on the right. Cars on top must exit first.",
        )

    def _create_lot(self, car_models: list[str]) -> StackParkingLot:
        return StackParkingLot(car_models=car_models)

    def _build_demo_actions(self) -> list[tuple[str, int | None]]:
        """Auto Demo: reset, arrive 10 cars, depart car 5, then depart car 1."""
        return (
            [("reset", None)]
            + [("arrive", None) for _ in range(10)]
            + [("depart", 5), ("depart", 1)]
        )

    def _slot_screen_pos(self, slot_index: int) -> tuple[float, float]:
        """Slot 1 (bottom of stack) is at the left dead end; Slot 10 is at the gate."""
        x = self.LANE_START_X + slot_index * (self.SLOT_WIDTH + self.SLOT_GAP)
        return float(x), float(self.LANE_SLOT_Y)

    def _draw_lane_labels(self, surface: pygame.Surface) -> None:
        label_font = theme.get_font(17, bold=True)
        dead_end = label_font.render("DEAD END (Bottom of Stack)", True, theme.TEXT_SECONDARY)
        gate = label_font.render("SINGLE GATE (Top / Exit & Enter)", True, theme.SUCCESS_COLOR)
        surface.blit(dead_end, (74, 224))
        surface.blit(gate, (1186 - gate.get_width(), 224))

        note_box = pygame.Rect(68, 744, 1210, 108)
        pygame.draw.rect(surface, theme.SURFACE_ALT_COLOR, note_box, border_radius=10)
        pygame.draw.rect(surface, theme.BORDER_COLOR, note_box, width=1, border_radius=10)
        note_font = theme.get_font(19, bold=False)
        line1 = note_font.render(
            "Stack (LIFO) Rule: Cars park from Slot 1 toward the gate. The top car leaves directly.",
            True,
            theme.TEXT_PRIMARY,
        )
        line2 = note_font.render(
            "If an inner car departs, every car on top pops out to the holding area (logged EXIT), then re-enters (logged ENTER).",
            True,
            theme.TEXT_SECONDARY,
        )
        surface.blit(line1, (90, 766))
        surface.blit(line2, (90, 802))
