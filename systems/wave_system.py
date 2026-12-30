import math
import random

import pygame

from content.waves import WAVE_DEFINITIONS


class WaveDefinition:
    """Define uma wave baseada em emitters."""

    def __init__(
        self,
        name: str,
        duration: float,
        emitters: list[dict],
        scalars_pattern: str | None = None,
    ) -> None:
        self.name = name
        self.duration = float(duration)
        self.emitters = emitters
        self.scalars_pattern = scalars_pattern


class WaveSystem:
    """Controla o ciclo de waves e gera posicoes de spawn."""

    PRE_BOSS_DELAY = 1.5

    def __init__(self, width: int, height: int, center: pygame.Vector2) -> None:
        self.width = int(width)
        self.height = int(height)
        self.center = pygame.Vector2(center)
        self.margin = 20.0

        self.waves: list[WaveDefinition] = [
            WaveDefinition(
                wave["name"],
                wave["duration"],
                wave["emitters"],
                wave.get("scalars_pattern"),
            )
            for wave in WAVE_DEFINITIONS
        ]
        self.base_duration = self.waves[0].duration if self.waves else 10.0
        self.base_spawn_rate = 1.5

        self.current_index = 0
        self.active = False
        self.between_waves = False
        self.boss_pending = False
        self.boss_active = False
        self.pre_boss = False
        self.pre_boss_timer = 0.0

        self.wave_timer = 0.0
        self.spawn_timer = 0.0
        self.spawned_count = 0
        self.current_definition: WaveDefinition | None = None
        self.emitter_states: list[dict] = []
        self.pattern_history: list[str] = []
        self.last_wave_total_spawns = 0
        self.current_total_target = 0
        self.current_start_quota = 0
        self.current_spawn_rate = 0.0
        self.spawn_rate_base_mult = 1.0

        # Padroes
        self.line_angle = 0.0
        self.pincer_angles = (0.0, math.pi)
        self.pincer_toggle = False
        self.spiral_angle = 0.0
        self.spiral_speed = 1.2
        self.spawn_mult = 1.0

    @property
    def wave_number(self) -> int:
        return self.current_index + 1

    def set_bounds(self, width: int, height: int, center: pygame.Vector2) -> None:
        self.width = int(width)
        self.height = int(height)
        self.center.update(center)

    def get_scalars(self, wave_number: int, pattern: str | None = None) -> dict:
        """Retorna multiplicadores de dificuldade para a wave."""
        n = max(1, int(wave_number))
        hp_mult = 1.0 + 0.08 * (n - 1)
        speed_mult = 1.0 + 0.03 * (n - 1)
        damage_mult = 1.0 + 0.06 * (n - 1)
        spawn_rate_add = 0.12 * (n - 1)
        duration_add = 0.6 * (n - 1)
        elite_chance = min(0.35, 0.04 * (n - 1))
        spawn_rate = self.base_spawn_rate + spawn_rate_add
        duration = self.base_duration + duration_add
        base_max = max(1, int(self.base_duration * self.base_spawn_rate))
        max_spawns = max(1, int(duration * spawn_rate))
        max_spawns_add = max_spawns - base_max
        drop_mult = 1.0

        if pattern == "elite_wave":
            hp_mult *= 1.35
            speed_mult *= 1.15
            damage_mult *= 1.25
            drop_mult *= 1.4
        return {
            "hp_mult": hp_mult,
            "speed_mult": speed_mult,
            "damage_mult": damage_mult,
            "spawn_rate": spawn_rate,
            "duration": duration,
            "spawn_rate_add": spawn_rate_add,
            "max_spawns_add": max_spawns_add,
            "elite_chance": elite_chance,
            "drop_mult": drop_mult,
        }

    @property
    def wave_scalars(self) -> dict:
        return self.get_scalars(self.wave_number, self.current_pattern)

    @property
    def current_pattern(self) -> str:
        if self.current_definition is not None and self.current_definition.scalars_pattern:
            return self.current_definition.scalars_pattern
        return ""

    @property
    def current_wave_name(self) -> str:
        if self.current_definition is not None:
            return self.current_definition.name
        return "Wave"

    def _build_definition(self) -> WaveDefinition:
        if self.current_index < len(self.waves):
            return self.waves[self.current_index]

        wave_number = self.wave_number
        duration = self.base_duration + 0.6 * (wave_number - 1)

        emitters: list[dict] = []
        emitters.append(
            {
                "start_time": 0.0,
                "end_time": duration,
                "pattern": "stream",
                "angle_mode": "fixed",
                "angle_value": random.uniform(0, math.tau),
                "spawn_rate": 1.2 + 0.05 * wave_number,
                "enemy_mix": {"kamikaze": 0.7, "shooter": 0.2, "healer": 0.1},
            }
        )
        emitters.append(
            {
                "start_time": duration * 0.2,
                "end_time": duration,
                "pattern": random.choice(["burst", "stagger", "ring", "spiral"]),
                "angle_mode": "sweep",
                "angle_value": random.uniform(0, math.tau),
                "sweep_speed": 0.6 + 0.05 * wave_number,
                "spawn_rate": 0.9 + 0.04 * wave_number,
                "ring_count": random.randint(6, 10),
                "burst_on": 1.1,
                "burst_off": 0.7,
                "enemy_mix": {"kamikaze": 0.5, "shooter": 0.25, "healer": 0.15, "mp_diver": 0.1},
            }
        )
        name = f"Wave {wave_number}"
        return WaveDefinition(name, duration, emitters)

    def start_next_wave(self) -> None:
        """Inicia a proxima wave."""
        self.active = True
        self.between_waves = False
        self.boss_pending = False
        self.boss_active = False
        self.pre_boss = False
        self.pre_boss_timer = 0.0
        self.wave_timer = 0.0
        self.spawn_timer = 0.0
        self.spawned_count = 0
        self.pincer_toggle = False
        self.current_definition = self._build_definition()
        self.pattern_history.append(self.current_definition.name)
        if len(self.pattern_history) > 6:
            self.pattern_history = self.pattern_history[-6:]
        self._init_emitter_states()
        self._compute_targets()

        # Prepara angulos dos padroes
        base_angle = random.uniform(0, math.tau)
        self.line_angle = base_angle
        self.pincer_angles = (base_angle, (base_angle + math.pi) % math.tau)
        self.spiral_angle = base_angle
        self.spiral_speed = 1.2

    def finish_wave(self) -> None:
        """Finaliza a wave e entra no estado entre waves."""
        self.active = False
        self.between_waves = True
        self.current_index += 1

    def start_boss(self) -> None:
        """Marca o inicio da luta contra o boss."""
        self.boss_pending = False
        self.boss_active = True
        self.pre_boss = False
        self.pre_boss_timer = 0.0

    def boss_defeated(self) -> None:
        """Finaliza a wave quando o boss morre."""
        self.boss_active = False
        self.last_wave_total_spawns = self.current_total_target
        self.finish_wave()

    def _init_emitter_states(self) -> None:
        self.emitter_states = []
        if self.current_definition is None:
            return
        for emitter in self.current_definition.emitters:
            base_angle = emitter.get("angle_value")
            if base_angle is None:
                base_angle = random.uniform(0, math.tau)
            self.emitter_states.append(
                {
                    "spawn_timer": 0.0,
                    "burst_timer": 0.0,
                    "burst_active": True,
                    "stagger_toggle": False,
                    "sweep_angle": float(base_angle),
                    "spiral_angle": float(base_angle),
                    "ring_index": 0,
                    "base_angle": float(base_angle),
                }
            )

    def _angle_to_edge(self, angle: float) -> pygame.Vector2:
        """Converte um angulo em uma posicao na borda da tela."""
        direction = pygame.Vector2(math.cos(angle), math.sin(angle))
        if direction.length_squared() == 0:
            direction = pygame.Vector2(1, 0)

        half_w = self.width / 2.0 + self.margin
        half_h = self.height / 2.0 + self.margin

        # Como o centro e o centro da tela, basta escalar ate a borda
        scale_x = half_w / abs(direction.x) if direction.x != 0 else float("inf")
        scale_y = half_h / abs(direction.y) if direction.y != 0 else float("inf")
        scale = min(scale_x, scale_y)

        return self.center + direction * scale

    def _spawn_angles(self, emitter: dict, state: dict) -> list[float]:
        pattern = emitter.get("pattern", "stream")
        angle_mode = emitter.get("angle_mode", "fixed")
        ring_count = int(emitter.get("ring_count", 8))
        stagger_spread = float(emitter.get("stagger_spread", 0.35))
        sweep_speed = float(emitter.get("sweep_speed", 0.8))

        def resolve_base_angle() -> float:
            if angle_mode == "random_each":
                return random.uniform(0, math.tau)
            if angle_mode == "sweep":
                return state["sweep_angle"]
            return state["base_angle"]

        base = resolve_base_angle()

        if pattern == "ring":
            step = math.tau / max(1, ring_count)
            return [base + step * i for i in range(ring_count)]

        if pattern == "stagger":
            offset = stagger_spread if state["stagger_toggle"] else -stagger_spread
            state["stagger_toggle"] = not state["stagger_toggle"]
            return [base + offset]

        if pattern == "spiral":
            angle = state["spiral_angle"]
            state["spiral_angle"] += sweep_speed * (1.0 / max(1.0, emitter.get("spawn_rate", 1.0)))
            return [angle]

        return [base]

    def _choose_from_mix(self, mix: dict) -> str:
        if not mix:
            return "kamikaze"
        types = list(mix.keys())
        weights = list(mix.values())
        return random.choices(types, weights=weights, k=1)[0]

    def update(self, dt: float, alive_enemies: int) -> list[dict]:
        """Atualiza o sistema e retorna requisicoes de spawn."""
        spawn_requests: list[dict] = []

        if self.between_waves:
            return spawn_requests

        if self.pre_boss:
            self.pre_boss_timer = max(0.0, self.pre_boss_timer - dt)
            if self.pre_boss_timer <= 0:
                self.pre_boss = False
                self.boss_pending = True
            return spawn_requests

        if self.boss_pending or self.boss_active:
            return spawn_requests

        if not self.active:
            return spawn_requests

        definition = self.current_definition or self._build_definition()
        self.wave_timer += dt

        if self.wave_timer <= definition.duration and self.spawned_count < self.current_total_target:
            # Fase A: inicio mais lento ate a quota inicial
            if self.spawned_count < self.current_start_quota:
                spawn_rate_current = self.spawn_rate_base_mult * 0.65
            else:
                t = min(1.0, max(0.0, self.wave_timer / max(0.1, definition.duration)))
                spawn_rate_current = self.spawn_rate_base_mult * (
                    0.85 + (1.20 - 0.85) * t
                )

            self.current_spawn_rate = spawn_rate_current * self.spawn_mult

            for idx, emitter in enumerate(definition.emitters):
                start_time = float(emitter.get("start_time", 0.0))
                end_time = float(emitter.get("end_time", definition.duration))
                if self.wave_timer < start_time or self.wave_timer > end_time:
                    continue

                state = self.emitter_states[idx]
                spawn_rate = float(emitter.get("spawn_rate", 1.0)) * self.current_spawn_rate
                spawn_interval = 1.0 / spawn_rate if spawn_rate > 0 else 0.0
                state["spawn_timer"] += dt

                if emitter.get("angle_mode") == "sweep":
                    sweep_speed = float(emitter.get("sweep_speed", 0.8))
                    state["sweep_angle"] += sweep_speed * dt

                if emitter.get("pattern") == "burst":
                    state["burst_timer"] += dt
                    burst_on = float(emitter.get("burst_on", 1.2))
                    burst_off = float(emitter.get("burst_off", 0.8))
                    if state["burst_active"] and state["burst_timer"] >= burst_on:
                        state["burst_timer"] -= burst_on
                        state["burst_active"] = False
                    elif not state["burst_active"] and state["burst_timer"] >= burst_off:
                        state["burst_timer"] -= burst_off
                        state["burst_active"] = True

                while spawn_interval > 0 and state["spawn_timer"] >= spawn_interval:
                    if emitter.get("pattern") == "burst" and not state["burst_active"]:
                        break
                    if self.spawned_count >= self.current_total_target:
                        break
                    state["spawn_timer"] -= spawn_interval
                    angles = self._spawn_angles(emitter, state)
                    enemy_type = self._choose_from_mix(emitter.get("enemy_mix", {}))
                    elite_bonus = float(emitter.get("elite_bonus", 0.0))
                    remaining = self.current_total_target - self.spawned_count
                    if remaining <= 0:
                        break
                    if len(angles) > remaining:
                        angles = angles[:remaining]
                    for angle in angles:
                        spawn_requests.append(
                            {
                                "pos": self._angle_to_edge(angle),
                                "enemy_type": enemy_type,
                                "elite_bonus": elite_bonus,
                            }
                        )
                        self.spawned_count += 1

        wave_done = False
        if alive_enemies <= 0:
            if self.spawned_count >= self.current_total_target:
                wave_done = True
            elif self.wave_timer >= definition.duration:
                wave_done = True

        if wave_done:
            if not self.boss_active and not self.boss_pending and not self.pre_boss:
                self.pre_boss = True
                self.pre_boss_timer = self.PRE_BOSS_DELAY
                self.active = False

        return spawn_requests

    def _compute_targets(self) -> None:
        definition = self.current_definition
        if definition is None:
            self.current_total_target = 8
            self.current_start_quota = 6
            return

        base_total = self._estimate_base_total(definition)
        self.spawn_rate_base_mult = 1.0
        if self.wave_number <= 5:
            base_total = int(base_total * 0.8)
            self.spawn_rate_base_mult *= 0.85
        total_target = max(8, int(base_total))

        if self.last_wave_total_spawns > 0:
            start_quota = math.ceil(self.last_wave_total_spawns / 4)
        else:
            start_quota = math.ceil(total_target * 0.35)

        start_quota = max(6, start_quota)
        start_quota = min(start_quota, max(6, int(total_target * 0.60)))

        self.current_total_target = total_target
        self.current_start_quota = max(1, start_quota)

    def _estimate_base_total(self, definition: WaveDefinition) -> int:
        total = 0.0
        for emitter in definition.emitters:
            start_time = float(emitter.get("start_time", 0.0))
            end_time = float(emitter.get("end_time", definition.duration))
            duration = max(0.0, end_time - start_time)
            spawn_rate = float(emitter.get("spawn_rate", 1.0))
            pattern = emitter.get("pattern", "stream")
            ring_count = int(emitter.get("ring_count", 8))

            pattern_mult = 1.0
            if pattern == "ring":
                pattern_mult = max(1, ring_count)
            elif pattern == "burst":
                burst_on = float(emitter.get("burst_on", 1.2))
                burst_off = float(emitter.get("burst_off", 0.8))
                cycle = burst_on + burst_off
                if cycle > 0:
                    pattern_mult *= burst_on / cycle

            total += duration * spawn_rate * pattern_mult

        return max(1, int(total))
