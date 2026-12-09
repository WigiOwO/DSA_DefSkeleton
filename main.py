"""Single entry point and window loop for all 5 DSA Case Studies."""

import sys
from typing import Callable
import pygame

from scenes.binary_tree_scene import BinaryTreeScene
from scenes.bst_scene import BSTScene
from scenes.hanoi_scene import HanoiScene
from scenes.menu_scene import MenuScene
from scenes.parking_queue_scene import ParkingQueueScene
from scenes.parking_stack_scene import ParkingStackScene
from ui import theme
from ui.widgets import BaseScene


SceneFactory = Callable[[], BaseScene]


def build_scene_registry() -> dict[str, SceneFactory]:
    """Map every navigation key to its scene constructor."""
    return {
        "menu": MenuScene,
        "hanoi": HanoiScene,
        "stack_lot": ParkingStackScene,
        "queue_lot": ParkingQueueScene,
        "bst": BSTScene,
        "binary_tree": BinaryTreeScene,
    }


def run_app() -> None:
    """Initialize pygame at 1920x1080 and run the central event/render loop."""
    pygame.init()
    pygame.display.set_caption(theme.APP_TITLE)
    screen = pygame.display.set_mode((theme.WINDOW_WIDTH, theme.WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    scene_registry = build_scene_registry()
    current_scene: BaseScene = scene_registry["menu"]()
    running = True

    while running:
        dt = clock.tick(theme.FPS) / 1000.0
        next_scene_key = None

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

            requested = current_scene.handle_event(event)
            if requested is not None:
                next_scene_key = requested

        if not running:
            break

        if next_scene_key is None:
            next_scene_key = current_scene.update(dt)

        if next_scene_key == "quit":
            running = False
            break

        if next_scene_key is not None and next_scene_key in scene_registry:
            current_scene.cleanup()
            current_scene = scene_registry[next_scene_key]()

        current_scene.draw(screen)
        pygame.display.flip()

    current_scene.cleanup()
    pygame.quit()


if __name__ == "__main__":
    run_app()
    sys.exit(0)
