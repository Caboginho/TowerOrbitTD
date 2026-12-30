import pygame


class Mine:
    """Mina defensiva fixa com detonacao por proximidade."""

    def __init__(
        self,
        pos: pygame.Vector2,
        trigger_radius: float = 32.0,
        explosion_radius: float = 90.0,
        damage: int = 40,
        cooldown: float = 3.5,
        level: int = 1,
        color: tuple[int, int, int] | None = None,
    ) -> None:
        self.pos = pygame.Vector2(pos)
        self.trigger_radius = float(trigger_radius)
        self.explosion_radius = float(explosion_radius)
        self.damage = int(damage)
        self.cooldown = float(cooldown)
        self.timer = 0.0
        self.level = int(level)
        self.color = color or (230, 200, 80)

    @property
    def armed(self) -> bool:
        return self.timer <= 0.0

    def update(self, dt: float) -> None:
        if self.timer > 0.0:
            self.timer = max(0.0, self.timer - dt)

    def try_trigger(self, enemies) -> bool:
        """Retorna True se detonou."""
        if not self.armed:
            return False

        trigger_sq = self.trigger_radius * self.trigger_radius
        for enemy in enemies:
            if not enemy.alive:
                continue
            dist_sq = (enemy.pos - self.pos).length_squared()
            if dist_sq <= (self.trigger_radius + enemy.radius) ** 2:
                self.timer = self.cooldown
                return True
        return False

    def draw(self, surface) -> None:
        center = (int(self.pos.x), int(self.pos.y))
        if self.armed:
            pygame.draw.circle(surface, self.color, center, 6)
        else:
            pygame.draw.circle(surface, (180, 180, 180), center, 6, 1)
