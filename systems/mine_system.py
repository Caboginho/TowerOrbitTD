from content.definitions import DEFENSIVE_UNITS
from entities.effect import ExplosionEffect
from entities.mine import Mine
from systems.combat_system import CombatSystem


class MineSystem:
    """Gerencia minas defensivas baseadas em slots."""

    def __init__(self) -> None:
        self.mines: list[Mine] = []

    def rebuild_from_slots(self, slot_system) -> None:
        """Cria minas a partir dos slots defensivos com 'mines' preservando timers."""
        old_map: dict[tuple[str, int], Mine] = {}
        for mine in self.mines:
            old_map[(getattr(mine, "_kind", "defensive"), getattr(mine, "_index", -1))] = mine

        new_mines: list[Mine] = []
        for slot in slot_system.slots:
            unit_id, level = self._equip_info(slot.equipped)
            if slot.kind != "defensive" or unit_id != "mines":
                continue
            key = (slot.kind, slot.index)
            level_def = self._mine_level_def(level)
            style = level_def.get("style", {})
            color = style.get("color")
            if key in old_map:
                mine = old_map[key]
                mine.pos.update(slot.pos)
                mine.level = level
                if color:
                    mine.color = color
            else:
                mine = Mine(pos=slot.pos, level=level, color=color)
            # Anexa metadados para estabilidade
            mine._kind = slot.kind
            mine._index = slot.index
            new_mines.append(mine)

        self.mines = new_mines

    def update(self, dt: float, enemies, effects, on_damage=None, on_explosion=None) -> None:
        for mine in self.mines:
            stats = self._mine_stats(mine.level)
            mine.damage = int(stats.get("damage", 40))
            mine.explosion_radius = float(stats.get("radius", 90))
            mine.update(dt)
            if mine.armed and mine.try_trigger(enemies):
                level_def = self._mine_level_def(mine.level)
                style = level_def.get("style", {})
                effects.append(
                    ExplosionEffect(
                        center=mine.pos,
                        max_radius=mine.explosion_radius,
                        color=style.get("explosion_color", (255, 230, 200)),
                    )
                )
                if on_explosion is not None:
                    on_explosion(mine.pos)
                CombatSystem.apply_aoe(
                    mine.pos, mine.explosion_radius, mine.damage, enemies, on_damage
                )
                shard_damage = int(stats.get("shard_damage", 0))
                shard_radius = float(stats.get("shard_radius", 0.0))
                if shard_damage > 0 and shard_radius > 0:
                    effects.append(
                        ExplosionEffect(
                            center=mine.pos,
                            max_radius=shard_radius,
                            lifetime=0.35,
                            color=style.get("shard_color", (255, 200, 140)),
                        )
                    )
                    CombatSystem.apply_aoe(
                        mine.pos, shard_radius, shard_damage, enemies, on_damage
                    )

    def draw(self, surface) -> None:
        for mine in self.mines:
            mine.draw(surface)

    def _equip_info(self, equipped) -> tuple[str | None, int]:
        if isinstance(equipped, dict):
            unit_id = equipped.get("id")
            level = int(equipped.get("level", 1))
            return unit_id, level
        if isinstance(equipped, str):
            return equipped, 1
        return None, 1

    def _mine_level_def(self, level: int) -> dict:
        unit = DEFENSIVE_UNITS.get("mines", {})
        levels = unit.get("levels", {})
        return levels.get(int(level)) or levels.get(1) or {}

    def _mine_stats(self, level: int) -> dict:
        return self._mine_level_def(level).get("stats", {})
