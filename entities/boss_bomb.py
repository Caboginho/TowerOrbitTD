import pygame

from settings import RED


class BossBomb:
    """Bomba arremessada pelo boss com fuse e explosao."""

    def __init__(
        self,
        pos: pygame.Vector2,
        vel: pygame.Vector2,
        fuse_time: float = 1.2,
        explosion_radius: float = 110.0,
        damage: int = 18,
    ) -> None:
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.fuse_time = float(fuse_time)
        self.explosion_radius = float(explosion_radius)
        self.damage = int(damage)
        self.alive = True
        self.exploded = False

    def update(self, dt: float) -> None:
        if not self.alive:
            return
        self.pos += self.vel * dt
        self.fuse_time -= dt
        if self.fuse_time <= 0:
            self.alive = False
            self.exploded = True

    def draw(self, surface) -> None:
        if not self.alive:
            return
        center = (int(self.pos.x), int(self.pos.y))
        pygame.draw.circle(surface, RED, center, 6)
        pygame.draw.circle(surface, (40, 20, 20), center, 6, 2)
