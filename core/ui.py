import pygame

from core import theme


class HUD:
    """Renderizador simples de HUD para elementos de texto."""

    def __init__(self, font: pygame.font.Font) -> None:
        self.font = font

    def draw_text(self, surface, text: str, pos: tuple[int, int]) -> None:
        theme.init_fonts()
        label = self.font.render(text, True, theme.UI_COLORS["text"])
        surface.blit(label, pos)
