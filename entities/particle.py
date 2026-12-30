import pygame


class Particle:
    """Particula simples para efeitos visuais."""

    def __init__(
        self,
        pos: pygame.Vector2,
        vel: pygame.Vector2,
        lifetime: float,
        size: float,
        color: tuple[int, int, int],
    ) -> None:
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.lifetime = float(lifetime)
        self.total_lifetime = float(lifetime) if lifetime > 0 else 0.01
        self.size = float(size)
        self.color = color
        self.alive = True

    def update(self, dt: float) -> None:
        if not self.alive:
            return
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            return
        self.pos += self.vel * dt

    def draw(self, surface) -> None:
        if not self.alive:
            return
        t = max(0.0, self.lifetime / self.total_lifetime)
        color = (
            int(self.color[0] * t),
            int(self.color[1] * t),
            int(self.color[2] * t),
        )
        pygame.draw.circle(
            surface,
            color,
            (int(self.pos.x), int(self.pos.y)),
            max(1, int(self.size)),
        )
