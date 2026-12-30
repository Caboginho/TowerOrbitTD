import pygame


class Entity:
    """Entidade base com posicao, velocidade e raio."""

    def __init__(self, pos: pygame.Vector2, vel: pygame.Vector2, radius: float) -> None:
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.radius = float(radius)
        self.alive = True

    def update(self, dt: float) -> None:
        """Atualiza a entidade com base na velocidade."""
        self.pos += self.vel * dt

    def draw(self, surface) -> None:
        """Desenha a entidade. Implementacao nas subclasses."""
        return None
