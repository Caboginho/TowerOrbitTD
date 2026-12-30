import pygame


class FloatingText:
    """Texto flutuante simples para feedback de combate."""

    def __init__(
        self,
        pos: pygame.Vector2,
        text: str,
        color: tuple[int, int, int],
        lifetime: float = 0.8,
        vel: pygame.Vector2 | None = None,
    ) -> None:
        self.pos = pygame.Vector2(pos)
        self.text = text
        self.color = color
        self.lifetime = float(lifetime)
        self.vel = vel if vel is not None else pygame.Vector2(0, -40)
        self.alive = True

    def update(self, dt: float) -> None:
        self.pos += self.vel * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface, font: pygame.font.Font) -> None:
        label = font.render(self.text, True, self.color)
        rect = label.get_rect(center=(int(self.pos.x), int(self.pos.y)))
        surface.blit(label, rect)
