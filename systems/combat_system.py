class CombatSystem:
    """Processa colisoes entre projeteis e inimigos."""

    @staticmethod
    def handle_projectiles_vs_enemies(projectiles, enemies, on_damage=None) -> None:
        for projectile in projectiles:
            if not projectile.alive:
                continue
            if getattr(projectile, "owner", "planet") != "planet":
                continue

            for enemy in enemies:
                if not enemy.alive:
                    continue

                # Colisao por distancia (circulos)
                distance = projectile.pos.distance_to(enemy.pos)
                if distance <= projectile.radius + enemy.radius:
                    applied = enemy.take_damage(projectile.damage)
                    if on_damage is not None and applied > 0:
                        on_damage(enemy, applied)
                    projectile.alive = False
                    break

    @staticmethod
    def handle_projectiles_vs_planet(projectiles, planet, on_damage=None) -> None:
        for projectile in projectiles:
            if not projectile.alive:
                continue
            if getattr(projectile, "owner", "planet") != "enemy":
                continue

            distance = projectile.pos.distance_to(planet.pos)
            if distance <= projectile.radius + planet.radius:
                absorbed, hp_damage = planet.take_damage(projectile.damage)
                if on_damage is not None and (absorbed > 0 or hp_damage > 0):
                    on_damage(absorbed, hp_damage)
                projectile.alive = False

    @staticmethod
    def apply_aoe(center, radius: float, damage: int, enemies, on_damage=None) -> None:
        """Aplica dano em area a inimigos vivos dentro do raio."""
        for enemy in enemies:
            if not enemy.alive:
                continue
            distance = center.distance_to(enemy.pos)
            if distance <= radius + enemy.radius:
                applied = enemy.take_damage(damage)
                if on_damage is not None and applied > 0:
                    on_damage(enemy, applied)
