import pygame


class InputState:
    """Pequeno helper de entrada para manter estado e detectar saida."""

    def __init__(self) -> None:
        self.quit_requested = False

    def handle_event(self, event) -> None:
        if event.type == pygame.QUIT:
            self.quit_requested = True
