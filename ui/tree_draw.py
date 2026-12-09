"""Shared drawing helpers for Binary Tree and Binary Search Tree scenes."""

import pygame
from ui import theme


def draw_tree_edge(
    surface: pygame.Surface,
    parent_pos: tuple[int, int],
    child_pos: tuple[int, int],
    progress: float = 1.0,
    color: tuple[int, int, int] = theme.EDGE_COLOR,
    width: int = 3,
) -> None:
    """Draw a connector line from parent_pos toward child_pos (supports 0..1 animation)."""
    clamped = min(1.0, max(0.0, progress))
    if clamped <= 0.0:
        return
    end_x = int(parent_pos[0] + (child_pos[0] - parent_pos[0]) * clamped)
    end_y = int(parent_pos[1] + (child_pos[1] - parent_pos[1]) * clamped)
    pygame.draw.line(surface, color, parent_pos, (end_x, end_y), width=width)


def draw_tree_node(
    surface: pygame.Surface,
    center: tuple[int, int],
    radius: int,
    label_text: str,
    fill_color: tuple[int, int, int] = theme.NODE_FILL_COLOR,
    border_color: tuple[int, int, int] = theme.NODE_BORDER_COLOR,
    border_width: int = 3,
    highlight_ring_color: tuple[int, int, int] | None = None,
) -> None:
    """Draw a circular tree node with centered auto-sized text and optional highlight ring."""
    if highlight_ring_color is not None:
        pygame.draw.circle(surface, highlight_ring_color, center, radius + 6, width=4)

    pygame.draw.circle(surface, fill_color, center, radius)
    pygame.draw.circle(surface, border_color, center, radius, width=border_width)

    font_size = max(13, min(22, int(radius * 0.78)))
    text_font = theme.get_font(font_size, bold=True)
    text_surf = text_font.render(label_text, True, theme.TEXT_PRIMARY)

    # Shrink font if a long number or decimal exceeds circle diameter.
    max_text_width = max(16, int(radius * 1.75))
    while text_surf.get_width() > max_text_width and font_size > 11:
        font_size -= 1
        text_font = theme.get_font(font_size, bold=True)
        text_surf = text_font.render(label_text, True, theme.TEXT_PRIMARY)

    surface.blit(
        text_surf,
        (center[0] - text_surf.get_width() // 2, center[1] - text_surf.get_height() // 2),
    )


def wrap_text_lines(
    text: str,
    font: pygame.font.Font,
    max_width: int,
) -> list[str]:
    """Wrap traversal text cleanly inside max_width pixels."""
    if not text:
        return [""]
    if font.size(text)[0] <= max_width:
        return [text]

    words = text.split(" ")
    if len(words) == 1:
        # Break long unspaced sequences (e.g. A+B^C...) character by character.
        lines: list[str] = []
        chunk = ""
        for char in text:
            if font.size(chunk + char)[0] <= max_width:
                chunk += char
            else:
                if chunk:
                    lines.append(chunk)
                chunk = char
        if chunk:
            lines.append(chunk)
        return lines

    lines = []
    current_line = ""
    for word in words:
        candidate = word if not current_line else f"{current_line} {word}"
        if font.size(candidate)[0] <= max_width:
            current_line = candidate
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)
    return lines
