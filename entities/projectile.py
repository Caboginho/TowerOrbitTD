import pygame

from entities.base import Entity
from settings import WHITE


class Projectile(Entity):
    """Projetil simples com dano, duracao e dono."""

    def __init__(
        self,
        pos: pygame.Vector2,
        vel: pygame.Vector2,
        radius: float = 4,
        damage: int = 5,
        lifetime: float = 2.0,
        owner: str = "planet",
        color: tuple[int, int, int] | None = None,
    ) -> None:
        super().__init__(pos=pos, vel=vel, radius=radius)
        self.damage = int(damage)
        self.lifetime = float(lifetime)
        self.owner = owner
        self.color = color

    def update(self, dt: float) -> None:
        super().update(dt)
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface) -> None:
        center = (int(self.pos.x), int(self.pos.y))
        if self.color is not None:
            color = self.color
        elif self.owner == "enemy":
            color = (255, 130, 130)
        else:
            color = WHITE
        pygame.draw.circle(surface, color, center, int(self.radius))
