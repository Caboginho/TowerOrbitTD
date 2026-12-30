import math
import random

import pygame

from entities.enemy import Enemy
from entities.projectile import Projectile
from entities.boss_bomb import BossBomb
from entities.effect import LaserSweepEffect
from settings import BLUE, GRAY, RED, WHITE


class Boss(Enemy):
    """Boss orbital com ataques e modo defensivo."""

    def __init__(
        self,
        pos: pygame.Vector2,
        speed: float = 90.0,
        hp: int = 320,
        damage_on_hit: int = 25,
        radius: float = 36,
        wave_number: int = 1,
        player_power: float = 0.0,
    ) -> None:
        super().__init__(
            pos=pos,
            speed=speed,
            hp=hp,
            damage_on_hit=damage_on_hit,
            radius=radius,
            show_hp_bar=True,
        )
        self.is_boss = True
        self.wave_number = max(1, int(wave_number))
        self.player_power = min(10.0, max(0.0, float(player_power)))

        # Movimento orbital
        self.boss_state = "approach"
        self.orbit_radius = 220.0
        self.orbit_dir = random.choice([-1, 1])
        self.tangential_speed = 120.0
        self.approach_speed = 180.0
        self.correction_strength = 2.2
        self.burst_timer = 0.0
        self.orbit_angle_bias = 0.0
        self.bias_strength = 0.0
        self._threat_timer = 0.0
        self._threat_interval = 2.0
        self._has_bias = False

        # Ataques
        self.base_shoot_interval = 1.6
        self.base_bomb_interval = 3.4
        self.base_laser_interval = 7.0
        self.shoot_interval = self.base_shoot_interval
        self.bomb_interval = self.base_bomb_interval
        self.laser_interval = self.base_laser_interval
        self.shoot_timer = self.shoot_interval * 0.6
        self.bomb_timer = self.bomb_interval * 0.7
        self.laser_timer = self.laser_interval * 0.8

        self.projectile_speed = 380.0
        self.projectile_damage = 12
        self.projectile_spread = 10.0

        self.bomb_speed = 220.0
        self.bomb_damage = 18
        self.bomb_radius = 110.0
        self.bomb_fuse = 1.2

        self.laser_enabled = self.wave_number >= 3
        self.laser_dps = 26.0
        self.laser_duration = 0.8
        self.laser_telegraph = 0.3
        self.laser_sweep_range = 1200.0
        self._sweep_active = False
        self._sweep_timer = 0.0
        self._sweep_start = 0.0
        self._sweep_end = 0.0
        self._laser_accum = 0.0

        # Defesa
        self.defense_duration = 3.0
        self.defense_timer = 0.0
        self.defense_triggers = {0.7: False, 0.35: False}
        self.shield_max = 0.0
        self.shield_hp = 0.0
        self.shield_regen = 10.0

        self.hit_flash_timer = 0.0
        self.projectile_damage_mult = 1.0
        self._apply_scaling()

    def _apply_scaling(self) -> None:
        wave_scale = 1.0 + 0.10 * (self.wave_number - 1)
        power_hp_scale = 1.0 + 0.06 * self.player_power
        power_dmg_scale = 1.0 + 0.04 * self.player_power

        base_hp = float(self.max_hp)
        base_damage = float(self.damage_on_hit)
        self.max_hp = int(base_hp * wave_scale * power_hp_scale)
        self.hp = int(self.max_hp)
        self.damage_on_hit = int(base_damage * wave_scale * power_dmg_scale)

        self.projectile_damage = int(12 * wave_scale * power_dmg_scale)
        self.bomb_damage = int(18 * wave_scale * power_dmg_scale)
        self.laser_dps = 26.0 * wave_scale * (1.0 + 0.03 * self.player_power)

        self.shoot_interval = max(
            0.7, self.base_shoot_interval - 0.03 * (self.wave_number - 1)
        )
        self.bomb_interval = max(
            2.2, self.base_bomb_interval - 0.04 * (self.wave_number - 1)
        )
        self.laser_interval = max(
            4.5, self.base_laser_interval - 0.06 * (self.wave_number - 1)
        )
        self.tangential_speed *= 1.0 + 0.02 * (self.wave_number - 1)
        self.approach_speed *= 1.0 + 0.02 * (self.wave_number - 1)

        self.shield_max = 0.0
        self.shield_hp = 0.0
        self.shield_regen = 10.0 + 2.0 * max(0, self.wave_number - 1)

    def take_damage(self, amount: int) -> int:
        """Aplica dano, consumindo escudo se existir."""
        damage = int(amount)
        if damage <= 0:
            return 0
        self.hit_flash_timer = 0.06
        absorbed = 0
        if self.shield_hp > 0:
            absorbed = min(self.shield_hp, damage)
            self.shield_hp -= absorbed
            damage -= absorbed
        if damage > 0:
            before = self.hp
            self.hp = max(0, self.hp - damage)
            if self.hp <= 0:
                self.alive = False
            return before - self.hp
        return 0

    def update(
        self,
        dt: float,
        planet_pos: pygame.Vector2,
        enemies,
        projectiles,
        effects,
        wave_number: int,
        slot_system,
        planet,
        on_planet_damage=None,
        threat_direction: pygame.Vector2 | None = None,
    ) -> dict:
        """Atualiza o boss, retorna requests de spawn e bombas."""
        wave_number = max(1, int(wave_number))
        result = {"minions": [], "bombs": []}

        # Entrada em defesa por thresholds
        hp_ratio = self.hp / self.max_hp if self.max_hp > 0 else 0
        for threshold in sorted(self.defense_triggers.keys(), reverse=True):
            if hp_ratio <= threshold and not self.defense_triggers[threshold]:
                self.defense_triggers[threshold] = True
                result["minions"].extend(self._enter_defense(wave_number))

        if self.defense_timer > 0:
            self.defense_timer = max(0.0, self.defense_timer - dt)
            if self.defense_timer <= 0:
                self.boss_state = "orbit"

        # Atualiza bias com base na direcao de ameaca
        self._update_bias(dt, threat_direction, wave_number)

        # Movimento orbital
        self._update_movement(dt, planet_pos, threat_direction)

        # Ataques
        in_defense = self.boss_state == "defense"
        self._update_burst(dt)
        self._update_shoot(dt, planet_pos, projectiles)
        if not in_defense:
            self._update_bomb(dt, planet_pos, result)
        if self.laser_enabled and not in_defense:
            self._update_laser(
                dt, planet_pos, effects, planet, on_planet_damage
            )

        if self.shield_hp > 0 and self.shield_hp < self.shield_max:
            self.shield_hp = min(
                self.shield_max, self.shield_hp + self.shield_regen * dt
            )

        if self.hit_flash_timer > 0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

        return result

    def _update_movement(
        self,
        dt: float,
        planet_pos: pygame.Vector2,
        threat_direction: pygame.Vector2 | None,
    ) -> None:
        r = self.pos - planet_pos
        dist = r.length()
        if dist <= 0:
            r = pygame.Vector2(1, 0)
            dist = 1.0
        dir_radial = r / dist
        dir_tangent = pygame.Vector2(-dir_radial.y, dir_radial.x) * self.orbit_dir

        if self.boss_state == "approach":
            direction = (planet_pos - self.pos)
            if direction.length_squared() > 0:
                direction = direction.normalize()
            self.vel = direction * self.approach_speed
            if dist <= self.orbit_radius + 10:
                self.boss_state = "orbit"
                if threat_direction is not None:
                    self.orbit_angle_bias = math.atan2(threat_direction.y, threat_direction.x)
                    self._has_bias = True
                    self._threat_timer = self._threat_interval
        else:
            tangential = self.tangential_speed
            if self.boss_state == "defense":
                tangential *= 0.6
            elif self.boss_state == "burst":
                tangential *= 1.1
            radial_error = dist - self.orbit_radius
            if self._has_bias and self.bias_strength > 0:
                current_angle = math.atan2(r.y, r.x)
                delta = self._shortest_angle_diff(current_angle, self.orbit_angle_bias)
                orbit_dir_adjust = max(-1.0, min(1.0, delta)) * self.bias_strength
                tangential *= max(0.2, 1.0 + orbit_dir_adjust)
            self.vel = (
                dir_tangent * tangential
                - dir_radial * radial_error * self.correction_strength
            )

        self.pos += self.vel * dt

    def _update_burst(self, dt: float) -> None:
        if self.burst_timer > 0:
            self.burst_timer = max(0.0, self.burst_timer - dt)
            if self.burst_timer <= 0 and self.boss_state == "burst":
                self.boss_state = "orbit"

    def _update_shoot(self, dt: float, planet_pos: pygame.Vector2, projectiles) -> None:
        self.shoot_timer -= dt
        if self.shoot_timer > 0:
            return

        self.shoot_timer = self.shoot_interval
        self.boss_state = "burst"
        self.burst_timer = 0.25

        direction = planet_pos - self.pos
        if direction.length_squared() == 0:
            return
        direction = direction.normalize()
        offsets = [-self.projectile_spread, 0.0, self.projectile_spread]
        for deg in offsets:
            vec = direction.rotate(deg)
            vel = vec * self.projectile_speed
            projectiles.append(
                Projectile(
                    pos=self.pos.copy(),
                    vel=vel,
                    radius=5,
                    damage=int(self.projectile_damage),
                    lifetime=3.0,
                    owner="enemy",
                )
            )

    def _update_bomb(
        self, dt: float, planet_pos: pygame.Vector2, result: dict
    ) -> None:
        self.bomb_timer -= dt
        if self.bomb_timer > 0:
            return

        self.bomb_timer = self.bomb_interval
        direction = planet_pos - self.pos
        if direction.length_squared() == 0:
            return
        direction = direction.normalize()
        bomb = BossBomb(
            pos=self.pos.copy(),
            vel=direction * self.bomb_speed,
            fuse_time=self.bomb_fuse,
            explosion_radius=self.bomb_radius,
            damage=self.bomb_damage,
        )
        result["bombs"].append(bomb)

    def _update_laser(
        self,
        dt: float,
        planet_pos: pygame.Vector2,
        effects,
        planet,
        on_planet_damage=None,
    ) -> None:
        if not self._sweep_active:
            self.laser_timer -= dt
            if self.laser_timer > 0:
                return
            self.laser_timer = self.laser_interval
            base_angle = math.atan2(
                planet_pos.y - self.pos.y, planet_pos.x - self.pos.x
            )
            sweep_arc = math.radians(80)
            self._sweep_start = base_angle - sweep_arc / 2
            self._sweep_end = base_angle + sweep_arc / 2
            self._sweep_timer = 0.0
            self._sweep_active = True
            effects.append(
                LaserSweepEffect(
                    origin=self.pos.copy(),
                    angle_start=self._sweep_start,
                    angle_end=self._sweep_end,
                    duration=self.laser_duration,
                    telegraph=self.laser_telegraph,
                    color=(240, 200, 255),
                    width=3,
                )
            )
            return

        self._sweep_timer += dt
        if self._sweep_timer <= self.laser_telegraph:
            return

        t = (self._sweep_timer - self.laser_telegraph) / max(0.01, self.laser_duration)
        if t >= 1.0:
            self._sweep_active = False
            self._laser_accum = 0.0
            return

        angle = self._sweep_start + (self._sweep_end - self._sweep_start) * t
        if self._line_hits_planet(planet_pos, planet.radius, angle):
            self._laser_accum += self.laser_dps * dt
            applied = int(self._laser_accum)
            if applied > 0:
                absorbed, hp_damage = planet.take_damage(applied)
                if on_planet_damage is not None:
                    on_planet_damage(absorbed, hp_damage)
                self._laser_accum -= applied

    def _update_bias(
        self,
        dt: float,
        threat_direction: pygame.Vector2 | None,
        wave_number: int,
    ) -> None:
        wave_number = max(1, int(wave_number))
        if wave_number <= 2:
            self.bias_strength = 0.0
            self._has_bias = False
            return
        if wave_number <= 4:
            self.bias_strength = 0.4
        else:
            self.bias_strength = 0.65

        if threat_direction is None or threat_direction.length_squared() == 0:
            self._has_bias = False
            return

        self._threat_timer = max(0.0, self._threat_timer - dt)
        if self._threat_timer <= 0.0:
            self._threat_timer = self._threat_interval
            self.orbit_angle_bias = math.atan2(threat_direction.y, threat_direction.x)
            self._has_bias = True

    def _shortest_angle_diff(self, current: float, target: float) -> float:
        diff = (target - current + math.pi) % (math.tau) - math.pi
        return diff

    def _line_hits_planet(
        self, planet_pos: pygame.Vector2, planet_radius: float, angle: float
    ) -> bool:
        direction = pygame.Vector2(math.cos(angle), math.sin(angle))
        diff = planet_pos - self.pos
        proj = diff.dot(direction)
        if proj < 0:
            return False
        perp_sq = diff.length_squared() - proj * proj
        return perp_sq <= (planet_radius + 2.0) ** 2

    def _enter_defense(self, wave_number: int) -> list[dict]:
        self.boss_state = "defense"
        self.defense_timer = self.defense_duration
        shield_base = 120.0 if wave_number < 5 else 160.0
        self.shield_max = shield_base * (1.0 + 0.04 * self.player_power)
        self.shield_hp = self.shield_max

        count = 2 if wave_number < 5 else 3
        minions: list[dict] = []
        base_angle = random.uniform(0, math.tau)
        for i in range(count):
            angle = base_angle + (math.tau / count) * i
            offset = pygame.Vector2(math.cos(angle), math.sin(angle)) * (self.radius + 18)
            minions.append({"pos": self.pos + offset, "enemy_type": "kamikaze"})

        if wave_number >= 4:
            minions.append({"pos": self.pos + pygame.Vector2(0, -(self.radius + 22)), "enemy_type": "healer"})

        return minions

    def draw(self, surface) -> None:
        center = (int(self.pos.x), int(self.pos.y))
        r = int(self.radius)
        flash = self.hit_flash_timer > 0
        body_color = WHITE if flash else RED
        outline_color = (25, 25, 30)
        if self._has_bias and self.bias_strength > 0:
            outline_color = (120, 140, 180)

        shadow_radius = int(self.radius * 1.35)
        shadow_size = shadow_radius * 2 + 8
        shadow_surf = pygame.Surface((shadow_size, shadow_size), pygame.SRCALPHA)
        shadow_center = (shadow_size // 2, shadow_size // 2)
        pygame.draw.circle(shadow_surf, (0, 0, 0, 90), shadow_center, shadow_radius)
        surface.blit(
            shadow_surf,
            (center[0] - shadow_center[0] + 4, center[1] - shadow_center[1] + 4),
        )

        pygame.draw.circle(surface, outline_color, center, r + 4)
        pygame.draw.circle(surface, body_color, center, r)
        pygame.draw.circle(surface, GRAY, center, r, 3)

        if self.shield_hp > 0:
            pygame.draw.circle(surface, BLUE, center, r + 10, 2)

        if self.boss_state == "defense":
            pygame.draw.circle(surface, (200, 220, 255), center, r + 14, 2)

        # Barra de HP maior
        bar_w = 60
        bar_h = 6
        x = center[0] - bar_w // 2
        y = center[1] - r - 14
        hp_ratio = self.hp / self.max_hp if self.max_hp > 0 else 0
        pygame.draw.rect(surface, (80, 80, 90), (x, y, bar_w, bar_h))
        pygame.draw.rect(surface, (70, 200, 120), (x, y, int(bar_w * hp_ratio), bar_h))
