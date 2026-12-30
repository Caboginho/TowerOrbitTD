import pygame

from entities.base import Entity
from entities.projectile import Projectile
from settings import BLUE, GRAY, WHITE


class Planet(Entity):
    """Planeta com HP, defesa e regeneracao opcional."""

    def __init__(
        self,
        pos: pygame.Vector2,
        radius: float = 30.0,
        max_hp: int = 100,
        defense: int = 0,
        regen_per_sec: float = 0.0,
        machinegun_cooldown: float = 0.22,
        projectile_speed: float = 520.0,
        projectile_damage: int = 6,
    ) -> None:
        super().__init__(pos=pos, vel=pygame.Vector2(0, 0), radius=radius)
        self.max_hp = int(max_hp)
        self.hp = int(max_hp)
        self.defense = int(defense)
        self.regen_per_sec = float(regen_per_sec)

        # Escudo
        self.shield_hp = 0.0
        self.shield_max = 0.0
        self.shield_regen_between = 80.0
        self.shield_color = WHITE
        self.shield_layers = 1

        # Arma basica
        self.machinegun_cooldown = float(machinegun_cooldown)
        self.projectile_speed = float(projectile_speed)
        self.projectile_damage = int(projectile_damage)
        self._shot_timer = 0.0

    def take_damage(self, amount: int) -> tuple[int, int]:
        """Aplica dano levando em conta a defesa. Retorna (absorvido, dano_hp)."""
        final_damage = max(0, int(amount) - self.defense)
        if final_damage <= 0:
            return 0, 0

        absorbed = 0
        if self.shield_hp > 0:
            absorbed = min(self.shield_hp, final_damage)
            self.shield_hp -= absorbed
            final_damage -= absorbed

        hp_damage = 0
        if final_damage > 0:
            before = self.hp
            self.hp = max(0, self.hp - final_damage)
            hp_damage = before - self.hp

        return int(absorbed), int(hp_damage)

    def configure_shield(self, shield_max: float) -> None:
        """Atualiza o escudo maximo e ajusta o atual."""
        prev_max = self.shield_max
        self.shield_max = max(0.0, float(shield_max))
        if self.shield_max <= 0:
            self.shield_hp = 0.0
            return

        # Se o escudo aumentou (novo slot), adiciona HP imediatamente.
        if self.shield_max > prev_max:
            self.shield_hp += self.shield_max - prev_max

        self.shield_hp = min(self.shield_hp, self.shield_max)

    def update(self, dt: float, in_between_waves: bool = False, regen_bonus: float = 0.0) -> None:
        """Regenera HP e escudo quando configurado."""
        total_regen = self.regen_per_sec + float(regen_bonus)
        if total_regen > 0 and self.hp > 0:
            self.hp = min(self.max_hp, self.hp + total_regen * dt)

        if in_between_waves and self.shield_max > 0 and self.shield_hp < self.shield_max:
            self.shield_hp = min(
                self.shield_max, self.shield_hp + self.shield_regen_between * dt
            )

        if self._shot_timer > 0:
            self._shot_timer = max(0.0, self._shot_timer - dt)

    def try_fire(self, target_pos: pygame.Vector2) -> Projectile | None:
        """Dispara um projetil em direcao ao alvo, se o cooldown permitir."""
        if self._shot_timer > 0:
            return None

        direction = target_pos - self.pos
        if direction.length_squared() == 0:
            return None

        direction = direction.normalize()
        velocity = direction * self.projectile_speed
        self._shot_timer = self.machinegun_cooldown

        return Projectile(
            pos=self.pos,
            vel=velocity,
            radius=4,
            damage=self.projectile_damage,
            lifetime=2.0,
            owner="planet",
        )

    def draw(self, surface) -> None:
        center = (int(self.pos.x), int(self.pos.y))
        if self.shield_hp > 0 and self.shield_max > 0:
            layers = max(1, int(self.shield_layers))
            for i in range(layers):
                pygame.draw.circle(
                    surface,
                    self.shield_color,
                    center,
                    int(self.radius) + 10 + i * 3,
                    2,
                )
        pygame.draw.circle(surface, BLUE, center, int(self.radius))
        pygame.draw.circle(surface, GRAY, center, int(self.radius), 4)
