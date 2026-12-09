"""Shared animated scene base for Stack and Queue Parking Lots."""

from dataclasses import dataclass
from typing import Optional
import pygame
import pygame_gui

from logic.parking_types import Car, ParkingEvent
from ui import theme
from ui.car_sprites import CarSpriteBank
from ui.log_panel import LogPanel
from ui.widgets import (
    BaseScene,
    create_back_button,
    draw_card,
    draw_header,
)


@dataclass
class MovingCarSprite:
    """Single car animating smoothly between two (x, y) positions."""

    car: Car
    start_pos: tuple[float, float]
    end_pos: tuple[float, float]
    tint_color: tuple[int, int, int]
    is_unblocking: bool = False


@dataclass
class AnimationStep:
    """One atomic step in a parking arrive/depart animation sequence."""

    kind: str  # "arrive", "unblock_exit", "depart_exit", "reenter", "shift"
    duration_base: float
    moving_cars: list[MovingCarSprite]
    log_event: Optional[ParkingEvent] = None
    target_slot_index: Optional[int] = None
    car: Optional[Car] = None
    final_slots_snapshot: Optional[list[Optional[Car]]] = None
    started: bool = False


class ParkingBaseScene(BaseScene):
    """Shared layout, sprite rendering, controls, and animation engine for Cases #1 & #2."""

    LOT_CARD_RECT = pygame.Rect(40, 114, 1270, 764)
    CONTROLS_CARD_RECT = pygame.Rect(40, 896, 1270, 152)
    LOG_PANEL_RECT = pygame.Rect(1330, 114, 550, 934)

    LANE_RECT = pygame.Rect(68, 250, 1110, 178)
    STAGING_RECT = pygame.Rect(68, 530, 1110, 188)

    SLOT_COUNT = 10
    SLOT_WIDTH = 104
    SLOT_HEIGHT = 128
    SLOT_GAP = 6
    LANE_START_X = 78
    LANE_SLOT_Y = 275
    STAGING_SLOT_Y = 562
    GATE_EXIT_X = 1265

    def __init__(self, scene_title: str, scene_subtitle: str) -> None:
        super().__init__()
        self.scene_title = scene_title
        self.scene_subtitle = scene_subtitle
        self.sprite_bank = CarSpriteBank()

        self.back_button = create_back_button(self.manager)
        self.arrive_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(64, 944, 155, 54),
            text="Arrive",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.reset_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(231, 944, 128, 54),
            text="Reset",
            manager=self.manager,
        )
        self.auto_demo_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(371, 944, 168, 54),
            text="Auto Demo",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.stop_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(551, 944, 114, 54),
            text="Stop",
            manager=self.manager,
            object_id="#danger_button",
        )
        self.stop_button.disable()
        self.log_panel = LogPanel(
            self.LOG_PANEL_RECT,
            self.manager,
            title="Live Parking Log",
            include_speed_slider=True,
        )

        # Visual state updated step-by-step during animations.
        self.visual_slots: list[Optional[Car]] = [None] * self.SLOT_COUNT
        self.staging_cars: list[Car] = []
        self.anim_queue: list[AnimationStep] = []
        self.current_step: Optional[AnimationStep] = None
        self.step_progress: float = 0.0
        self._demo_actions: list[tuple[str, Optional[int]]] = []
        self.is_demo_running: bool = False

        self.lot_full_banner: bool = False
        self.status_message: str = "Click Arrive to park a car, or click any parked car to depart."
        self.status_color: tuple[int, int, int] = theme.TEXT_SECONDARY

        self.lot = self._create_lot(self.sprite_bank.model_names)

    def _create_lot(self, car_models: list[str]):
        raise NotImplementedError

    def _build_demo_actions(self) -> list[tuple[str, Optional[int]]]:
        """Return ordered ('reset'|'arrive'|'depart', car_id) demo actions."""
        raise NotImplementedError

    def _slot_screen_pos(self, slot_index: int) -> tuple[float, float]:
        """Map logical slot index (0..9) to top-left (x, y) on screen.

        Subclasses override this so Stack puts slot 0 at the dead end (left)
        while Queue puts slot 0 at the front/gate (right).
        """
        raise NotImplementedError

    def _staging_pos(self, staging_index: int) -> tuple[float, float]:
        x = self.LANE_START_X + staging_index * (self.SLOT_WIDTH + self.SLOT_GAP)
        return float(x), float(self.STAGING_SLOT_Y)

    def _slot_rect(self, slot_index: int) -> pygame.Rect:
        x, y = self._slot_screen_pos(slot_index)
        return pygame.Rect(int(x), int(y), self.SLOT_WIDTH, self.SLOT_HEIGHT)

    def is_animating(self) -> bool:
        """Return True while an animation step or queue is still running."""
        return self.current_step is not None or len(self.anim_queue) > 0

    def _sync_controls_enabled(self) -> None:
        if self.is_demo_running:
            self.arrive_button.disable()
            self.reset_button.disable()
            self.auto_demo_button.disable()
            self.stop_button.enable()
        elif self.is_animating() and not self._is_instant():
            self.arrive_button.disable()
            self.reset_button.enable()
            self.auto_demo_button.disable()
            self.stop_button.disable()
        else:
            self.arrive_button.enable()
            self.reset_button.enable()
            self.auto_demo_button.enable()
            self.stop_button.disable()

    def _is_instant(self) -> bool:
        return (
            self.log_panel.speed_control is not None
            and self.log_panel.speed_control.is_instant()
        )

    def _set_status(self, message: str, color: tuple[int, int, int]) -> None:
        self.status_message = message
        self.status_color = color

    def _handle_arrive(self) -> None:
        if self.is_animating():
            return

        before_slots = self.lot.get_slots()
        admitted, new_car, events = self.lot.arrive()
        if not admitted or new_car is None:
            self.lot_full_banner = True
            self.log_panel.append_events(events)
            self._set_status("Lot full! All 10 slots are occupied.", theme.ERROR_COLOR)
            return

        self.lot_full_banner = False
        after_slots = self.lot.get_slots()
        target_slot_index = self._find_car_slot(after_slots, new_car.car_id)
        if target_slot_index is None:
            target_slot_index = 0

        self.visual_slots = list(before_slots)
        end_pos = self._slot_screen_pos(target_slot_index)
        start_pos = (float(self.GATE_EXIT_X), end_pos[1])

        step = AnimationStep(
            kind="arrive",
            duration_base=0.45,
            moving_cars=[
                MovingCarSprite(
                    car=new_car,
                    start_pos=start_pos,
                    end_pos=end_pos,
                    tint_color=theme.CAR_DEFAULT_TINT,
                )
            ],
            log_event=events[0] if events else None,
            target_slot_index=target_slot_index,
            car=new_car,
            final_slots_snapshot=after_slots,
        )
        self.anim_queue.append(step)
        self._set_status(
            f"Car #{new_car.car_id} ({new_car.model}) arriving...",
            theme.ACCENT_PRIMARY,
        )
        self._flush_if_instant()

    def _handle_depart(self, car_id: int) -> None:
        if self.is_animating():
            return

        before_slots = self.lot.get_slots()
        departed, events = self.lot.depart(car_id)
        if not departed:
            return

        self.lot_full_banner = False
        after_slots = self.lot.get_slots()
        self.visual_slots = list(before_slots)
        self.staging_cars = []

        self.anim_queue.extend(
            self._build_depart_steps(before_slots, after_slots, events, car_id)
        )
        self._set_status(f"Processing departure for Car #{car_id}...", theme.ACCENT_PRIMARY)
        self._flush_if_instant()

    def _build_depart_steps(
        self,
        before_slots: list[Optional[Car]],
        after_slots: list[Optional[Car]],
        events: list[ParkingEvent],
        departing_car_id: int,
    ) -> list[AnimationStep]:
        """Build visual animation steps matching the authoritative event sequence."""
        steps: list[AnimationStep] = []
        sim_slots: list[Optional[Car]] = list(before_slots)
        sim_staging: list[Car] = []
        has_shifted = False

        for event in events:
            if event.car_id is None:
                continue

            if event.action == "EXIT" and event.reason != "departed":
                slot_idx = self._find_car_slot(sim_slots, event.car_id)
                if slot_idx is None:
                    continue
                car = sim_slots[slot_idx]
                assert car is not None
                sim_slots[slot_idx] = None
                staging_idx = len(sim_staging)
                sim_staging.append(car)

                steps.append(
                    AnimationStep(
                        kind="unblock_exit",
                        duration_base=0.38,
                        moving_cars=[
                            MovingCarSprite(
                                car=car,
                                start_pos=self._slot_screen_pos(slot_idx),
                                end_pos=self._staging_pos(staging_idx),
                                tint_color=theme.CAR_UNBLOCKING_TINT,
                                is_unblocking=True,
                            )
                        ],
                        log_event=event,
                        car=car,
                    )
                )

            elif event.action == "EXIT" and event.reason == "departed":
                slot_idx = self._find_car_slot(sim_slots, event.car_id)
                if slot_idx is None:
                    continue
                car = sim_slots[slot_idx]
                assert car is not None
                sim_slots[slot_idx] = None
                start_pos = self._slot_screen_pos(slot_idx)
                end_pos = (float(self.GATE_EXIT_X), start_pos[1])

                steps.append(
                    AnimationStep(
                        kind="depart_exit",
                        duration_base=0.48,
                        moving_cars=[
                            MovingCarSprite(
                                car=car,
                                start_pos=start_pos,
                                end_pos=end_pos,
                                tint_color=theme.CAR_DEPARTING_TINT,
                            )
                        ],
                        log_event=event,
                        car=car,
                    )
                )

                # If cars remain inside the lot in Queue mode, shift them forward
                # before any unblocking cars re-enter at the front.
                shift_step = self._build_shift_step_if_needed(sim_slots, after_slots)
                if shift_step is not None:
                    steps.append(shift_step)
                    has_shifted = True

            elif event.action == "ENTER" and event.reason == "re-entered":
                if not has_shifted:
                    shift_step = self._build_shift_step_if_needed(sim_slots, after_slots)
                    if shift_step is not None:
                        steps.append(shift_step)
                        has_shifted = True

                staging_idx = self._find_staging_index(sim_staging, event.car_id)
                target_slot = self._find_car_slot(after_slots, event.car_id)
                if staging_idx is None or target_slot is None:
                    continue
                car = sim_staging.pop(staging_idx)
                sim_slots[target_slot] = car

                steps.append(
                    AnimationStep(
                        kind="reenter",
                        duration_base=0.38,
                        moving_cars=[
                            MovingCarSprite(
                                car=car,
                                start_pos=self._staging_pos(staging_idx),
                                end_pos=self._slot_screen_pos(target_slot),
                                tint_color=theme.CAR_UNBLOCKING_TINT,
                                is_unblocking=True,
                            )
                        ],
                        log_event=event,
                        target_slot_index=target_slot,
                        car=car,
                    )
                )

        if not has_shifted:
            shift_step = self._build_shift_step_if_needed(sim_slots, after_slots)
            if shift_step is not None:
                steps.append(shift_step)

        return steps

    def _build_shift_step_if_needed(
        self,
        sim_slots: list[Optional[Car]],
        after_slots: list[Optional[Car]],
    ) -> Optional[AnimationStep]:
        """Create a silent shift-up animation when remaining cars change slots."""
        moving_cars: list[MovingCarSprite] = []
        updated_slots = list(sim_slots)

        for old_idx, car in enumerate(sim_slots):
            if car is None:
                continue
            new_idx = self._find_car_slot(after_slots, car.car_id)
            if new_idx is not None and new_idx != old_idx:
                moving_cars.append(
                    MovingCarSprite(
                        car=car,
                        start_pos=self._slot_screen_pos(old_idx),
                        end_pos=self._slot_screen_pos(new_idx),
                        tint_color=theme.CAR_DEFAULT_TINT,
                    )
                )
                updated_slots[old_idx] = None

        if not moving_cars:
            return None

        for mover in moving_cars:
            new_idx = self._find_car_slot(after_slots, mover.car.car_id)
            if new_idx is not None:
                updated_slots[new_idx] = mover.car

        # Mutate sim_slots in place so subsequent steps see the shifted positions.
        sim_slots[:] = updated_slots
        return AnimationStep(
            kind="shift",
            duration_base=0.34,
            moving_cars=moving_cars,
            final_slots_snapshot=list(updated_slots),
        )

    @staticmethod
    def _find_car_slot(slots: list[Optional[Car]], car_id: int) -> Optional[int]:
        for index, car in enumerate(slots):
            if car is not None and car.car_id == car_id:
                return index
        return None

    @staticmethod
    def _find_staging_index(staging: list[Car], car_id: int) -> Optional[int]:
        for index, car in enumerate(staging):
            if car.car_id == car_id:
                return index
        return None

    def _begin_step(self, step: AnimationStep) -> None:
        step.started = True
        if step.log_event is not None:
            # Section 5.5: each log entry appears the moment its animation starts.
            self.log_panel.append_event(step.log_event)

        if step.kind in ("unblock_exit", "depart_exit") and step.car is not None:
            slot_idx = self._find_car_slot(self.visual_slots, step.car.car_id)
            if slot_idx is not None:
                self.visual_slots[slot_idx] = None
        elif step.kind == "reenter" and step.car is not None:
            staging_idx = self._find_staging_index(self.staging_cars, step.car.car_id)
            if staging_idx is not None:
                self.staging_cars.pop(staging_idx)
        elif step.kind == "shift":
            for mover in step.moving_cars:
                slot_idx = self._find_car_slot(self.visual_slots, mover.car.car_id)
                if slot_idx is not None:
                    self.visual_slots[slot_idx] = None

    def _finish_step(self, step: AnimationStep) -> None:
        if step.kind == "arrive" and step.car is not None and step.target_slot_index is not None:
            self.visual_slots[step.target_slot_index] = step.car
        elif step.kind == "unblock_exit" and step.car is not None:
            self.staging_cars.append(step.car)
        elif step.kind == "reenter" and step.car is not None and step.target_slot_index is not None:
            self.visual_slots[step.target_slot_index] = step.car
        elif step.kind == "shift" and step.final_slots_snapshot is not None:
            self.visual_slots = list(step.final_slots_snapshot)

    def _flush_if_instant(self) -> None:
        if not self._is_instant():
            self._sync_controls_enabled()
            return

        if self.current_step is not None:
            if not self.current_step.started:
                self._begin_step(self.current_step)
            self._finish_step(self.current_step)
            self.current_step = None

        while self.anim_queue:
            step = self.anim_queue.pop(0)
            self._begin_step(step)
            self._finish_step(step)

        self.visual_slots = self.lot.get_slots()
        self.staging_cars.clear()
        self.step_progress = 0.0
        self._set_status(
            f"Updated instantly ({self.lot.occupied_count}/10 slots occupied).",
            theme.TEXT_SECONDARY,
        )
        self._sync_controls_enabled()

    def _handle_reset(self) -> None:
        self._demo_actions.clear()
        self.is_demo_running = False
        self.anim_queue.clear()
        self.current_step = None
        self.step_progress = 0.0
        self.lot.reset()
        self.visual_slots = self.lot.get_slots()
        self.staging_cars.clear()
        self.log_panel.clear()
        self.lot_full_banner = False
        self._set_status("Parking lot reset. Ready for arrivals.", theme.TEXT_SECONDARY)
        self._sync_controls_enabled()

    def _start_auto_demo(self) -> None:
        if self.is_demo_running or self.is_animating():
            return
        self._demo_actions = self._build_demo_actions()
        self.is_demo_running = True
        self._set_status("Running Auto Demo...", theme.ACCENT_PRIMARY)
        self._sync_controls_enabled()

    def _stop_auto_demo(self) -> None:
        if not self.is_demo_running:
            return
        self._demo_actions.clear()
        self.is_demo_running = False
        self._set_status("Auto Demo stopped.", theme.WARNING_COLOR)
        self._sync_controls_enabled()

    def _step_demo_queue(self) -> None:
        """Execute queued demo actions through the same real arrive/depart paths."""
        while self.is_demo_running and not self.is_animating():
            if not self._demo_actions:
                self.is_demo_running = False
                self._set_status(
                    f"Auto Demo complete ({self.lot.occupied_count}/10 slots occupied).",
                    theme.SUCCESS_COLOR,
                )
                break

            action_kind, target_car_id = self._demo_actions.pop(0)
            if action_kind == "reset":
                # Keep demo running across the internal reset.
                self.anim_queue.clear()
                self.current_step = None
                self.step_progress = 0.0
                self.lot.reset()
                self.visual_slots = self.lot.get_slots()
                self.staging_cars.clear()
                self.log_panel.clear()
                self.lot_full_banner = False
            elif action_kind == "arrive":
                self._handle_arrive()
            elif action_kind == "depart" and target_car_id is not None:
                self._handle_depart(target_car_id)

            if not self._is_instant():
                break

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        super().handle_event(event)

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.back_button:
                return "menu"
            if event.ui_element == self.auto_demo_button:
                self._start_auto_demo()
            elif event.ui_element == self.stop_button:
                self._stop_auto_demo()
            elif not self.is_demo_running:
                if event.ui_element == self.arrive_button:
                    self._handle_arrive()
                elif event.ui_element == self.reset_button:
                    self._handle_reset()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not self.is_demo_running and not self.is_animating():
                for slot_index in range(self.SLOT_COUNT):
                    car = self.visual_slots[slot_index]
                    if car is not None and self._slot_rect(slot_index).collidepoint(event.pos):
                        self._handle_depart(car.car_id)
                        break

        return None

    def update(self, dt: float) -> Optional[str]:
        super().update(dt)

        if self._is_instant() and self.is_animating():
            self._flush_if_instant()

        if self.is_demo_running and not self.is_animating():
            self._step_demo_queue()
            self._sync_controls_enabled()
            if not self.is_animating():
                return None

        if self.current_step is None and self.anim_queue:
            self.current_step = self.anim_queue.pop(0)
            self.step_progress = 0.0
            self._begin_step(self.current_step)

        if self.current_step is not None:
            speed_ctrl = self.log_panel.speed_control
            duration = (
                speed_ctrl.duration_seconds(self.current_step.duration_base)
                if speed_ctrl is not None
                else self.current_step.duration_base
            )
            duration = max(0.04, duration)
            self.step_progress += dt / duration
            if self.step_progress >= 1.0:
                self._finish_step(self.current_step)
                self.current_step = None
                self.step_progress = 0.0
                if not self.anim_queue:
                    self.visual_slots = self.lot.get_slots()
                    self.staging_cars.clear()
                    if self.is_demo_running:
                        self._step_demo_queue()
                    else:
                        self._set_status(
                            f"Ready ({self.lot.occupied_count}/10 slots). Click Arrive or click a car.",
                            theme.TEXT_SECONDARY,
                        )

        self._sync_controls_enabled()
        return None

    def _draw_car_at(
        self,
        surface: pygame.Surface,
        car: Car,
        top_left: tuple[float, float],
        tint_color: tuple[int, int, int],
        is_unblocking: bool = False,
    ) -> None:
        card_rect = pygame.Rect(int(top_left[0]), int(top_left[1]), self.SLOT_WIDTH, self.SLOT_HEIGHT)

        if is_unblocking:
            pygame.draw.rect(surface, (254, 243, 199), card_rect, border_radius=8)
            pygame.draw.rect(surface, theme.CAR_UNBLOCKING_BORDER, card_rect, width=2, border_radius=8)
        elif tint_color == theme.CAR_DEPARTING_TINT:
            pygame.draw.rect(surface, (254, 226, 226), card_rect, border_radius=8)
            pygame.draw.rect(surface, theme.CAR_DEPARTING_TINT, card_rect, width=2, border_radius=8)
        else:
            pygame.draw.rect(surface, theme.SURFACE_COLOR, card_rect, border_radius=8)
            pygame.draw.rect(surface, theme.BORDER_COLOR, card_rect, width=2, border_radius=8)

        # Car ID badge at top of slot card.
        id_font = theme.get_font(17, bold=True)
        id_color = theme.CAR_UNBLOCKING_BORDER if is_unblocking else tint_color
        id_surf = id_font.render(f"#{car.car_id}", True, id_color)
        surface.blit(id_surf, (card_rect.centerx - id_surf.get_width() // 2, card_rect.y + 6))

        # Sprite (or fallback rectangle if sprite unavailable).
        sprite_surface = self.sprite_bank.get_car_surface(
            car.model,
            tint_color=tint_color,
            max_width=self.SLOT_WIDTH - 14,
            max_height=52,
        )
        sprite_area_y = card_rect.y + 34
        if sprite_surface is not None:
            sprite_x = card_rect.centerx - sprite_surface.get_width() // 2
            sprite_y = sprite_area_y + (52 - sprite_surface.get_height()) // 2
            surface.blit(sprite_surface, (sprite_x, sprite_y))
        else:
            fallback_rect = pygame.Rect(card_rect.x + 10, sprite_area_y + 8, self.SLOT_WIDTH - 20, 36)
            pygame.draw.rect(surface, tint_color, fallback_rect, border_radius=6)
            if is_unblocking:
                pygame.draw.rect(surface, theme.CAR_UNBLOCKING_BORDER, fallback_rect, width=2, border_radius=6)

        # Model label at bottom of slot card.
        model_font = theme.get_font(14, bold=True)
        model_surf = model_font.render(car.model, True, theme.TEXT_PRIMARY)
        surface.blit(
            model_surf,
            (card_rect.centerx - model_surf.get_width() // 2, card_rect.bottom - 26),
        )

    def _draw_lane_labels(self, surface: pygame.Surface) -> None:
        """Override in subclasses to label Dead End vs Gate and Front vs Back."""
        raise NotImplementedError

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG_COLOR)
        draw_header(surface, self.scene_title, self.scene_subtitle)

        draw_card(surface, self.LOT_CARD_RECT)
        draw_card(surface, self.CONTROLS_CARD_RECT)

        # Occupancy & color legend inside top of Parking Lot card.
        occ_font = theme.get_font(22, bold=True)
        occ_surf = occ_font.render(
            f"Occupied: {self.lot.occupied_count} / {self.SLOT_COUNT}",
            True,
            theme.TEXT_PRIMARY,
        )
        surface.blit(occ_surf, (68, 134))

        legend_items = [
            ("Parked", theme.CAR_DEFAULT_TINT),
            ("Departing", theme.CAR_DEPARTING_TINT),
            ("Moving to Unblock", theme.CAR_UNBLOCKING_TINT),
        ]
        legend_x = 340
        legend_font = theme.get_font(17, bold=True)
        for text, swatch_color in legend_items:
            pygame.draw.rect(surface, swatch_color, (legend_x, 140, 18, 18), border_radius=4)
            lbl = legend_font.render(text, True, theme.TEXT_SECONDARY)
            surface.blit(lbl, (legend_x + 26, 137))
            legend_x += 36 + lbl.get_width() + 24

        if self.lot_full_banner:
            banner_rect = pygame.Rect(68, 182, 1210, 44)
            pygame.draw.rect(surface, (254, 226, 226), banner_rect, border_radius=8)
            pygame.draw.rect(surface, theme.ERROR_COLOR, banner_rect, width=2, border_radius=8)
            warn_surf = theme.get_font(21, bold=True).render(
                "LOT FULL: All 10 parking slots are occupied. Click a parked car to depart.",
                True,
                theme.ERROR_COLOR,
            )
            surface.blit(
                warn_surf,
                (banner_rect.centerx - warn_surf.get_width() // 2, banner_rect.y + 8),
            )

        # Main parking lane background.
        pygame.draw.rect(surface, theme.LANE_BG_COLOR, self.LANE_RECT, border_radius=12)
        pygame.draw.rect(surface, theme.BORDER_COLOR, self.LANE_RECT, width=2, border_radius=12)

        # Dead-end wall on left, single opening gate markers on right.
        pygame.draw.rect(surface, theme.PEG_COLOR, (68, 250, 10, 178), border_radius=4)
        pygame.draw.line(surface, theme.SUCCESS_COLOR, (1178, 252), (1178, 274), 5)
        pygame.draw.line(surface, theme.SUCCESS_COLOR, (1178, 404), (1178, 426), 5)

        self._draw_lane_labels(surface)

        # Draw 10 parking slot outlines and parked cars.
        slot_num_font = theme.get_font(14, bold=True)
        for slot_index in range(self.SLOT_COUNT):
            slot_rect = self._slot_rect(slot_index)
            pygame.draw.rect(surface, (238, 242, 248), slot_rect, border_radius=8)
            pygame.draw.rect(surface, theme.BORDER_COLOR, slot_rect, width=1, border_radius=8)

            slot_label = slot_num_font.render(f"Slot {slot_index + 1}", True, theme.TEXT_SECONDARY)
            surface.blit(
                slot_label,
                (slot_rect.centerx - slot_label.get_width() // 2, slot_rect.bottom + 8),
            )

            parked_car = self.visual_slots[slot_index]
            if parked_car is not None:
                self._draw_car_at(
                    surface,
                    parked_car,
                    (float(slot_rect.x), float(slot_rect.y)),
                    tint_color=theme.CAR_DEFAULT_TINT,
                )

        # Staging area outside the gate for cars temporarily moved out.
        staging_title = theme.get_font(19, bold=True).render(
            "Temporary Holding Area (Outside Gate — Unblocking Cars)",
            True,
            theme.TEXT_SECONDARY,
        )
        surface.blit(staging_title, (68, 496))
        pygame.draw.rect(surface, theme.SURFACE_ALT_COLOR, self.STAGING_RECT, border_radius=12)
        pygame.draw.rect(surface, theme.BORDER_COLOR, self.STAGING_RECT, width=2, border_radius=12)

        for staging_idx, staging_car in enumerate(self.staging_cars):
            pos = self._staging_pos(staging_idx)
            self._draw_car_at(
                surface,
                staging_car,
                pos,
                tint_color=theme.CAR_UNBLOCKING_TINT,
                is_unblocking=True,
            )

        # Draw currently animating cars on top of lane & staging area.
        if self.current_step is not None:
            t = min(1.0, max(0.0, self.step_progress))
            for mover in self.current_step.moving_cars:
                cur_x = mover.start_pos[0] + (mover.end_pos[0] - mover.start_pos[0]) * t
                cur_y = mover.start_pos[1] + (mover.end_pos[1] - mover.start_pos[1]) * t
                self._draw_car_at(
                    surface,
                    mover.car,
                    (cur_x, cur_y),
                    tint_color=mover.tint_color,
                    is_unblocking=mover.is_unblocking,
                )

        # Status & instructions in bottom controls card.
        status_surf = theme.get_font(20, bold=True).render(
            self.status_message, True, self.status_color
        )
        hint_surf = theme.get_font(17, bold=False).render(
            "Click 'Arrive', click any parked car to depart, or run 'Auto Demo'.",
            True,
            theme.TEXT_SECONDARY,
        )
        surface.blit(status_surf, (688, 934))
        surface.blit(hint_surf, (688, 976))

        self.log_panel.draw(surface)
        self.manager.draw_ui(surface)
