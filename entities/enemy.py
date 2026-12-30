import pygame

from entities.base import Entity
from entities.projectile import Projectile
from settings import BLUE, GREEN, RED, WHITE


class Enemy(Entity):
    """Inimigo com tipos de comportamento (kamikaze, shooter, healer, mp_diver)."""

    def __init__(
        self,
        pos: pygame.Vector2,
        speed: float = 120.0,
        hp: int = 30,
        damage_on_hit: int = 10,
        enemy_type: str = "kamikaze",
        radius: float = 14,
        show_hp_bar: bool = True,
    ) -> None:
        super().__init__(pos=pos, vel=pygame.Vector2(0, 0), radius=radius)
        self.speed = float(speed)
        self.base_speed = float(speed)
        self.max_hp = int(hp)
        self.hp = int(hp)
        self.damage_on_hit = int(damage_on_hit)
        self.enemy_type = enemy_type
        self.show_hp_bar = show_hp_bar
        self.death_processed = False
        self.is_elite = False
        self.drop_mult = 1.0
        self.can_damage_planet = True
        self.hit_flash_timer = 0.0

        # Atributos para comportamentos especiais
        self.mp_max = 100.0
        self.mp = self.mp_max
        self.mp_drain_per_sec = 24.0
        self._mp_depleted = False

        self.heal_amount = 8
        self.heal_interval = 1.4
        self._heal_timer = self.heal_interval

        self.shoot_interval = 1.1
        self._shoot_timer = self.shoot_interval
        self.projectile_speed = 260.0
        self.projectile_damage = 6

        if self.enemy_type == "mp_diver":
            self.can_damage_planet = False
        self.vel = pygame.Vector2(0, 0)

    def take_damage(self, amount: int) -> int:
        """Aplica dano e mata o inimigo se HP zerar. Retorna dano efetivo."""
        damage = int(amount)
        if damage <= 0:
            return 0
        before = self.hp
        self.hp = max(0, self.hp - damage)
        applied = before - self.hp
        if applied > 0:
            self.hit_flash_timer = 0.06
        if self.hp <= 0:
            self.alive = False
        return applied

    def update(
        self,
        dt: float,
        planet_pos: pygame.Vector2,
        enemies,
        projectiles,
        on_heal=None,
    ) -> None:
        """Atualiza comportamento e movimentacao."""
        prev_pos = self.pos.copy()
        if self.enemy_type == "kamikaze":
            self.can_damage_planet = True
            self._seek_planet(planet_pos)
        elif self.enemy_type == "shooter":
            self.can_damage_planet = True
            self._update_shooter(dt, planet_pos, projectiles)
        elif self.enemy_type == "healer":
            self.can_damage_planet = True
            self._seek_planet(planet_pos)
            self._update_healer(dt, enemies, on_heal)
        elif self.enemy_type == "mp_diver":
            self._update_mp_diver(dt, planet_pos)
        else:
            self.can_damage_planet = True
            self._seek_planet(planet_pos)

        super().update(dt)
        if dt > 0:
            self.vel = (self.pos - prev_pos) / max(dt, 1e-6)
        if self.hit_flash_timer > 0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

    def _seek_planet(self, planet_pos: pygame.Vector2) -> None:
        direction = planet_pos - self.pos
        if direction.length_squared() > 0:
            direction = direction.normalize()
        self.vel = direction * self.speed

    def _update_shooter(
        self,
        dt: float,
        planet_pos: pygame.Vector2,
        projectiles,
    ) -> None:
        desired_range = 260.0
        direction = planet_pos - self.pos
        dist = direction.length()
        if dist > 0:
            direction = direction / dist
        else:
            direction = pygame.Vector2(0, 0)

        if dist > desired_range + 20:
            self.vel = direction * self.speed
        elif dist < desired_range - 20:
            self.vel = -direction * self.speed * 0.7
        else:
            self.vel = pygame.Vector2(0, 0)

        self._shoot_timer -= dt
        if self._shoot_timer <= 0:
            self._shoot_timer += self.shoot_interval
            if dist > 0:
                vel = direction * self.projectile_speed
                projectiles.append(
                    Projectile(
                        pos=self.pos.copy(),
                        vel=vel,
                        radius=4,
                        damage=self.projectile_damage,
                        lifetime=3.0,
                        owner="enemy",
                    )
                )

    def _update_healer(self, dt: float, enemies, on_heal=None) -> None:
        self._heal_timer -= dt
        if self._heal_timer > 0:
            return

        self._heal_timer += self.heal_interval
        heal_range = 180.0
        heal_range_sq = heal_range * heal_range
        target = None
        best_sq = None

        for ally in enemies:
            if ally is self or not ally.alive:
                continue
            dist_sq = (ally.pos - self.pos).length_squared()
            if dist_sq <= heal_range_sq and (target is None or dist_sq < best_sq):
                target = ally
                best_sq = dist_sq

        if target is not None:
            before = target.hp
            target.hp = min(target.max_hp, target.hp + self.heal_amount)
            healed = target.hp - before
            if on_heal is not None and healed > 0:
                on_heal(target, healed)

    def _update_mp_diver(self, dt: float, planet_pos: pygame.Vector2) -> None:
        self._seek_planet(planet_pos)
        if self.mp > 0:
            self.mp = max(0.0, self.mp - self.mp_drain_per_sec * dt)
            self.can_damage_planet = False
            return

        self.can_damage_planet = True
        if not self._mp_depleted:
            self.speed *= 1.3
            self._mp_depleted = True

    def draw(self, surface) -> None:
        center = (int(self.pos.x), int(self.pos.y))
        r = int(self.radius)
        outline_color = (25, 25, 30)
        flash = self.hit_flash_timer > 0

        # Sombra suave
        shadow_radius = int(self.radius * 1.25)
        shadow_size = shadow_radius * 2 + 6
        shadow_surf = pygame.Surface((shadow_size, shadow_size), pygame.SRCALPHA)
        shadow_center = (shadow_size // 2, shadow_size // 2)
        pygame.draw.circle(shadow_surf, (0, 0, 0, 80), shadow_center, shadow_radius)
        surface.blit(
            shadow_surf,
            (center[0] - shadow_center[0] + 3, center[1] - shadow_center[1] + 3),
        )

        if self.enemy_type == "shooter":
            base_color = (245, 160, 90)
            color = WHITE if flash else base_color
            size = int(self.radius * 1.6)
            rect = pygame.Rect(0, 0, size, size)
            rect.center = center
            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, outline_color, rect, 2)
        elif self.enemy_type == "healer":
            base_color = GREEN
            color = WHITE if flash else base_color
            points = [
                (center[0], center[1] - r),
                (center[0] + r, center[1]),
                (center[0], center[1] + r),
                (center[0] - r, center[1]),
            ]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, outline_color, points, 2)
        elif self.enemy_type == "mp_diver":
            base_color = BLUE
            color = WHITE if flash else base_color
            pygame.draw.circle(surface, color, center, r)
            pygame.draw.circle(surface, outline_color, center, r, 2)
            pygame.draw.circle(surface, (180, 200, 255), center, r, 2)
        else:
            base_color = RED
            color = WHITE if flash else base_color
            pygame.draw.circle(surface, color, center, r)
            pygame.draw.circle(surface, outline_color, center, r, 2)

        if self.is_elite:
            pygame.draw.circle(surface, (255, 215, 90), center, r + 3, 2)

        if self.enemy_type == "mp_diver" and self.mp_max > 0:
            bar_w = 26
            bar_h = 4
            x = center[0] - bar_w // 2
            y = center[1] - r - 16
            ratio = max(0.0, min(1.0, self.mp / self.mp_max))
            pygame.draw.rect(surface, (60, 60, 80), (x, y, bar_w, bar_h))
            pygame.draw.rect(surface, BLUE, (x, y, int(bar_w * ratio), bar_h))

        # Barra de HP opcional
        if self.show_hp_bar:
            bar_w = 26
            bar_h = 4
            x = center[0] - bar_w // 2
            y = center[1] - int(self.radius) - 10
            hp_ratio = self.hp / self.max_hp if self.max_hp > 0 else 0
            pygame.draw.rect(surface, (80, 80, 90), (x, y, bar_w, bar_h))
            pygame.draw.rect(surface, (70, 200, 120), (x, y, int(bar_w * hp_ratio), bar_h))
