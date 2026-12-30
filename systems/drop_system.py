import random


class DropSystem:
    """Gera moedas e sucata ao eliminar inimigos."""

    def __init__(self, min_coins: int = 4, max_coins: int = 7) -> None:
        self.min_coins = int(min_coins)
        self.max_coins = int(max_coins)

    def coins_for_enemy(self, enemy) -> int:
        """Retorna a quantidade de moedas gerada por um inimigo morto."""
        return random.randint(self.min_coins, self.max_coins)

    def scrap_for_enemy(self, enemy) -> int:
        """Retorna sucata baseada no tipo de inimigo."""
        if getattr(enemy, "is_boss", False):
            return random.randint(8, 12)

        enemy_type = getattr(enemy, "enemy_type", "kamikaze")
        is_elite = getattr(enemy, "is_elite", False)

        if is_elite:
            chance = 0.7
            amount = random.randint(4, 6)
        elif enemy_type in ("shooter", "healer", "mp_diver"):
            chance = 0.4
            amount = random.randint(2, 4)
        else:
            chance = 0.1
            amount = random.randint(1, 3)

        return amount if random.random() < chance else 0

    def points_for_enemy(self, enemy) -> int:
        """Compat: retorna moedas como pontos."""
        return self.coins_for_enemy(enemy)
