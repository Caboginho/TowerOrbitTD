OFFENSIVE_UNITS = {
    "laser": {
        "id": "laser",
        "name": "Laser",
        "glyph": "L",
        "desc": "Raio continuo",
        "levels": {
            1: {
                "name": "Laser Ambar",
                "glyph": "L1",
                "stats": {"dps": 28.0, "range": 460.0},
                "style": {"beam_color": (255, 210, 90), "beam_width": 2},
            },
            2: {
                "name": "Laser Safira",
                "glyph": "L2",
                "stats": {"dps": 36.0, "range": 470.0},
                "style": {"beam_color": (120, 175, 255), "beam_width": 2},
            },
            3: {
                "name": "Laser Violeta",
                "glyph": "L3",
                "stats": {"dps": 46.0, "range": 480.0},
                "style": {"beam_color": (200, 120, 255), "beam_width": 3},
            },
        },
    },
    "machinegun": {
        "id": "machinegun",
        "name": "Metralhadora",
        "glyph": "M",
        "desc": "Disparo rapido",
        "levels": {
            1: {
                "name": "Metralhadora I",
                "glyph": "M1",
                "stats": {
                    "damage": 6,
                    "projectiles": 1,
                    "spread_deg": 4.0,
                    "fire_rate_mult": 1.0,
                },
                "style": {"projectile_color": (245, 245, 245)},
            },
            2: {
                "name": "Metralhadora II",
                "glyph": "M2",
                "stats": {
                    "damage": 8,
                    "projectiles": 2,
                    "spread_deg": 6.0,
                    "fire_rate_mult": 1.0,
                },
                "style": {"projectile_color": (180, 220, 255)},
            },
            3: {
                "name": "Metralhadora III",
                "glyph": "M3",
                "stats": {
                    "damage": 10,
                    "projectiles": 3,
                    "spread_deg": 8.0,
                    "fire_rate_mult": 0.9,
                },
                "style": {"projectile_color": (255, 210, 140)},
            },
        },
    },
    "bomb": {
        "id": "bomb",
        "name": "Bomba",
        "glyph": "B",
        "desc": "Explosao rapida",
        "levels": {
            1: {
                "name": "Bomba I",
                "glyph": "B1",
                "stats": {"damage": 28, "radius": 140},
                "style": {"explosion_color": (255, 210, 140)},
            },
            2: {
                "name": "Bomba II",
                "glyph": "B2",
                "stats": {"damage": 34, "radius": 150},
                "style": {"explosion_color": (255, 190, 120)},
            },
            3: {
                "name": "Bomba III",
                "glyph": "B3",
                "stats": {"damage": 42, "radius": 165},
                "style": {"explosion_color": (255, 170, 110)},
            },
        },
    },
    "nuke": {
        "id": "nuke",
        "name": "Nuke",
        "glyph": "N",
        "desc": "Explosao pesada",
        "levels": {
            1: {
                "name": "Nuke",
                "glyph": "N1",
                "stats": {"damage": 120, "radius": 220, "arc_count": 0},
                "style": {"explosion_color": (255, 220, 180)},
            },
            2: {
                "name": "Nuke Arc",
                "glyph": "N2",
                "stats": {
                    "damage": 130,
                    "radius": 240,
                    "arc_count": 3,
                    "arc_damage": 30,
                    "arc_range": 260,
                },
                "style": {
                    "explosion_color": (255, 210, 160),
                    "arc_color": (170, 210, 255),
                },
            },
            3: {
                "name": "Nuke Tempestade",
                "glyph": "N3",
                "stats": {
                    "damage": 150,
                    "radius": 260,
                    "arc_count": 6,
                    "arc_damage": 34,
                    "arc_range": 300,
                },
                "style": {
                    "explosion_color": (255, 200, 140),
                    "arc_color": (200, 160, 255),
                },
            },
        },
    },
}

DEFENSIVE_UNITS = {
    "shield": {
        "id": "shield",
        "name": "Escudo",
        "glyph": "S",
        "desc": "Protecao",
        "levels": {
            1: {
                "name": "Escudo I",
                "glyph": "S1",
                "stats": {"shield_per_slot": 60, "layers": 1, "regen_between": 80.0},
                "style": {"ring_color": (200, 220, 255)},
            },
            2: {
                "name": "Escudo II",
                "glyph": "S2",
                "stats": {"shield_per_slot": 80, "layers": 2, "regen_between": 110.0},
                "style": {"ring_color": (150, 210, 255)},
            },
            3: {
                "name": "Escudo III",
                "glyph": "S3",
                "stats": {"shield_per_slot": 100, "layers": 3, "regen_between": 140.0},
                "style": {"ring_color": (130, 190, 255)},
            },
        },
    },
    "mines": {
        "id": "mines",
        "name": "Minas",
        "glyph": "I",
        "desc": "Minas de contato",
        "levels": {
            1: {
                "name": "Mina Impacto",
                "glyph": "I1",
                "stats": {"damage": 40, "radius": 90},
                "style": {"color": (230, 200, 80)},
            },
            2: {
                "name": "Mina Dispersao",
                "glyph": "I2",
                "stats": {
                    "damage": 55,
                    "radius": 90,
                    "shard_damage": 18,
                    "shard_radius": 55,
                },
                "style": {"color": (220, 170, 80)},
            },
            3: {
                "name": "Mina Sismica",
                "glyph": "I3",
                "stats": {"damage": 70, "radius": 110},
                "style": {"color": (230, 150, 80)},
            },
        },
    },
    "chain_reaction": {
        "id": "chain_reaction",
        "name": "Reacao",
        "glyph": "C",
        "desc": "Explosao em cadeia",
        "levels": {
            1: {"name": "Reacao I", "glyph": "C1", "stats": {}, "style": {}},
            2: {"name": "Reacao II", "glyph": "C2", "stats": {}, "style": {}},
            3: {"name": "Reacao III", "glyph": "C3", "stats": {}, "style": {}},
        },
    },
}

PASSIVE_UNITS = {
    "radar": {
        "id": "radar",
        "name": "Radar",
        "glyph": "R",
        "desc": "Deteccao",
        "levels": {
            1: {"name": "Radar I", "glyph": "R1", "stats": {}, "style": {}},
            2: {"name": "Radar II", "glyph": "R2", "stats": {}, "style": {}},
            3: {"name": "Radar III", "glyph": "R3", "stats": {}, "style": {}},
        },
    },
    "revitalization": {
        "id": "revitalization",
        "name": "Revitalizacao",
        "glyph": "V",
        "desc": "Regeneracao lenta",
        "levels": {
            1: {"name": "Revitalizacao I", "glyph": "V1", "stats": {"regen": 4.0}},
            2: {"name": "Revitalizacao II", "glyph": "V2", "stats": {"regen": 6.0}},
            3: {"name": "Revitalizacao III", "glyph": "V3", "stats": {"regen": 8.0}},
        },
    },
}
