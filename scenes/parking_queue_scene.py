"""Case Study #2: Parking Lot (Queue — FIFO) scene."""

import pygame

from logic.queue_ import QueueParkingLot
from scenes.parking_base_scene import ParkingBaseScene
from ui import theme


class ParkingQueueScene(ParkingBaseScene):
    """Visualizes the 10-slot FIFO queue parking lot."""

    def __init__(self) -> None:
        super().__init__(
            scene_title="Case Study #2: Parking Lot (Queue — FIFO)",
            scene_subtitle="Front car sits at the right gate. Arrivals join the back; front departures shift cars forward.",
        )

    def _create_lot(self, car_models: list[str]) -> QueueParkingLot:
        return QueueParkingLot(car_models=car_models)

    def _build_demo_actions(self) -> list[tuple[str, int | None]]:
        """Auto Demo: reset, arrive 10 cars, depart car 1 (silent shift), then depart car 4."""
        return (
            [("reset", None)]
            + [("arrive", None) for _ in range(10)]
            + [("depart", 1), ("depart", 4)]
        )

    def _slot_screen_pos(self, slot_index: int) -> tuple[float, float]:
        """Slot 1 (front of queue) is rightmost at the exit gate; Slot 10 is leftmost."""
        visual_column = (self.SLOT_COUNT - 1) - slot_index
        x = self.LANE_START_X + visual_column * (self.SLOT_WIDTH + self.SLOT_GAP)
        return float(x), float(self.LANE_SLOT_Y)

    def _draw_lane_labels(self, surface: pygame.Surface) -> None:
        label_font = theme.get_font(17, bold=True)
        back = label_font.render("BACK OF QUEUE (New Arrivals)", True, theme.TEXT_SECONDARY)
        front = label_font.render("FRONT / GATE (Slot 1 Exit)", True, theme.SUCCESS_COLOR)
        surface.blit(back, (74, 224))
        surface.blit(front, (1186 - front.get_width(), 224))

        note_box = pygame.Rect(68, 744, 1210, 108)
        pygame.draw.rect(surface, theme.SURFACE_ALT_COLOR, note_box, border_radius=10)
        pygame.draw.rect(surface, theme.BORDER_COLOR, note_box, width=1, border_radius=10)
        note_font = theme.get_font(19, bold=False)
        line1 = note_font.render(
            "Queue (FIFO) Rule: When the front car (Slot 1) leaves, rear cars simply shift forward with no extra log entries.",
            True,
            theme.TEXT_PRIMARY,
        )
        line2 = note_font.render(
            "If a car behind others leaves, cars in front exit temporarily, then re-enter at the front while rear cars shift up.",
            True,
            theme.TEXT_SECONDARY,
        )
        surface.blit(line1, (90, 766))
        surface.blit(line2, (90, 802))
