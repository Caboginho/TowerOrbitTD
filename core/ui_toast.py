import pygame

from core import theme
from core.ui_components import Panel


class ToastManager:
    """Gerencia mensagens temporarias (toasts)."""

    def __init__(self, font: pygame.font.Font | None = None) -> None:
        theme.init_fonts()
        self.font = font or theme.FONT_MED
        self.toasts: list[dict] = []

    def toast(self, text: str, duration: float = 1.2) -> None:
        if not text:
            return
        self.toasts.append(
            {"text": text, "timer": float(duration), "duration": float(duration)}
        )
        if len(self.toasts) > 5:
            self.toasts = self.toasts[-5:]

    def update(self, dt: float) -> None:
        for toast in self.toasts:
            toast["timer"] -= dt
        self.toasts = [t for t in self.toasts if t["timer"] > 0]

    def draw(self, surface) -> None:
        if not self.toasts:
            return
        base_y = surface.get_height() - 80
        padding_x = 14
        padding_y = 8
        for i, toast in enumerate(self.toasts):
            label = self.font.render(toast["text"], True, theme.UI_COLORS["text"])
            width = label.get_width() + padding_x * 2
            height = label.get_height() + padding_y * 2
            x = (surface.get_width() - width) // 2
            y = base_y - i * (height + 8)
            panel = Panel(
                pygame.Rect(x, y, width, height),
                color=theme.UI_COLORS["panel"],
                alpha=170,
            )
            panel.draw(surface)
            surface.blit(label, (x + padding_x, y + padding_y))
