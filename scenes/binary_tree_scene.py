"""Case Study #3: Expression Tree scene with animated build and traversals."""

from typing import Optional
import pygame
import pygame_gui

from logic.binary_tree import (
    BinaryTreeNode,
    compute_tree_inorder_layout,
    inorder_nodes,
    parse_expression_tree,
    postorder_nodes,
    preorder_nodes,
)
from ui import theme
from ui.tree_draw import draw_tree_edge, draw_tree_node, wrap_text_lines
from ui.widgets import (
    BaseScene,
    SpeedControl,
    create_back_button,
    draw_card,
    draw_header,
)


class BinaryTreeScene(BaseScene):
    """Infix Expression Tree builder and animator (up to 31 nodes)."""

    INPUT_CARD_RECT = pygame.Rect(40, 114, 1840, 140)
    CANVAS_RECT = pygame.Rect(40, 268, 1840, 566)
    OUTPUT_CARD_RECT = pygame.Rect(40, 848, 1840, 200)

    SAMPLE_EXPRESSION = "A+B^C/D*E^F-G*H"

    def __init__(self) -> None:
        super().__init__()
        self.root: Optional[BinaryTreeNode] = None
        self.total_nodes: int = 0
        self.node_positions: dict[int, tuple[int, int]] = {}
        self.parent_map: dict[int, int] = {}
        self.node_radius: int = 28

        # Build animation state.
        self.mode: str = "idle"  # "idle", "build", "traverse"
        self.build_queue: list[BinaryTreeNode] = []
        self.visible_node_ids: set[int] = set()
        self.active_build_node: Optional[BinaryTreeNode] = None
        self.build_progress: float = 0.0

        # Traversal animation state.
        self.active_traversal_name: str = ""
        self.traversal_queue: list[BinaryTreeNode] = []
        self.visited_node_ids: set[int] = set()
        self.current_traversal_node: Optional[BinaryTreeNode] = None
        self.traversal_sequence: list[str] = []
        self.traversal_step_timer: float = 0.0

        self.status_message: str = (
            "Enter an infix expression (e.g. A+B*C) or click Load Sample."
        )
        self.status_color: tuple[int, int, int] = theme.TEXT_SECONDARY

        self.back_button = create_back_button(self.manager)

        self.expr_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(245, 132, 660, 44),
            manager=self.manager,
        )
        self.build_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(920, 130, 160, 48),
            text="Build Tree",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.sample_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1092, 130, 170, 48),
            text="Load Sample",
            manager=self.manager,
        )
        self.replay_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1274, 130, 175, 48),
            text="Replay Build",
            manager=self.manager,
        )
        self.clear_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1461, 130, 135, 48),
            text="Clear",
            manager=self.manager,
            object_id="#danger_button",
        )
        self.skip_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(1608, 130, 170, 48),
            text="Stop / Skip",
            manager=self.manager,
            object_id="#danger_button",
        )

        # Traversal controls in bottom card.
        self.inorder_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(68, 900, 175, 46),
            text="In-order",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.preorder_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(257, 900, 175, 46),
            text="Pre-order",
            manager=self.manager,
            object_id="#primary_button",
        )
        self.postorder_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(446, 900, 175, 46),
            text="Post-order",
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
            self.expr_input.disable()
            self.build_button.disable()
            self.sample_button.disable()
            self.replay_button.disable()
            self.clear_button.disable()
            self.inorder_button.disable()
            self.preorder_button.disable()
            self.postorder_button.disable()
            self.skip_button.enable()
        else:
            self.expr_input.enable()
            self.build_button.enable()
            self.sample_button.enable()
            self.clear_button.enable()
            self.skip_button.disable()
            if self.root is not None:
                self.replay_button.enable()
                self.inorder_button.enable()
                self.preorder_button.enable()
                self.postorder_button.enable()
            else:
                self.replay_button.disable()
                self.inorder_button.disable()
                self.preorder_button.disable()
                self.postorder_button.disable()

    def _index_tree_geometry(self, root_node: BinaryTreeNode) -> None:
        """Compute parent links and auto-scaled (x, y) coordinates inside CANVAS_RECT."""
        self.node_positions.clear()
        self.parent_map.clear()

        def map_parents(node: Optional[BinaryTreeNode]) -> None:
            if node is None:
                return
            if node.left is not None:
                self.parent_map[node.left.node_id] = node.node_id
                map_parents(node.left)
            if node.right is not None:
                self.parent_map[node.right.node_id] = node.node_id
                map_parents(node.right)

        map_parents(root_node)

        layout = compute_tree_inorder_layout(root_node)
        total_nodes = len(layout)
        max_depth = max(depth for _, _, depth in layout)

        pad_x = 72
        pad_top = 52
        pad_bottom = 48
        usable_w = self.CANVAS_RECT.width - (2 * pad_x)
        usable_h = self.CANVAS_RECT.height - pad_top - pad_bottom

        col_step = usable_w / max(1, total_nodes - 1) if total_nodes > 1 else usable_w
        row_step = usable_h / max(1, max_depth) if max_depth > 0 else usable_h
        self.node_radius = max(16, min(30, int(min(col_step * 0.42, row_step * 0.36))))

        for node, rank, depth in layout:
            pos_x = (
                self.CANVAS_RECT.centerx
                if total_nodes == 1
                else int(self.CANVAS_RECT.x + pad_x + rank * col_step)
            )
            pos_y = (
                self.CANVAS_RECT.y + 110
                if max_depth == 0
                else int(self.CANVAS_RECT.y + pad_top + depth * row_step)
            )
            self.node_positions[node.node_id] = (pos_x, pos_y)

    def _load_sample(self) -> None:
        if self._is_animating():
            return
        self.expr_input.set_text(self.SAMPLE_EXPRESSION)
        self._build_expression_tree()

    def _clear(self) -> None:
        if self._is_animating():
            return
        self.expr_input.set_text("")
        self.root = None
        self.total_nodes = 0
        self.node_positions.clear()
        self.parent_map.clear()
        self.visible_node_ids.clear()
        self._reset_traversal_display()
        self._set_status(
            "Cleared. Enter an infix expression or click Load Sample.",
            theme.TEXT_SECONDARY,
        )
        self._sync_controls_enabled()

    def _reset_traversal_display(self) -> None:
        self.active_traversal_name = ""
        self.traversal_queue.clear()
        self.visited_node_ids.clear()
        self.current_traversal_node = None
        self.traversal_sequence.clear()
        self.traversal_step_timer = 0.0

    def _build_expression_tree(self) -> None:
        if self._is_animating():
            return
        try:
            root_node, total_nodes = parse_expression_tree(self.expr_input.get_text())
        except ValueError as error:
            self._set_status(str(error), theme.ERROR_COLOR)
            return

        self.root = root_node
        self.total_nodes = total_nodes
        self._index_tree_geometry(root_node)
        self._start_build_animation()

    def _start_build_animation(self) -> None:
        if self.root is None:
            return
        self._reset_traversal_display()
        # Pre-order guarantees every parent is visited before its children.
        self.build_queue = preorder_nodes(self.root)
        self.visible_node_ids.clear()
        self.active_build_node = None
        self.build_progress = 0.0
        self.mode = "build"

        if self.speed_control.is_instant():
            self._finish_animation_immediately()
        else:
            self._set_status(
                f"Building Expression Tree ({self.total_nodes} nodes)...",
                theme.ACCENT_PRIMARY,
            )
        self._sync_controls_enabled()

    def _start_traversal_animation(self, traversal_kind: str) -> None:
        if self.root is None or self._is_animating():
            return

        self._reset_traversal_display()
        if traversal_kind == "In-order":
            nodes = inorder_nodes(self.root)
        elif traversal_kind == "Pre-order":
            nodes = preorder_nodes(self.root)
        else:
            nodes = postorder_nodes(self.root)

        self.active_traversal_name = traversal_kind
        self.traversal_queue = list(nodes)
        self.mode = "traverse"
        self.traversal_step_timer = 0.0

        if self.speed_control.is_instant():
            self._finish_animation_immediately()
        else:
            self._advance_traversal_step()
        self._sync_controls_enabled()

    def _advance_traversal_step(self) -> None:
        if not self.traversal_queue:
            self.mode = "idle"
            self.current_traversal_node = None
            self._set_status(
                f"{self.active_traversal_name} traversal complete.",
                theme.SUCCESS_COLOR,
            )
            return

        next_node = self.traversal_queue.pop(0)
        self.current_traversal_node = next_node
        self.visited_node_ids.add(next_node.node_id)
        self.traversal_sequence.append(next_node.value)
        self.traversal_step_timer = 0.0
        self._set_status(
            f"{self.active_traversal_name}: visiting '{next_node.value}'...",
            theme.ACCENT_PRIMARY,
        )

    def _finish_animation_immediately(self) -> None:
        """Complete build or traversal instantly (used by Instant speed & Stop/Skip)."""
        if self.mode == "build" and self.root is not None:
            for node in preorder_nodes(self.root):
                self.visible_node_ids.add(node.node_id)
            self.build_queue.clear()
            self.active_build_node = None
            self.build_progress = 0.0
            self.mode = "idle"
            self._set_status(
                f"Built Expression Tree ({self.total_nodes} nodes). Choose a traversal below.",
                theme.SUCCESS_COLOR,
            )
        elif self.mode == "traverse":
            while self.traversal_queue:
                node = self.traversal_queue.pop(0)
                self.visited_node_ids.add(node.node_id)
                self.traversal_sequence.append(node.value)
            self.current_traversal_node = None
            self.mode = "idle"
            self._set_status(
                f"{self.active_traversal_name} traversal complete.",
                theme.SUCCESS_COLOR,
            )
        self._sync_controls_enabled()

    @staticmethod
    def _format_traversal_sequence(values: list[str]) -> str:
        if not values:
            return "(select In-order, Pre-order, or Post-order above to animate)"
        # Single-character symbols join directly (e.g. A+B^C/D*E^F-G*H);
        # multi-character numbers separate with spaces so digits stay distinct.
        if all(len(item) == 1 for item in values):
            return "".join(values)
        return " ".join(values)

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        super().handle_event(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.back_button:
                return "menu"
            if event.ui_element == self.skip_button:
                self._finish_animation_immediately()
            elif not self._is_animating():
                if event.ui_element == self.build_button:
                    self._build_expression_tree()
                elif event.ui_element == self.sample_button:
                    self._load_sample()
                elif event.ui_element == self.replay_button:
                    self._start_build_animation()
                elif event.ui_element == self.clear_button:
                    self._clear()
                elif event.ui_element == self.inorder_button:
                    self._start_traversal_animation("In-order")
                elif event.ui_element == self.preorder_button:
                    self._start_traversal_animation("Pre-order")
                elif event.ui_element == self.postorder_button:
                    self._start_traversal_animation("Post-order")
        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            if event.ui_element == self.expr_input and not self._is_animating():
                self._build_expression_tree()
        return None

    def update(self, dt: float) -> Optional[str]:
        super().update(dt)

        if self._is_animating() and self.speed_control.is_instant():
            self._finish_animation_immediately()
            return None

        if self.mode == "build":
            if self.active_build_node is None:
                if self.build_queue:
                    self.active_build_node = self.build_queue.pop(0)
                    self.build_progress = 0.0
                    if self.active_build_node.node_id not in self.parent_map:
                        # Root node has no incoming edge; reveal immediately.
                        self.visible_node_ids.add(self.active_build_node.node_id)
                else:
                    self.mode = "idle"
                    self._set_status(
                        f"Built Expression Tree ({self.total_nodes} nodes). Choose a traversal below.",
                        theme.SUCCESS_COLOR,
                    )
            if self.active_build_node is not None:
                duration = max(0.05, self.speed_control.duration_seconds(0.32))
                self.build_progress += dt / duration
                if self.build_progress >= 1.0:
                    self.visible_node_ids.add(self.active_build_node.node_id)
                    self.active_build_node = None
                    self.build_progress = 0.0
                    if not self.build_queue:
                        self.mode = "idle"
                        self._set_status(
                            f"Built Expression Tree ({self.total_nodes} nodes). Choose a traversal below.",
                            theme.SUCCESS_COLOR,
                        )

        elif self.mode == "traverse":
            step_duration = max(0.06, self.speed_control.duration_seconds(0.45))
            self.traversal_step_timer += dt
            if self.traversal_step_timer >= step_duration:
                self._advance_traversal_step()

        self._sync_controls_enabled()
        return None

    def _draw_visible_edges(self, surface: pygame.Surface, node: Optional[BinaryTreeNode]) -> None:
        if node is None:
            return
        parent_pos = self.node_positions[node.node_id]

        for child in (node.left, node.right):
            if child is None:
                continue
            child_pos = self.node_positions[child.node_id]
            if child.node_id in self.visible_node_ids:
                draw_tree_edge(surface, parent_pos, child_pos)
            elif (
                self.mode == "build"
                and self.active_build_node is not None
                and self.active_build_node.node_id == child.node_id
                and node.node_id in self.visible_node_ids
            ):
                draw_tree_edge(
                    surface,
                    parent_pos,
                    child_pos,
                    progress=self.build_progress,
                    color=theme.ACCENT_PRIMARY,
                    width=4,
                )
            self._draw_visible_edges(surface, child)

    def _draw_visible_nodes(self, surface: pygame.Surface, node: Optional[BinaryTreeNode]) -> None:
        if node is None:
            return
        if node.node_id in self.visible_node_ids:
            pos = self.node_positions[node.node_id]
            is_active_traverse = (
                self.current_traversal_node is not None
                and self.current_traversal_node.node_id == node.node_id
            )
            is_new_root = (
                self.mode == "build"
                and self.active_build_node is not None
                and self.active_build_node.node_id == node.node_id
            )
            is_visited = node.node_id in self.visited_node_ids

            if is_active_traverse or is_new_root:
                fill = theme.NODE_DUPLICATE_FILL
                border = theme.ACCENT_PRIMARY
                ring = theme.ACCENT_PRIMARY
            elif is_visited:
                fill = theme.ACCENT_SOFT
                border = theme.ACCENT_PRIMARY
                ring = None
            else:
                fill = theme.NODE_FILL_COLOR
                border = theme.NODE_BORDER_COLOR
                ring = None

            draw_tree_node(
                surface,
                pos,
                self.node_radius,
                node.value,
                fill_color=fill,
                border_color=border,
                highlight_ring_color=ring,
            )

        self._draw_visible_nodes(surface, node.left)
        self._draw_visible_nodes(surface, node.right)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG_COLOR)
        draw_header(
            surface,
            "Case Study #3: Expression Binary Tree",
            "Type an infix expression (+ - * / ^ and parentheses) to build and traverse its tree.",
        )

        draw_card(surface, self.INPUT_CARD_RECT)
        lbl_font = theme.get_font(20, bold=True)
        surface.blit(lbl_font.render("Infix Expression:", True, theme.TEXT_PRIMARY), (64, 141))

        hint_font = theme.get_font(17, bold=False)
        surface.blit(
            hint_font.render(
                "Operands: single letters or numbers (e.g. A+B^C/D*E^F-G*H or (12.5+3)*4). No unary minus; max 31 nodes.",
                True,
                theme.TEXT_SECONDARY,
            ),
            (64, 188),
        )
        status_surf = theme.get_font(18, bold=True).render(
            self.status_message, True, self.status_color
        )
        surface.blit(status_surf, (64, 218))

        draw_card(surface, self.CANVAS_RECT)
        if self.root is None:
            empty_surf = theme.get_font(24, bold=False).render(
                "No Expression Tree built yet — enter an expression above or click 'Load Sample'.",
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
            self._draw_visible_edges(surface, self.root)
            self._draw_visible_nodes(surface, self.root)

        title = (
            f"Traversal Output — {self.active_traversal_name}"
            if self.active_traversal_name
            else "Traversal Animations & Output"
        )
        draw_card(surface, self.OUTPUT_CARD_RECT, title=title)
        self.speed_control.draw_label(surface)

        seq_font = theme.get_font(23, bold=True)
        seq_text = self._format_traversal_sequence(self.traversal_sequence)
        seq_color = (
            theme.ACCENT_PRIMARY if self.traversal_sequence else theme.TEXT_SECONDARY
        )
        lines = wrap_text_lines(seq_text, seq_font, 1220)
        for idx, line in enumerate(lines[:2]):
            line_surf = seq_font.render(line, True, seq_color)
            surface.blit(line_surf, (68, 962 + idx * 34))

        self.manager.draw_ui(surface)
