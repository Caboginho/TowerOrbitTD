from __future__ import annotations


UNLOCK_TABLE = [
    {"wave": 1, "kind": "offensive", "unit": "laser"},
    {"wave": 2, "kind": "offensive", "unit": "bomb"},
    {"wave": 3, "kind": "defensive", "unit": "mines"},
    {"wave": 4, "kind": "defensive", "unit": "chain_reaction"},
    {"wave": 5, "kind": "passive", "unit": "revitalization"},
    {"wave": 6, "kind": "passive", "unit": "radar"},
    {"wave": 7, "kind": "offensive", "unit": "nuke"},
]


class UnlockSystem:
    """Gerencia desbloqueios por boss/wave."""

    def __init__(self) -> None:
        self.unlocked = {
            "offensive": {"machinegun"},
            "defensive": {"shield"},
            "passive": set(),
        }
        self.table = list(UNLOCK_TABLE)

    def is_unlocked(self, kind: str, unit_id: str) -> bool:
        return unit_id in self.unlocked.get(kind, set())

    def unlock_for_wave(self, wave_number: int) -> list[tuple[str, str]]:
        """Desbloqueia unidades para uma wave especifica (boss)."""
        unlocked_now: list[tuple[str, str]] = []
        for entry in self.table:
            if entry["wave"] <= wave_number:
                kind = entry["kind"]
                unit = entry["unit"]
                if unit not in self.unlocked.get(kind, set()):
                    self.unlocked.setdefault(kind, set()).add(unit)
                    unlocked_now.append((kind, unit))
        return unlocked_now

    def get_next_unlock(self) -> dict | None:
        """Retorna o proximo desbloqueio pendente."""
        for entry in self.table:
            kind = entry["kind"]
            unit = entry["unit"]
            if unit not in self.unlocked.get(kind, set()):
                return dict(entry)
        return None

    def get_unlock_wave(self, kind: str, unit_id: str) -> int | None:
        for entry in self.table:
            if entry["kind"] == kind and entry["unit"] == unit_id:
                return int(entry["wave"])
        return None
