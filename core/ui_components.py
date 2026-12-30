import pygame

from core import theme


class Button:
    """Botao simples com hover e clique."""

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        on_click,
        font: pygame.font.Font | None = None,
        enabled: bool = True,
        color_idle: tuple[int, int, int] | None = None,
        color_hover: tuple[int, int, int] | None = None,
        color_disabled: tuple[int, int, int] | None = None,
        text_color: tuple[int, int, int] | None = None,
        border_color: tuple[int, int, int] | None = None,
        border_width: int = 2,
        radius: int = 6,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.text = text
        self.on_click = on_click
        theme.init_fonts()
        self.font = font or theme.FONT_MED
        self.enabled = enabled
        self.hovered = False
        self.color_idle = color_idle or theme.UI_COLORS["button_idle"]
        self.color_hover = color_hover or theme.UI_COLORS["button_hover"]
        self.color_disabled = color_disabled or theme.UI_COLORS["button_disabled"]
        self.text_color = text_color or theme.UI_COLORS["text"]
        self.border_color = border_color or theme.UI_COLORS["border"]
        self.border_width = int(border_width)
        self.radius = int(radius)

    def handle_event(self, event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.enabled
            and self.rect.collidepoint(event.pos)
        ):
            if callable(self.on_click):
                self.on_click()

    def draw(self, surface) -> None:
        if not self.enabled:
            color = self.color_disabled
        else:
            color = self.color_hover if self.hovered else self.color_idle

        pygame.draw.rect(surface, color, self.rect, border_radius=self.radius)
        if self.border_width > 0:
            pygame.draw.rect(
                surface,
                self.border_color,
                self.rect,
                width=self.border_width,
                border_radius=self.radius,
            )

        label = self.font.render(self.text, True, self.text_color)
        label_rect = label.get_rect(center=self.rect.center)
        surface.blit(label, label_rect)


class Label:
    """Texto simples."""

    def __init__(
        self,
        text: str,
        pos: tuple[int, int],
        font: pygame.font.Font | None = None,
        color: tuple[int, int, int] | None = None,
    ) -> None:
        self.text = text
        self.pos = pos
        theme.init_fonts()
        self.font = font or theme.FONT_MED
        self.color = color or theme.UI_COLORS["text"]

    def draw(self, surface) -> None:
        label = self.font.render(self.text, True, self.color)
        surface.blit(label, self.pos)


class Panel:
    """Painel com cor e alpha."""

    def __init__(
        self,
        rect: pygame.Rect,
        color: tuple[int, int, int] | None = None,
        alpha: int | None = None,
        border_color: tuple[int, int, int] | None = None,
        border_width: int = 2,
        radius: int = 8,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.color = color or theme.UI_COLORS["panel"]
        alpha_value = theme.UI_COLORS.get("panel_alpha", 185)
        self.alpha = int(max(0, min(255, alpha if alpha is not None else alpha_value)))
        self.border_color = border_color or theme.UI_COLORS["border"]
        self.border_width = int(border_width)
        self.radius = int(radius)

    def draw(self, surface) -> None:
        panel = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        panel.fill((*self.color, self.alpha))
        surface.blit(panel, self.rect.topleft)

        if self.border_width > 0:
            pygame.draw.rect(
                surface,
                self.border_color,
                self.rect,
                width=self.border_width,
                border_radius=self.radius,
            )


class ProgressBar:
    """Barra de progresso simples."""

    def __init__(
        self,
        rect: pygame.Rect,
        value: float = 0.0,
        fill_color: tuple[int, int, int] | None = None,
        back_color: tuple[int, int, int] | None = None,
        border_color: tuple[int, int, int] | None = None,
        border_width: int = 2,
        radius: int = 6,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.value = float(value)
        self.fill_color = fill_color or theme.UI_COLORS["success"]
        self.back_color = back_color or (40, 45, 55)
        self.border_color = border_color or theme.UI_COLORS["border"]
        self.border_width = int(border_width)
        self.radius = int(radius)

    def draw(self, surface) -> None:
        pygame.draw.rect(surface, self.back_color, self.rect, border_radius=self.radius)

        value = max(0.0, min(1.0, self.value))
        fill_w = int(self.rect.width * value)
        if fill_w > 0:
            fill_rect = pygame.Rect(self.rect.x, self.rect.y, fill_w, self.rect.height)
            pygame.draw.rect(surface, self.fill_color, fill_rect, border_radius=self.radius)

        if self.border_width > 0:
            pygame.draw.rect(
                surface,
                self.border_color,
                self.rect,
                width=self.border_width,
                border_radius=self.radius,
            )
