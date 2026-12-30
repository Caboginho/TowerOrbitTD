import pygame

from settings import WHITE


class ExplosionEffect:
    """Efeito visual de explosao em expansao."""

    def __init__(
        self,
        center: pygame.Vector2,
        max_radius: float,
        lifetime: float = 0.6,
        color: tuple[int, int, int] = WHITE,
    ) -> None:
        self.center = pygame.Vector2(center)
        self.max_radius = float(max_radius)
        self.lifetime = float(lifetime)
        self.color = color
        self.elapsed = 0.0
        self.alive = True

    def update(self, dt: float) -> None:
        self.elapsed += dt
        if self.elapsed >= self.lifetime:
            self.alive = False

    def draw(self, surface) -> None:
        if not self.alive:
            return

        t = min(1.0, self.elapsed / self.lifetime) if self.lifetime > 0 else 1.0
        radius = int(self.max_radius * t)
        if radius <= 0:
            return

        center = (int(self.center.x), int(self.center.y))
        pygame.draw.circle(surface, self.color, center, radius, 2)


class LaserBeamEffect:
    """Efeito visual de raio laser."""

    def __init__(
        self,
        start: pygame.Vector2,
        end: pygame.Vector2,
        color: tuple[int, int, int] = WHITE,
        lifetime: float = 0.08,
        width: int = 2,
    ) -> None:
        self.start = pygame.Vector2(start)
        self.end = pygame.Vector2(end)
        self.color = color
        self.lifetime = float(lifetime)
        self.elapsed = 0.0
        self.width = int(width)
        self.alive = True

    def update(self, dt: float) -> None:
        self.elapsed += dt
        if self.elapsed >= self.lifetime:
            self.alive = False

    def draw(self, surface) -> None:
        if not self.alive:
            return

        start = (int(self.start.x), int(self.start.y))
        end = (int(self.end.x), int(self.end.y))
        pygame.draw.line(surface, self.color, start, end, self.width)
        pygame.draw.circle(surface, self.color, end, 3)


class LaserSweepEffect:
    """Efeito visual de varredura (telegráfico + sweep)."""

    def __init__(
        self,
        origin: pygame.Vector2,
        angle_start: float,
        angle_end: float,
        duration: float = 0.8,
        telegraph: float = 0.3,
        color: tuple[int, int, int] = WHITE,
        width: int = 3,
    ) -> None:
        self.origin = pygame.Vector2(origin)
        self.angle_start = float(angle_start)
        self.angle_end = float(angle_end)
        self.duration = float(duration)
        self.telegraph = float(telegraph)
        self.color = color
        self.width = int(width)
        self.elapsed = 0.0
        self.alive = True
        self.current_angle = self.angle_start
        self.length = 1200.0

    def update(self, dt: float) -> None:
        self.elapsed += dt
        if self.elapsed >= self.telegraph + self.duration:
            self.alive = False
            return
        if self.elapsed < self.telegraph:
            self.current_angle = self.angle_start
            return
        t = (self.elapsed - self.telegraph) / max(0.01, self.duration)
        t = max(0.0, min(1.0, t))
        self.current_angle = self.angle_start + (self.angle_end - self.angle_start) * t

    def draw(self, surface) -> None:
        if not self.alive:
            return
        import math

        direction = pygame.Vector2(math.cos(self.current_angle), math.sin(self.current_angle))
        end = self.origin + direction * self.length
        start = (int(self.origin.x), int(self.origin.y))
        end_pos = (int(end.x), int(end.y))

        if self.elapsed < self.telegraph:
            pygame.draw.line(surface, (160, 160, 180), start, end_pos, 2)
            return

        pygame.draw.line(surface, self.color, start, end_pos, self.width)
