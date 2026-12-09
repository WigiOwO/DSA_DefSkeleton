"""Case Study #4: Binary Search Tree scene with animated insertion paths, layout shifts, and In-order traversal."""

from typing import Optional
import pygame
import pygame_gui

from logic.bst import BSTNode, BinarySearchTree, parse_bst_inputs
from ui import theme
from ui.tree_draw import draw_tree_edge, draw_tree_node, wrap_text_lines
from ui.widgets import (
    BaseScene,
    SpeedControl,
    create_back_button,
    draw_card,
    draw_header,
)


class BSTScene(BaseScene):
    """Interactive Binary Search Tree builder and animator (max 31 integers)."""

    INPUT_CARD_RECT = pygame.Rect(40, 114, 1840, 146)
    CANVAS_RECT = pygame.Rect(40, 276, 1840, 558)
    OUTPUT_CARD_RECT = pygame.Rect(40, 848, 1840, 200)

    SAMPLE_COUNT = "8"
    SAMPLE_VALUES = "50, 30, 70, 20, 40, 60, 80, 40"

    def __init__(self) -> None:
        super().__init__()
        self.tree: Optional[BinarySearchTree] = None
        self.parsed_values: list[int] = []
        self.pending_values: list[int] = []

        # Layout & animation state.
        self.mode: str = "idle"  # "idle", "build_compare", "build_shift", "traverse"
        self.rendered_positions: dict[int, tuple[float, float]] = {}
        self.start_positions: dict[int, tuple[float, float]] = {}
        self.target_positions: dict[int, tuple[float, float]] = {}
        self.current_radius: int = 28
        self.start_radius: int = 28
        self.target_radius: int = 28
        self.duplicate_node_ids: set[int] = set()
        self.seen_values: set[int] = set()

        # Comparison path animation state.
        self.inserting_value: Optional[int] = None
        self.compare_path: list[BSTNode] = []
        self.active_compare_node: Optional[BSTNode] = None
        self.new_inserted_node: Optional[BSTNode] = None
        self.phase_timer: float = 0.0
        self.shift_progress: float = 0.0

        # Traversal animation state.
        self.traversal_queue: list[BSTNode] = []
        self.visited_node_ids: set[int] = set()
        self.current_traversal_node: Optional[BSTNode] = None
        self.traversal_sequence: list[int] = []

        self.status_message: str = (
            "Enter node count and integers, or click Load Sample."
        )
        self.status_color: tuple[int, int, int] = theme.TEXT_SECONDARY

        self.back_button = create_back_button(self.manager)

        self.count_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(245, 134, 80, 44),
            manager=self.manager,
        )
        self.values_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(450, 134, 520, 44),
            manager=self.manager,
        )

        self.build_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(986, 132, 155, 48),
            text="Build BST",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.sample_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1153, 132, 168, 48),
            text="Load Sample",
            manager=self.manager,
        )
        self.replay_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1333, 132, 172, 48),
            text="Replay Build",
            manager=self.manager,
        )
        self.clear_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1517, 132, 132, 48),
            text="Clear",
            manager=self.manager,
            object_id="#danger_button",
        )
        self.skip_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1661, 132, 175, 48),
            text="Stop / Skip",
            manager=self.manager,
            object_id="#danger_button",
        )

        # Output / Traversal controls in bottom card.
        self.inorder_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(68, 900, 220, 46),
            text="Animate In-order",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.speed_control = SpeedControl(
            pygame.Rect(1360, 882, 480, 84),
            self.manager,
            initial_value=0.50,
        )

        self._sync_controls_enabled()

    def _set_status(self, message: str, color: tuple[int, int, int]) -> None:
        self.status_message = message
        self.status_color = color

    def _is_animating(self) -> bool:
        return self.mode != "idle"

    def _sync_controls_enabled(self) -> None:
        if self._is_animating():
            self.count_input.disable()
            self.values_input.disable()
            self.build_button.disable()
            self.sample_button.disable()
            self.replay_button.disable()
            self.clear_button.disable()
            self.inorder_button.disable()
            self.skip_button.enable()
        else:
            self.count_input.enable()
            self.values_input.enable()
            self.build_button.enable()
            self.sample_button.enable()
            self.clear_button.enable()
            self.skip_button.disable()
            if self.tree is not None and self.tree.root is not None:
                self.replay_button.enable()
                self.inorder_button.enable()
            else:
                self.replay_button.disable()
                self.inorder_button.disable()

    def _compute_layout_for_tree(
        self, bst: BinarySearchTree
    ) -> tuple[dict[int, tuple[float, float]], int]:
        """Compute auto-scaled `(x, y)` positions and radius for all nodes in `bst`."""
        positions: dict[int, tuple[float, float]] = {}
        layout = bst.compute_inorder_layout()
        if not layout:
            return positions, 28

        total_nodes = len(layout)
        max_depth = max(depth for _, _, depth in layout)

        pad_x = 76
        pad_top = 52
        pad_bottom = 48
        usable_w = self.CANVAS_RECT.width - (2 * pad_x)
        usable_h = self.CANVAS_RECT.height - pad_top - pad_bottom

        col_step = usable_w / max(1, total_nodes - 1) if total_nodes > 1 else usable_w
        row_step = usable_h / max(1, max_depth) if max_depth > 0 else usable_h
        radius = max(15, min(30, int(min(col_step * 0.42, row_step * 0.36))))

        for node, rank, depth in layout:
            pos_x = (
                float(self.CANVAS_RECT.centerx)
                if total_nodes == 1
                else float(self.CANVAS_RECT.x + pad_x + rank * col_step)
            )
            pos_y = (
                float(self.CANVAS_RECT.y + 110)
                if max_depth == 0
                else float(self.CANVAS_RECT.y + pad_top + depth * row_step)
            )
            positions[node.node_id] = (pos_x, pos_y)

        return positions, radius

    def _reset_traversal_display(self) -> None:
        self.traversal_queue.clear()
        self.visited_node_ids.clear()
        self.current_traversal_node = None
        self.traversal_sequence.clear()
        self.phase_timer = 0.0

    def _load_sample(self) -> None:
        if self._is_animating():
            return
        self.count_input.set_text(self.SAMPLE_COUNT)
        self.values_input.set_text(self.SAMPLE_VALUES)
        self._build_tree()

    def _clear(self) -> None:
        if self._is_animating():
            return
        self.count_input.set_text("")
        self.values_input.set_text("")
        self.tree = None
        self.parsed_values.clear()
        self.pending_values.clear()
        self.rendered_positions.clear()
        self.duplicate_node_ids.clear()
        self.seen_values.clear()
        self._reset_traversal_display()
        self._set_status(
            "Cleared. Enter node count and integers, or click Load Sample.",
            theme.TEXT_SECONDARY,
        )
        self._sync_controls_enabled()

    def _build_tree(self) -> None:
        if self._is_animating():
            return
        try:
            values = parse_bst_inputs(
                self.count_input.get_text(),
                self.values_input.get_text(),
            )
        except ValueError as error:
            self._set_status(str(error), theme.ERROR_COLOR)
            return

        self.parsed_values = values
        self._start_build_animation()

    def _start_build_animation(self) -> None:
        if not self.parsed_values:
            return
        self._reset_traversal_display()
        self.tree = BinarySearchTree()
        self.pending_values = list(self.parsed_values)
        self.rendered_positions.clear()
        self.start_positions.clear()
        self.target_positions.clear()
        self.duplicate_node_ids.clear()
        self.seen_values.clear()
        self.inserting_value = None
        self.compare_path.clear()
        self.active_compare_node = None
        self.new_inserted_node = None
        self.phase_timer = 0.0
        self.shift_progress = 0.0
        self.mode = "build_compare"

        if self.speed_control.is_instant():
            self._finish_animation_immediately()
        else:
            self._begin_next_insertion()
        self._sync_controls_enabled()

    def _begin_next_insertion(self) -> None:
        """Pop the next number and trace its comparison path before shifting layout."""
        assert self.tree is not None
        if not self.pending_values:
            self.mode = "idle"
            self.inserting_value = None
            self.active_compare_node = None
            self.new_inserted_node = None
            self._set_status(
                f"Built BST ({self.tree.node_count} nodes). Duplicates highlighted in gold (right subtree).",
                theme.SUCCESS_COLOR,
            )
            return

        next_val = self.pending_values.pop(0)
        self.inserting_value = next_val
        is_duplicate = next_val in self.seen_values
        if not is_duplicate:
            self.seen_values.add(next_val)

        # Snapshot existing positions BEFORE modifying tree geometry so existing
        # nodes stay put while the comparison highlight walks down the tree.
        previous_positions = dict(self.rendered_positions)
        previous_radius = self.current_radius

        new_node, comparison_path = self.tree.insert_with_path(next_val)
        if is_duplicate:
            self.duplicate_node_ids.add(new_node.node_id)

        self.new_inserted_node = new_node
        self.compare_path = list(comparison_path)
        self.start_positions = previous_positions
        self.start_radius = previous_radius
        self.target_positions, self.target_radius = self._compute_layout_for_tree(self.tree)

        if self.compare_path:
            self.mode = "build_compare"
            self._advance_compare_step()
        else:
            # First node (root) has no comparison path; place immediately.
            self._enter_shift_phase()

    def _advance_compare_step(self) -> None:
        if not self.compare_path:
            self._enter_shift_phase()
            return
        self.active_compare_node = self.compare_path.pop(0)
        self.phase_timer = 0.0
        assert self.inserting_value is not None
        direction = (
            "< (go left)"
            if self.inserting_value < self.active_compare_node.value
            else ">= (go right)"
        )
        self._set_status(
            f"Inserting {self.inserting_value}: comparing with {self.active_compare_node.value} -> {direction}",
            theme.ACCENT_PRIMARY,
        )

    def _enter_shift_phase(self) -> None:
        assert self.new_inserted_node is not None
        self.active_compare_node = None
        self.mode = "build_shift"
        self.shift_progress = 0.0

        # New node spawns near its target (or parent's previous position) and
        # existing nodes smoothly slide from start_positions to target_positions.
        if self.new_inserted_node.node_id not in self.start_positions:
            self.start_positions[self.new_inserted_node.node_id] = self.target_positions[
                self.new_inserted_node.node_id
            ]
        self.rendered_positions = dict(self.start_positions)
        self._set_status(
            f"Placing node {self.new_inserted_node.value}...",
            theme.ACCENT_PRIMARY,
        )

    def _start_inorder_animation(self) -> None:
        if self.tree is None or self.tree.root is None or self._is_animating():
            return
        self._reset_traversal_display()
        self.traversal_queue = self.tree.inorder_nodes()
        self.mode = "traverse"
        if self.speed_control.is_instant():
            self._finish_animation_immediately()
        else:
            self._advance_traversal_step()
        self._sync_controls_enabled()

    def _advance_traversal_step(self) -> None:
        if not self.traversal_queue:
            self.mode = "idle"
            self.current_traversal_node = None
            self._set_status("In-order traversal complete.", theme.SUCCESS_COLOR)
            return
        next_node = self.traversal_queue.pop(0)
        self.current_traversal_node = next_node
        self.visited_node_ids.add(next_node.node_id)
        self.traversal_sequence.append(next_node.value)
        self.phase_timer = 0.0
        self._set_status(
            f"In-order: visiting {next_node.value}...",
            theme.ACCENT_PRIMARY,
        )

    def _finish_animation_immediately(self) -> None:
        if self.mode in ("build_compare", "build_shift") and self.tree is not None:
            while self.pending_values:
                val = self.pending_values.pop(0)
                is_dup = val in self.seen_values
                if not is_dup:
                    self.seen_values.add(val)
                new_node, _ = self.tree.insert_with_path(val)
                if is_dup:
                    self.duplicate_node_ids.add(new_node.node_id)

            final_pos, final_radius = self._compute_layout_for_tree(self.tree)
            self.rendered_positions = final_pos
            self.current_radius = final_radius
            self.compare_path.clear()
            self.active_compare_node = None
            self.new_inserted_node = None
            self.inserting_value = None
            self.mode = "idle"
            self._set_status(
                f"Built BST ({self.tree.node_count} nodes). Duplicates highlighted in gold (right subtree).",
                theme.SUCCESS_COLOR,
            )

        elif self.mode == "traverse":
            while self.traversal_queue:
                node = self.traversal_queue.pop(0)
                self.visited_node_ids.add(node.node_id)
                self.traversal_sequence.append(node.value)
            self.current_traversal_node = None
            self.mode = "idle"
            self._set_status("In-order traversal complete.", theme.SUCCESS_COLOR)

        self._sync_controls_enabled()

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        super().handle_event(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.back_button:
                return "menu"
            if event.ui_element == self.skip_button:
                self._finish_animation_immediately()
            elif not self._is_animating():
                if event.ui_element == self.build_button:
                    self._build_tree()
                elif event.ui_element == self.sample_button:
                    self._load_sample()
                elif event.ui_element == self.replay_button:
                    self._start_build_animation()
                elif event.ui_element == self.clear_button:
                    self._clear()
                elif event.ui_element == self.inorder_button:
                    self._start_inorder_animation()
        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            if (
                event.ui_element in (self.count_input, self.values_input)
                and not self._is_animating()
            ):
                self._build_tree()
        return None

    def update(self, dt: float) -> Optional[str]:
        super().update(dt)

        if self._is_animating() and self.speed_control.is_instant():
            self._finish_animation_immediately()
            return None

        if self.mode == "build_compare":
            step_dur = max(0.06, self.speed_control.duration_seconds(0.36))
            self.phase_timer += dt
            if self.phase_timer >= step_dur:
                self._advance_compare_step()

        elif self.mode == "build_shift":
            shift_dur = max(0.05, self.speed_control.duration_seconds(0.35))
            self.shift_progress += dt / shift_dur
            t = min(1.0, max(0.0, self.shift_progress))

            interpolated: dict[int, tuple[float, float]] = {}
            for node_id, end_xy in self.target_positions.items():
                start_xy = self.start_positions.get(node_id, end_xy)
                cur_x = start_xy[0] + (end_xy[0] - start_xy[0]) * t
                cur_y = start_xy[1] + (end_xy[1] - start_xy[1]) * t
                interpolated[node_id] = (cur_x, cur_y)
            self.rendered_positions = interpolated
            self.current_radius = int(
                round(self.start_radius + (self.target_radius - self.start_radius) * t)
            )

            if self.shift_progress >= 1.0:
                self.rendered_positions = dict(self.target_positions)
                self.current_radius = self.target_radius
                self.new_inserted_node = None
                self._begin_next_insertion()

        elif self.mode == "traverse":
            step_dur = max(0.06, self.speed_control.duration_seconds(0.45))
            self.phase_timer += dt
            if self.phase_timer >= step_dur:
                self._advance_traversal_step()

        self._sync_controls_enabled()
        return None

    def _draw_edges(self, surface: pygame.Surface, node: Optional[BSTNode]) -> None:
        if node is None or node.node_id not in self.rendered_positions:
            return
        parent_pos = (
            int(self.rendered_positions[node.node_id][0]),
            int(self.rendered_positions[node.node_id][1]),
        )
        for child in (node.left, node.right):
            if child is None or child.node_id not in self.rendered_positions:
                continue
            child_pos = (
                int(self.rendered_positions[child.node_id][0]),
                int(self.rendered_positions[child.node_id][1]),
            )
            draw_tree_edge(surface, parent_pos, child_pos)
            self._draw_edges(surface, child)

    def _draw_nodes(self, surface: pygame.Surface, node: Optional[BSTNode]) -> None:
        if node is None or node.node_id not in self.rendered_positions:
            return
        pos = (
            int(self.rendered_positions[node.node_id][0]),
            int(self.rendered_positions[node.node_id][1]),
        )
        is_dup = node.node_id in self.duplicate_node_ids
        is_comparing = (
            self.active_compare_node is not None
            and self.active_compare_node.node_id == node.node_id
        )
        is_newly_placed = (
            self.mode == "build_shift"
            and self.new_inserted_node is not None
            and self.new_inserted_node.node_id == node.node_id
        )
        is_traversing = (
            self.current_traversal_node is not None
            and self.current_traversal_node.node_id == node.node_id
        )
        is_visited = node.node_id in self.visited_node_ids

        fill = theme.NODE_DUPLICATE_FILL if is_dup else theme.NODE_FILL_COLOR
        border = theme.CAR_UNBLOCKING_TINT if is_dup else theme.NODE_BORDER_COLOR
        ring = None

        if is_comparing or is_newly_placed or is_traversing:
            ring = theme.ACCENT_PRIMARY
            if not is_dup:
                fill = theme.NODE_DUPLICATE_FILL
        elif is_visited:
            fill = theme.ACCENT_SOFT
            border = theme.ACCENT_PRIMARY

        draw_tree_node(
            surface,
            pos,
            self.current_radius,
            str(node.value),
            fill_color=fill,
            border_color=border,
            highlight_ring_color=ring,
        )
        self._draw_nodes(surface, node.left)
        self._draw_nodes(surface, node.right)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG_COLOR)
        draw_header(
            surface,
            "Case Study #4: Binary Search Tree",
            "Insert up to 31 integers (duplicates go right) with animated comparison paths and In-order traversal.",
        )

        draw_card(surface, self.INPUT_CARD_RECT)
        lbl_font = theme.get_font(20, bold=True)
        surface.blit(lbl_font.render("Node Count (1–31):", True, theme.TEXT_PRIMARY), (68, 143))
        surface.blit(lbl_font.render("Integers:", True, theme.TEXT_PRIMARY), (350, 143))

        hint_font = theme.get_font(17, bold=False)
        surface.blit(
            hint_font.render(
                "Separate values with commas or spaces (negatives allowed). Rule: value < node goes left; value >= node goes right.",
                True,
                theme.TEXT_SECONDARY,
            ),
            (68, 192),
        )
        status_surf = theme.get_font(18, bold=True).render(
            self.status_message, True, self.status_color
        )
        surface.blit(status_surf, (68, 222))

        draw_card(surface, self.CANVAS_RECT)
        if self.tree is None or self.tree.root is None:
            empty_surf = theme.get_font(24, bold=False).render(
                "No BST built yet — enter integers above or click 'Load Sample'.",
                True,
                theme.TEXT_SECONDARY,
            )
            surface.blit(
                empty_surf,
                (
                    self.CANVAS_RECT.centerx - empty_surf.get_width() // 2,
                    self.CANVAS_RECT.centery - empty_surf.get_height() // 2,
                ),
            )
        else:
            self._draw_edges(surface, self.tree.root)
            self._draw_nodes(surface, self.tree.root)

        draw_card(
            surface,
            self.OUTPUT_CARD_RECT,
            title="In-order Traversal (Left, Root, Right)",
        )
        self.speed_control.draw_label(surface)

        traversal_font = theme.get_font(22, bold=True)
        traversal_text = (
            ", ".join(str(val) for val in self.traversal_sequence)
            if self.traversal_sequence
            else "(build a BST, then click 'Animate In-order' to watch the sorted traversal)"
        )
        trav_color = (
            theme.ACCENT_PRIMARY if self.traversal_sequence else theme.TEXT_SECONDARY
        )
        lines = wrap_text_lines(traversal_text, traversal_font, 1220)
        for index, line in enumerate(lines[:2]):
            line_surf = traversal_font.render(line, True, trav_color)
            surface.blit(line_surf, (68, 962 + index * 34))

        self.manager.draw_ui(surface)
