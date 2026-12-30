import math
import random
from dataclasses import dataclass

import pygame

from content.definitions import DEFENSIVE_UNITS, OFFENSIVE_UNITS, PASSIVE_UNITS
from settings import BLUE, GREEN, RED, WHITE


@dataclass
class Slot:
    """Representa um slot orbital."""

    kind: str
    index: int
    pos: pygame.Vector2
    radius: float
    equipped: dict | None = None
    target_pos: pygame.Vector2 | None = None
    locked_until_wave_end: bool = False


class SlotSystem:
    """Gerencia slots orbitais ofensivos/defensivos/passivos."""

    def __init__(self, center: pygame.Vector2, capacities: dict) -> None:
        self.center = pygame.Vector2(center)
        self.capacities = dict(capacities)
        self.slots: list[Slot] = []
        self.font = pygame.font.SysFont("arial", 14)
        self.ring_rotation = {"offensive": 0.0, "defensive": 0.0}
        self._build_slots()

    def set_center(self, center: pygame.Vector2) -> None:
        self.center.update(center)

    def needs_refresh(self, capacities: dict) -> bool:
        return self.capacities != capacities

    def rebuild(self, capacities: dict, preserve_equipped: bool = True) -> None:
        """Recria slots e opcionalmente preserva os equipados."""
        equipped_map = self._collect_equipped_map() if preserve_equipped else None
        locked_map = self._collect_locked_map() if preserve_equipped else None
        prev_caps = dict(self.capacities)
        for kind in ("offensive", "defensive"):
            if capacities.get(kind, 0) > prev_caps.get(kind, 0):
                self.ring_rotation[kind] += random.uniform(0.4, 1.2)
        self.capacities = dict(capacities)
        self._build_slots(equipped_map, locked_map)

    def update_capacities(self, capacities: dict) -> None:
        """Compatibilidade: recria slots mantendo equipados."""
        self.rebuild(capacities, preserve_equipped=True)

    def _collect_equipped_map(self) -> dict:
        equip_map: dict[str, dict[int, str]] = {
            "offensive": {},
            "defensive": {},
            "passive": {},
        }
        for slot in self.slots:
            if slot.equipped:
                equip_map[slot.kind][slot.index] = slot.equipped
        return equip_map

    def _collect_locked_map(self) -> dict:
        lock_map: dict[str, dict[int, bool]] = {
            "offensive": {},
            "defensive": {},
            "passive": {},
        }
        for slot in self.slots:
            if slot.locked_until_wave_end:
                lock_map[slot.kind][slot.index] = True
        return lock_map

    def _build_slots(self, equip_map: dict | None = None, lock_map: dict | None = None) -> None:
        old_slots = {(slot.kind, slot.index): slot for slot in self.slots}
        self.slots = []
        if equip_map is None:
            equip_map = {
                "offensive": {},
                "defensive": {},
                "passive": {},
            }
        if lock_map is None:
            lock_map = {
                "offensive": {},
                "defensive": {},
                "passive": {},
            }

        self._build_ring_slots(
            kind="offensive",
            count=self.capacities.get("offensive", 0),
            ring_radius=170,
            slot_radius=13,
            equip_map=equip_map.get("offensive", {}),
            lock_map=lock_map.get("offensive", {}),
            old_slots=old_slots,
        )
        self._build_ring_slots(
            kind="defensive",
            count=self.capacities.get("defensive", 0),
            ring_radius=120,
            slot_radius=13,
            equip_map=equip_map.get("defensive", {}),
            lock_map=lock_map.get("defensive", {}),
            old_slots=old_slots,
        )
        self._build_passive_slots(
            count=self.capacities.get("passive", 0),
            slot_radius=12,
            equip_map=equip_map.get("passive", {}),
            lock_map=lock_map.get("passive", {}),
            old_slots=old_slots,
        )

    def _build_ring_slots(
        self,
        kind: str,
        count: int,
        ring_radius: float,
        slot_radius: float,
        equip_map: dict[int, str],
        lock_map: dict[int, bool],
        old_slots: dict,
    ) -> None:
        if count <= 0:
            return

        start_angle = -math.pi / 2 + self.ring_rotation.get(kind, 0.0)
        step = math.tau / count if count > 0 else 0
        for index in range(count):
            angle = start_angle + step * index
            offset = pygame.Vector2(math.cos(angle), math.sin(angle)) * ring_radius
            pos = self.center + offset
            equipped = equip_map.get(index)
            locked = bool(lock_map.get(index, False))
            key = (kind, index)
            if key in old_slots:
                slot = old_slots[key]
                slot.radius = slot_radius
                slot.equipped = equipped
                slot.target_pos = pygame.Vector2(pos)
                slot.locked_until_wave_end = locked
                self.slots.append(slot)
            else:
                slot = Slot(
                    kind=kind,
                    index=index,
                    pos=self.center.copy(),
                    radius=slot_radius,
                    equipped=equipped,
                    target_pos=pygame.Vector2(pos),
                    locked_until_wave_end=locked,
                )
                self.slots.append(slot)

    def _build_passive_slots(
        self,
        count: int,
        slot_radius: float,
        equip_map: dict[int, str],
        lock_map: dict[int, bool],
        old_slots: dict,
    ) -> None:
        if count <= 0:
            return

        for index in range(count):
            offset = self._passive_offset(index)
            pos = self.center + offset
            equipped = equip_map.get(index)
            locked = bool(lock_map.get(index, False))
            key = ("passive", index)
            if key in old_slots:
                slot = old_slots[key]
                slot.radius = slot_radius
                slot.equipped = equipped
                slot.target_pos = pygame.Vector2(pos)
                slot.locked_until_wave_end = locked
                self.slots.append(slot)
            else:
                slot = Slot(
                    kind="passive",
                    index=index,
                    pos=self.center.copy(),
                    radius=slot_radius,
                    equipped=equipped,
                    target_pos=pygame.Vector2(pos),
                    locked_until_wave_end=locked,
                )
                self.slots.append(slot)

    def _passive_offset(self, index: int) -> pygame.Vector2:
        # Primeiros dois slots fixos; os demais seguem em linhas
        col = index % 2
        row = index // 2
        x = -55 if col == 0 else 55
        y = -55 + row * 65
        return pygame.Vector2(x, y)

    def get_slot_at(self, mouse_pos: pygame.Vector2) -> Slot | None:
        pos = pygame.Vector2(mouse_pos)
        for slot in self.slots:
            if pos.distance_to(slot.pos) <= slot.radius:
                return slot
        return None

    def update(self, dt: float) -> None:
        """Anima slots em direcao ao target_pos."""
        if not self.slots:
            return
        alpha = min(1.0, dt * 10.0)
        for slot in self.slots:
            if slot.target_pos is None:
                slot.target_pos = slot.pos
            delta = slot.target_pos - slot.pos
            if delta.length_squared() > 0.01:
                slot.pos += delta * alpha

    def draw(self, surface) -> None:
        for slot in self.slots:
            color = self._slot_color(slot.kind)
            center = (int(slot.pos.x), int(slot.pos.y))
            pygame.draw.circle(surface, color, center, int(slot.radius), 2)

            if slot.equipped:
                unit_id, level = self._equip_info(slot.equipped)
                symbol = self._glyph_for(unit_id, level)
                label = self.font.render(symbol, True, WHITE)
                rect = label.get_rect(center=center)
                surface.blit(label, rect)

            if slot.locked_until_wave_end:
                self._draw_lock(surface, center, int(slot.radius))

    def _slot_color(self, kind: str):
        if kind == "offensive":
            return WHITE
        if kind == "defensive":
            return GREEN
        return BLUE

    def _glyph_for(self, unit_id: str, level: int) -> str:
        level = max(1, min(3, int(level)))
        if not unit_id:
            return "?"
        for catalog in (OFFENSIVE_UNITS, DEFENSIVE_UNITS, PASSIVE_UNITS):
            if unit_id in catalog:
                unit = catalog[unit_id]
                levels = unit.get("levels", {})
                level_def = levels.get(level) or levels.get(1) or {}
                glyph = level_def.get("glyph") or unit.get("glyph")
                if glyph:
                    return str(glyph).upper()
        return unit_id[0].upper()

    def _equip_info(self, equipped) -> tuple[str, int]:
        if isinstance(equipped, dict):
            return str(equipped.get("id", "")), int(equipped.get("level", 1))
        return str(equipped), 1

    def _draw_lock(self, surface, center: tuple[int, int], radius: int) -> None:
        lock_w = max(8, int(radius * 0.9))
        lock_h = max(6, int(radius * 0.6))
        x = center[0] - lock_w // 2
        y = center[1] - lock_h // 2 + 2
        pygame.draw.rect(surface, (30, 30, 30), (x - 1, y - 1, lock_w + 2, lock_h + 2))
        pygame.draw.rect(surface, WHITE, (x, y, lock_w, lock_h), 1)
        arc_radius = max(4, lock_w // 3)
        arc_center = (center[0], y - 2)
        pygame.draw.circle(surface, WHITE, arc_center, arc_radius, 1)
