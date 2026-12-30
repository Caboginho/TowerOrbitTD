import math

WAVE_DEFINITIONS = [
    {
        "name": "Primeira Onda",
        "duration": 12.0,
        "emitters": [
            {
                "start_time": 0.0,
                "end_time": 12.0,
                "pattern": "stream",
                "angle_mode": "fixed",
                "angle_value": math.radians(0),
                "spawn_rate": 1.1,
                "enemy_mix": {"kamikaze": 1.0},
            },
            {
                "start_time": 2.0,
                "end_time": 12.0,
                "pattern": "stagger",
                "angle_mode": "fixed",
                "angle_value": math.radians(180),
                "spawn_rate": 0.8,
                "stagger_spread": math.radians(18),
                "enemy_mix": {"kamikaze": 0.85, "shooter": 0.15},
            },
        ],
    },
    {
        "name": "Dupla Frente",
        "duration": 14.0,
        "emitters": [
            {
                "start_time": 0.0,
                "end_time": 14.0,
                "pattern": "stream",
                "angle_mode": "fixed",
                "angle_value": math.radians(20),
                "spawn_rate": 1.2,
                "enemy_mix": {"kamikaze": 0.75, "shooter": 0.25},
            },
            {
                "start_time": 0.0,
                "end_time": 14.0,
                "pattern": "stream",
                "angle_mode": "fixed",
                "angle_value": math.radians(200),
                "spawn_rate": 1.0,
                "enemy_mix": {"kamikaze": 0.6, "shooter": 0.4},
            },
        ],
    },
    {
        "name": "Anel",
        "duration": 16.0,
        "emitters": [
            {
                "start_time": 0.0,
                "end_time": 16.0,
                "pattern": "ring",
                "angle_mode": "fixed",
                "angle_value": math.radians(0),
                "ring_count": 6,
                "spawn_rate": 0.6,
                "enemy_mix": {"kamikaze": 0.7, "shooter": 0.2, "healer": 0.1},
            }
        ],
    },
    {
        "name": "Espiral",
        "duration": 18.0,
        "emitters": [
            {
                "start_time": 0.0,
                "end_time": 18.0,
                "pattern": "spiral",
                "angle_mode": "sweep",
                "angle_value": math.radians(0),
                "sweep_speed": 1.2,
                "spawn_rate": 1.0,
                "enemy_mix": {"kamikaze": 0.6, "shooter": 0.2, "healer": 0.2},
            },
            {
                "start_time": 6.0,
                "end_time": 18.0,
                "pattern": "burst",
                "angle_mode": "fixed",
                "angle_value": math.radians(180),
                "spawn_rate": 2.0,
                "burst_on": 1.0,
                "burst_off": 0.8,
                "enemy_mix": {"kamikaze": 0.7, "shooter": 0.3},
            },
        ],
    },
    {
        "name": "Rajadas Cruzadas",
        "duration": 18.0,
        "emitters": [
            {
                "start_time": 0.0,
                "end_time": 18.0,
                "pattern": "burst",
                "angle_mode": "fixed",
                "angle_value": math.radians(90),
                "spawn_rate": 2.2,
                "burst_on": 1.1,
                "burst_off": 0.7,
                "enemy_mix": {"kamikaze": 0.55, "shooter": 0.25, "mp_diver": 0.2},
            },
            {
                "start_time": 2.0,
                "end_time": 18.0,
                "pattern": "burst",
                "angle_mode": "fixed",
                "angle_value": math.radians(270),
                "spawn_rate": 2.0,
                "burst_on": 1.0,
                "burst_off": 0.8,
                "enemy_mix": {"kamikaze": 0.6, "shooter": 0.2, "mp_diver": 0.2},
            },
        ],
    },
]
