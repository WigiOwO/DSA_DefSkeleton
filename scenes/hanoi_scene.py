"""Interactive Towers of Hanoi scene (Case Study #5) with Auto Solve and speed slider."""

from dataclasses import dataclass
from typing import Optional
import pygame
import pygame_gui

from logic.hanoi import HanoiGame, generate_hanoi_solution
from ui import theme
from ui.widgets import (
    BaseScene,
    SpeedControl,
    create_back_button,
    draw_card,
    draw_header,
)


@dataclass
class DiskMoveAnimation:
    """Tracks the 3-phase arc (lift -> slide -> drop) of one moving disk."""

    source_peg: int
    dest_peg: int
    disk_size: int
    start_pos: tuple[float, float]
    end_pos: tuple[float, float]
    lift_y: float
    progress: float = 0.0


class HanoiScene(BaseScene):
    """Interactive 1-to-10 disk Towers of Hanoi puzzle scene."""

    STAGE_RECT = pygame.Rect(40, 218, 1840, 682)
    BOTTOM_RECT = pygame.Rect(40, 918, 1840, 130)
    BASE_Y = 826
    PEG_TOP_Y = 340
    LIFT_Y = 276
    DISK_HEIGHT = 38
    DISK_GAP = 4
    PEG_CENTERS_X = [410, 960, 1510]

    def __init__(self) -> None:
        super().__init__()
        self.game = HanoiGame(disk_count=3)
        self.selected_peg: Optional[int] = None
        self.active_anim: Optional[DiskMoveAnimation] = None
        self.auto_solve_queue: list[tuple[int, int]] = []
        self.is_auto_solving: bool = False
        self.status_message: str = "Click Peg 1 to pick up the top disk, or press Auto Solve."
        self.status_color: tuple[int, int, int] = theme.TEXT_SECONDARY

        self.back_button = create_back_button(self.manager)

        self.disk_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(218, 134, 74, 46),
            manager=self.manager,
        )
        self.disk_input.set_text("3")

        self.apply_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(304, 134, 138, 46),
            text="Set Disks",
            manager=self.manager,
        )
        self.reset_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(452, 134, 110, 46),
            text="Reset",
            manager=self.manager,
        )
        self.auto_solve_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(574, 134, 156, 46),
            text="Auto Solve",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.stop_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(740, 134, 108, 46),
            text="Stop",
            manager=self.manager,
            object_id="#danger_button",
        )
        self.stop_button.disable()

        self.speed_control = SpeedControl(
            pygame.Rect(1360, 938, 480, 84),
            self.manager,
            initial_value=0.50,
        )

        self._peg_hitboxes: list[pygame.Rect] = [
            pygame.Rect(center_x - 230, 250, 460, 620)
            for center_x in self.PEG_CENTERS_X
        ]

    @staticmethod
    def _disk_width(disk_size: int) -> int:
        return 84 + (disk_size - 1) * 32

    def _slot_center(self, peg_index: int, stack_height_index: int) -> tuple[float, float]:
        center_x = float(self.PEG_CENTERS_X[peg_index])
        step_y = self.DISK_HEIGHT + self.DISK_GAP
        center_y = float(
            self.BASE_Y - (self.DISK_HEIGHT // 2) - 8 - (stack_height_index * step_y)
        )
        return center_x, center_y

    def _set_status(self, message: str, color: tuple[int, int, int]) -> None:
        self.status_message = message
        self.status_color = color

    def _sync_controls_enabled(self) -> None:
        if self.is_auto_solving:
            self.disk_input.disable()
            self.apply_button.disable()
            self.reset_button.disable()
            self.auto_solve_button.disable()
            self.stop_button.enable()
        else:
            self.disk_input.enable()
            self.apply_button.enable()
            self.reset_button.enable()
            self.auto_solve_button.enable()
            self.stop_button.disable()

    def _parse_disk_count_input(self) -> Optional[int]:
        raw_text = self.disk_input.get_text().strip()
        try:
            disk_count = int(raw_text)
        except ValueError:
            self._set_status(
                "Invalid disk count: enter 1 to 10.",
                theme.ERROR_COLOR,
            )
            return None

        if disk_count < HanoiGame.MIN_DISKS or disk_count > HanoiGame.MAX_DISKS:
            self._set_status(
                f"Disk count must be between {HanoiGame.MIN_DISKS} and {HanoiGame.MAX_DISKS}.",
                theme.ERROR_COLOR,
            )
            return None
        return disk_count

    def _apply_disk_count(self) -> None:
        if self.is_auto_solving:
            return
        disk_count = self._parse_disk_count_input()
        if disk_count is None:
            return

        self.active_anim = None
        self.selected_peg = None
        self.game.reset(disk_count)
        self._set_status(
            f"Started {disk_count}-disk puzzle (min {self.game.minimum_moves()} moves).",
            theme.TEXT_SECONDARY,
        )

    def _reset_game(self) -> None:
        if self.is_auto_solving:
            return
        self.active_anim = None
        self.selected_peg = None
        self.game.reset()
        self.disk_input.set_text(str(self.game.disk_count))
        self._set_status(
            f"Puzzle reset with {self.game.disk_count} disks.",
            theme.TEXT_SECONDARY,
        )

    def _start_auto_solve(self) -> None:
        if self.is_auto_solving:
            return
        disk_count = self._parse_disk_count_input()
        if disk_count is None:
            return

        self.active_anim = None
        self.selected_peg = None
        self.game.reset(disk_count)
        self.auto_solve_queue = generate_hanoi_solution(disk_count)
        self.is_auto_solving = True
        self._set_status(
            f"Auto solving {disk_count} disks ({len(self.auto_solve_queue)} moves)...",
            theme.ACCENT_PRIMARY,
        )
        self._sync_controls_enabled()

    def _stop_auto_solve(self) -> None:
        if not self.is_auto_solving:
            return
        self.auto_solve_queue.clear()
        self.is_auto_solving = False
        self.active_anim = None
        self.selected_peg = None
        self._set_status("Auto Solve stopped.", theme.WARNING_COLOR)
        self._sync_controls_enabled()

    def _begin_move_or_instant(self, source_peg: int, dest_peg: int) -> bool:
        """Start an animated move (or commit immediately at Instant speed)."""
        allowed, message = self.game.can_move(source_peg, dest_peg)
        if not allowed:
            self._set_status(message, theme.ERROR_COLOR)
            return False

        if self.speed_control.is_instant():
            self._commit_move(source_peg, dest_peg)
            return True

        source_disks = self.game.get_peg_disks(source_peg)
        dest_disks = self.game.get_peg_disks(dest_peg)
        moving_disk = source_disks[-1]
        self.active_anim = DiskMoveAnimation(
            source_peg=source_peg,
            dest_peg=dest_peg,
            disk_size=moving_disk,
            start_pos=self._slot_center(source_peg, len(source_disks) - 1),
            end_pos=self._slot_center(dest_peg, len(dest_disks)),
            lift_y=float(self.LIFT_Y),
        )
        self._set_status(
            f"Moving disk {moving_disk} to Peg {dest_peg + 1}...",
            theme.ACCENT_PRIMARY,
        )
        return True

    def _handle_peg_click(self, peg_index: int) -> None:
        if self.is_auto_solving or self.active_anim is not None:
            return
        if self.game.is_won():
            self._set_status(
                "Puzzle solved! Press Reset or Set Disks to play again.",
                theme.SUCCESS_COLOR,
            )
            return

        if self.selected_peg is None:
            if not self.game.get_peg_disks(peg_index):
                self._set_status(
                    f"Peg {peg_index + 1} is empty. Pick a peg with disks.",
                    theme.WARNING_COLOR,
                )
                return
            self.selected_peg = peg_index
            top_disk = self.game.get_peg_disks(peg_index)[-1]
            self._set_status(
                f"Selected disk {top_disk} from Peg {peg_index + 1}. Click destination.",
                theme.ACCENT_PRIMARY,
            )
            return

        if peg_index == self.selected_peg:
            self.selected_peg = None
            self._set_status("Selection cancelled.", theme.TEXT_SECONDARY)
            return

        source_peg = self.selected_peg
        self.selected_peg = None
        self._begin_move_or_instant(source_peg, peg_index)

    def _commit_move(self, source_peg: int, dest_peg: int) -> None:
        moved, message = self.game.move_disk(source_peg, dest_peg)
        if not moved:
            self._set_status(message, theme.ERROR_COLOR)
            return

        if self.game.is_won():
            self._set_status(
                f"Solved in {self.game.move_count} moves (min {self.game.minimum_moves()})!",
                theme.SUCCESS_COLOR,
            )
        else:
            self._set_status(message, theme.TEXT_SECONDARY)

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        super().handle_event(event)

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.back_button:
                return "menu"
            if event.ui_element == self.apply_button:
                self._apply_disk_count()
            elif event.ui_element == self.reset_button:
                self._reset_game()
            elif event.ui_element == self.auto_solve_button:
                self._start_auto_solve()
            elif event.ui_element == self.stop_button:
                self._stop_auto_solve()

        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            if event.ui_element == self.disk_input:
                self._apply_disk_count()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for peg_index, hitbox in enumerate(self._peg_hitboxes):
                if hitbox.collidepoint(event.pos):
                    self._handle_peg_click(peg_index)
                    break

        return None

    def update(self, dt: float) -> Optional[str]:
        super().update(dt)

        if self.active_anim is not None:
            if self.speed_control.is_instant():
                finished = self.active_anim
                self.active_anim = None
                self._commit_move(finished.source_peg, finished.dest_peg)
            else:
                duration = max(0.04, self.speed_control.duration_seconds(0.42))
                self.active_anim.progress += dt / duration
                if self.active_anim.progress >= 1.0:
                    finished = self.active_anim
                    self.active_anim = None
                    self._commit_move(finished.source_peg, finished.dest_peg)

        if self.is_auto_solving and self.active_anim is None:
            if self.speed_control.is_instant():
                while self.auto_solve_queue:
                    src, dst = self.auto_solve_queue.pop(0)
                    self._commit_move(src, dst)
                self.is_auto_solving = False
            elif self.auto_solve_queue:
                src, dst = self.auto_solve_queue.pop(0)
                if not self._begin_move_or_instant(src, dst):
                    self.auto_solve_queue.clear()
                    self.is_auto_solving = False
            else:
                self.is_auto_solving = False

        self._sync_controls_enabled()
        return None

    def _animated_disk_center(self, anim: DiskMoveAnimation) -> tuple[float, float]:
        """Compute (x, y) along a 3-segment path: up -> across -> down."""
        progress = min(1.0, max(0.0, anim.progress))
        start_x, start_y = anim.start_pos
        end_x, end_y = anim.end_pos

        if progress < 0.30:
            local = progress / 0.30
            return start_x, start_y + (anim.lift_y - start_y) * local
        if progress < 0.70:
            local = (progress - 0.30) / 0.40
            return start_x + (end_x - start_x) * local, anim.lift_y

        local = (progress - 0.70) / 0.30
        return end_x, anim.lift_y + (end_y - anim.lift_y) * local

    def _draw_disk(
        self,
        surface: pygame.Surface,
        disk_size: int,
        center_x: float,
        center_y: float,
        highlighted: bool = False,
    ) -> None:
        width = self._disk_width(disk_size)
        rect = pygame.Rect(
            int(center_x - width / 2),
            int(center_y - self.DISK_HEIGHT / 2),
            width,
            self.DISK_HEIGHT,
        )
        color = theme.DISK_PALETTE[(disk_size - 1) % len(theme.DISK_PALETTE)]
        pygame.draw.rect(surface, color, rect, border_radius=10)
        border_color = theme.TEXT_PRIMARY if not highlighted else (250, 204, 21)
        border_width = 4 if highlighted else 2
        pygame.draw.rect(surface, border_color, rect, width=border_width, border_radius=10)

        label = theme.get_font(18, bold=True).render(str(disk_size), True, (255, 255, 255))
        surface.blit(
            label,
            (rect.centerx - label.get_width() // 2, rect.centery - label.get_height() // 2),
        )

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG_COLOR)
        draw_header(
            surface,
            "Case Study #5: Towers of Hanoi",
            "Click a source peg, then click a destination peg — or press Auto Solve.",
        )

        top_card = pygame.Rect(40, 114, 1840, 86)
        draw_card(surface, top_card)

        disk_label = theme.get_font(21, bold=True).render(
            "Disks (1–10):", True, theme.TEXT_PRIMARY
        )
        surface.blit(disk_label, (68, 143))

        moves_text = f"Moves: {self.game.move_count}  |  Min: {self.game.minimum_moves()}"
        moves_surf = theme.get_font(24, bold=True).render(
            moves_text, True, theme.ACCENT_PRIMARY
        )
        surface.blit(moves_surf, (876, 140))

        status_surf = theme.get_font(20, bold=True).render(
            self.status_message, True, self.status_color
        )
        surface.blit(
            status_surf,
            (top_card.right - status_surf.get_width() - 28, 143),
        )

        draw_card(surface, self.STAGE_RECT)

        if self.game.is_won():
            banner_rect = pygame.Rect(620, 236, 680, 48)
            pygame.draw.rect(surface, (220, 252, 231), banner_rect, border_radius=10)
            pygame.draw.rect(surface, theme.SUCCESS_COLOR, banner_rect, width=2, border_radius=10)
            win_surf = theme.get_font(24, bold=True).render(
                f"YOU WON! All {self.game.disk_count} disks reached Peg 3!",
                True,
                theme.SUCCESS_COLOR,
            )
            surface.blit(
                win_surf,
                (banner_rect.centerx - win_surf.get_width() // 2, banner_rect.y + 8),
            )

        peg_labels = ["Peg 1 (Start)", "Peg 2", "Peg 3 (Goal)"]
        for peg_index, center_x in enumerate(self.PEG_CENTERS_X):
            is_selected = self.selected_peg == peg_index
            is_goal = peg_index == HanoiGame.TARGET_PEG_INDEX

            if is_selected:
                highlight_rect = pygame.Rect(center_x - 210, 290, 420, 580)
                pygame.draw.rect(surface, theme.ACCENT_SOFT, highlight_rect, border_radius=14)
                pygame.draw.rect(
                    surface, theme.ACCENT_PRIMARY, highlight_rect, width=2, border_radius=14
                )

            pole_color = theme.PEG_SELECTED_COLOR if is_selected else theme.PEG_COLOR
            pole_rect = pygame.Rect(
                center_x - 10, self.PEG_TOP_Y, 20, self.BASE_Y - self.PEG_TOP_Y
            )
            pygame.draw.rect(surface, pole_color, pole_rect, border_radius=8)

            base_rect = pygame.Rect(center_x - 195, self.BASE_Y, 390, 18)
            base_color = theme.SUCCESS_COLOR if (is_goal and self.game.is_won()) else pole_color
            pygame.draw.rect(surface, base_color, base_rect, border_radius=8)

            lbl_color = theme.ACCENT_PRIMARY if is_selected else theme.TEXT_PRIMARY
            lbl_surf = theme.get_font(22, bold=True).render(
                peg_labels[peg_index], True, lbl_color
            )
            surface.blit(lbl_surf, (center_x - lbl_surf.get_width() // 2, self.BASE_Y + 26))

            disks = self.game.get_peg_disks(peg_index)
            for height_index, disk_size in enumerate(disks):
                is_moving_source_top = (
                    self.active_anim is not None
                    and self.active_anim.source_peg == peg_index
                    and height_index == len(disks) - 1
                )
                if is_moving_source_top:
                    continue

                center_pos = self._slot_center(peg_index, height_index)
                highlight_top = is_selected and height_index == len(disks) - 1
                self._draw_disk(
                    surface,
                    disk_size,
                    center_pos[0],
                    center_pos[1],
                    highlighted=highlight_top,
                )

        if self.active_anim is not None:
            anim_x, anim_y = self._animated_disk_center(self.active_anim)
            self._draw_disk(
                surface,
                self.active_anim.disk_size,
                anim_x,
                anim_y,
                highlighted=True,
            )

        draw_card(surface, self.BOTTOM_RECT)
        rule_font = theme.get_font(20, bold=False)
        rule_line1 = rule_font.render(
            "Rules: Move one disk at a time by clicking source peg then destination peg (or use Auto Solve).",
            True,
            theme.TEXT_PRIMARY,
        )
        rule_line2 = rule_font.render(
            "A larger disk can never sit on a smaller disk. Adjust speed anytime or press Stop to take over.",
            True,
            theme.TEXT_SECONDARY,
        )
        surface.blit(rule_line1, (72, 948))
        surface.blit(rule_line2, (72, 984))
        self.speed_control.draw_label(surface)

        self.manager.draw_ui(surface)
