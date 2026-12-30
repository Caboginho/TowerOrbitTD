import pygame

from content.definitions import OFFENSIVE_UNITS
from entities.effect import LaserBeamEffect
from entities.projectile import Projectile


class TurretSystem:
    """Gerencia armas ofensivas baseadas em slots (machinegun e laser)."""

    def __init__(self) -> None:
        self.machinegun_timers: dict[tuple[str, int, str], float] = {}
        self.laser_accum: dict[tuple[str, int, str], float] = {}

        self.machinegun_range = 520.0
        self.machinegun_cooldown_base = 0.22
        self.machinegun_min_cooldown = 0.06
        self.machinegun_projectile_speed = 600.0

        self.laser_range = 460.0
        self.laser_dps = 30.0

    def update(
        self,
        dt: float,
        slot_system,
        enemies,
        projectiles,
        effects,
        cooldown: float,
        damage_bonus: int,
        on_enemy_damage=None,
    ) -> tuple[int, int]:
        mg_count = 0
        laser_count = 0
        active_mg: set[tuple[str, int, str]] = set()
        active_laser: set[tuple[str, int, str]] = set()

        for slot in slot_system.slots:
            if slot.kind != "offensive":
                continue
            unit_id, level = self._equip_info(slot.equipped)
            if unit_id == "machinegun":
                mg_count += 1
                key = ("offensive", slot.index, "machinegun")
                active_mg.add(key)
                self._update_machinegun(
                    dt,
                    key,
                    slot.pos,
                    enemies,
                    projectiles,
                    damage_bonus,
                    level,
                    cooldown,
                )
            elif unit_id == "laser":
                laser_count += 1
                key = ("offensive", slot.index, "laser")
                active_laser.add(key)
                self._update_laser(
                    dt,
                    key,
                    slot.pos,
                    enemies,
                    effects,
                    level,
                    on_enemy_damage,
                )

        if self.machinegun_timers:
            self.machinegun_timers = {
                key: value for key, value in self.machinegun_timers.items() if key in active_mg
            }
        if self.laser_accum:
            self.laser_accum = {
                key: value for key, value in self.laser_accum.items() if key in active_laser
            }

        return mg_count, laser_count

    def _update_machinegun(
        self,
        dt: float,
        key: tuple[str, int, str],
        origin: pygame.Vector2,
        enemies,
        projectiles,
        damage_bonus: int,
        level: int,
        cooldown: float,
    ) -> None:
        timer = self.machinegun_timers.get(key, 0.0)
        timer = max(0.0, timer - dt)

        stats = self._level_stats("machinegun", level)
        style = self._level_style("machinegun", level)
        damage = int(stats.get("damage", 6)) + int(damage_bonus)
        projectiles_count = int(stats.get("projectiles", 1))
        spread_deg = float(stats.get("spread_deg", 0.0))
        fire_rate_mult = float(stats.get("fire_rate_mult", 1.0))
        projectile_color = style.get("projectile_color")

        target = self._find_target(origin, enemies, self.machinegun_range)
        if target is not None and timer <= 0:
            to_target = target.pos - origin
            dist = to_target.length()
            if dist <= 0:
                self.machinegun_timers[key] = timer
                return
            lead_time = dist / max(1.0, self.machinegun_projectile_speed)
            lead_time = min(0.6, max(0.0, lead_time))
            aim_point = target.pos + target.vel * lead_time
            aim_vec = aim_point - origin
            if aim_vec.length_squared() <= 0:
                self.machinegun_timers[key] = timer
                return
            direction = aim_vec.normalize()
            directions = [direction]
            if projectiles_count > 1 and spread_deg > 0:
                if projectiles_count == 2:
                    offsets = [-spread_deg / 2, spread_deg / 2]
                else:
                    step = spread_deg / max(1, projectiles_count - 1)
                    offsets = [
                        -spread_deg / 2 + step * i for i in range(projectiles_count)
                    ]
                directions = [direction.rotate(deg) for deg in offsets]

            for dir_vec in directions:
                velocity = dir_vec * self.machinegun_projectile_speed
                projectiles.append(
                    Projectile(
                        pos=origin.copy(),
                        vel=velocity,
                        radius=5,
                        damage=damage,
                        lifetime=2.0,
                        owner="planet",
                        color=projectile_color,
                    )
                )
            base_cd = cooldown if cooldown > 0 else self.machinegun_cooldown_base
            base_cd *= fire_rate_mult
            timer = max(self.machinegun_min_cooldown, base_cd)

        self.machinegun_timers[key] = timer

    def _update_laser(
        self,
        dt: float,
        key: tuple[str, int, str],
        origin: pygame.Vector2,
        enemies,
        effects,
        level: int,
        on_enemy_damage=None,
    ) -> None:
        stats = self._level_stats("laser", level)
        style = self._level_style("laser", level)
        range_value = float(stats.get("range", self.laser_range))
        dps = float(stats.get("dps", self.laser_dps))
        beam_color = style.get("beam_color", (255, 255, 255))
        beam_width = int(style.get("beam_width", 2))

        target = self._find_target(origin, enemies, range_value)
        if target is None:
            self.laser_accum[key] = 0.0
            return

        accum = self.laser_accum.get(key, 0.0)
        accum += dps * dt
        applied = int(accum)
        if applied > 0:
            applied = target.take_damage(applied)
            if on_enemy_damage is not None and applied > 0:
                on_enemy_damage(target, applied)
            accum -= applied
        self.laser_accum[key] = accum

        effects.append(
            LaserBeamEffect(
                start=origin,
                end=target.pos,
                lifetime=0.06,
                color=beam_color,
                width=beam_width,
            )
        )

    def _find_target(self, origin: pygame.Vector2, enemies, range_value: float):
        range_sq = range_value * range_value
        best = None
        best_sq = None
        for enemy in enemies:
            if not enemy.alive:
                continue
            dist_sq = (enemy.pos - origin).length_squared()
            if dist_sq <= range_sq and (best is None or dist_sq < best_sq):
                best = enemy
                best_sq = dist_sq
        return best

    def _equip_info(self, equipped) -> tuple[str | None, int]:
        if isinstance(equipped, dict):
            return equipped.get("id"), int(equipped.get("level", 1))
        if isinstance(equipped, str):
            return equipped, 1
        return None, 1

    def _level_def(self, unit_id: str, level: int) -> dict:
        unit = OFFENSIVE_UNITS.get(unit_id, {})
        levels = unit.get("levels", {})
        return levels.get(int(level)) or levels.get(1) or {}

    def _level_stats(self, unit_id: str, level: int) -> dict:
        return self._level_def(unit_id, level).get("stats", {})

    def _level_style(self, unit_id: str, level: int) -> dict:
        return self._level_def(unit_id, level).get("style", {})
