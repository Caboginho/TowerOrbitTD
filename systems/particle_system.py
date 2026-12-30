import math
import random

import pygame

from entities.particle import Particle


class ParticleSystem:
    """Sistema simples de particulas para explosoes e trilhas."""

    def __init__(self, max_particles: int = 800) -> None:
        self.particles: list[Particle] = []
        self.max_particles = int(max_particles)

    def emit_explosion(
        self,
        center: pygame.Vector2,
        count: int = 18,
        speed_min: float = 120.0,
        speed_max: float = 260.0,
        lifetime_min: float = 0.35,
        lifetime_max: float = 0.7,
    ) -> None:
        center = pygame.Vector2(center)
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            speed = random.uniform(speed_min, speed_max)
            vel = pygame.Vector2(math.cos(angle), math.sin(angle)) * speed
            lifetime = random.uniform(lifetime_min, lifetime_max)
            size = random.uniform(2.0, 4.0)
            base = (255, 200, 120)
            color = (
                max(0, min(255, base[0] + random.randint(-20, 20))),
                max(0, min(255, base[1] + random.randint(-20, 20))),
                max(0, min(255, base[2] + random.randint(-20, 20))),
            )
            self._add(Particle(center, vel, lifetime, size, color))

    def emit_trail(
        self,
        pos: pygame.Vector2,
        direction: pygame.Vector2,
        count: int = 1,
        color: tuple[int, int, int] = (180, 180, 190),
    ) -> None:
        dir_vec = pygame.Vector2(direction)
        if dir_vec.length_squared() <= 0.001:
            return
        dir_vec = dir_vec.normalize()
        perp = pygame.Vector2(-dir_vec.y, dir_vec.x)
        for _ in range(count):
            speed = random.uniform(40.0, 90.0)
            spread = random.uniform(-0.6, 0.6)
            vel = (-dir_vec + perp * spread * 0.35) * speed
            lifetime = random.uniform(0.25, 0.45)
            size = random.uniform(1.4, 2.6)
            self._add(Particle(pos, vel, lifetime, size, color))

    def update(self, dt: float) -> None:
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.alive]
        if len(self.particles) > self.max_particles:
            self.particles = self.particles[-self.max_particles :]

    def draw(self, surface) -> None:
        for particle in self.particles:
            particle.draw(surface)

    def _add(self, particle: Particle) -> None:
        if len(self.particles) >= self.max_particles:
            return
        self.particles.append(particle)
