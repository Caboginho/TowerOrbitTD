class DifficultySystem:
    """Tabela de dificuldades e multiplicadores."""

    ENEMY_DAMAGE_BASE = 0.80  # nerf global ~20%

    # Valores finais desejados (enemy_dmg_final): 0.80 / 0.80 / 0.90 / 1.00
    # Para aplicar o nerf base, usamos multiplicadores relativos abaixo.
    _TABLE = {
        "easy": {
            "label": "Facil",
            "label_short": "F",
            "enemy_hp_mult": 0.90,
            "enemy_dmg_mult": 1.00,  # 0.80 final
            "spawn_mult": 0.90,
            "drop_mult": 1.10,
        },
        "normal": {
            "label": "Normal",
            "label_short": "N",
            "enemy_hp_mult": 1.00,
            "enemy_dmg_mult": 1.00,  # 0.80 final
            "spawn_mult": 1.00,
            "drop_mult": 1.00,
        },
        "hard": {
            "label": "Dificil",
            "label_short": "D",
            "enemy_hp_mult": 1.15,
            "enemy_dmg_mult": 1.125,  # 0.90 final
            "spawn_mult": 1.10,
            "drop_mult": 0.95,
        },
        "insane": {
            "label": "Insano",
            "label_short": "I",
            "enemy_hp_mult": 1.30,
            "enemy_dmg_mult": 1.25,  # 1.00 final
            "spawn_mult": 1.20,
            "drop_mult": 0.90,
        },
    }

    def __init__(self, difficulty_id: str = "normal") -> None:
        diff = str(difficulty_id or "normal").lower()
        if diff not in self._TABLE:
            diff = "normal"
        self.difficulty_id = diff
        self.data = dict(self._TABLE[diff])

    @property
    def label(self) -> str:
        return self.data.get("label", "Normal")

    @property
    def label_short(self) -> str:
        return self.data.get("label_short", "N")

    @property
    def enemy_hp_mult(self) -> float:
        return float(self.data.get("enemy_hp_mult", 1.0))

    @property
    def enemy_dmg_mult(self) -> float:
        return float(self.data.get("enemy_dmg_mult", 1.0))

    @property
    def enemy_damage_effective(self) -> float:
        return self.ENEMY_DAMAGE_BASE * self.enemy_dmg_mult

    @property
    def spawn_mult(self) -> float:
        return float(self.data.get("spawn_mult", 1.0))

    @property
    def drop_mult(self) -> float:
        return float(self.data.get("drop_mult", 1.0))
