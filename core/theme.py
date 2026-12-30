import pygame

FONT_SMALL: pygame.font.Font | None = None
FONT_MED: pygame.font.Font | None = None
FONT_BIG: pygame.font.Font | None = None

UI_COLORS = {
    "bg": (12, 12, 16),
    "panel": (0, 0, 0),
    "panel_alpha": 185,
    "text": (235, 235, 235),
    "accent": (120, 170, 255),
    "danger": (255, 120, 120),
    "success": (120, 240, 140),
    "muted": (160, 165, 175),
    "border": (30, 30, 40),
    "button_idle": (70, 80, 95),
    "button_hover": (95, 110, 130),
    "button_disabled": (50, 55, 65),
}

UI_PADDING = {
    "panel": 16,
    "small": 8,
    "button": 12,
}

UI_SIZES = {
    "button_h": 40,
    "button_w": 220,
    "panel_radius": 8,
}


def init_fonts() -> None:
    global FONT_SMALL, FONT_MED, FONT_BIG
    if FONT_SMALL is None:
        FONT_SMALL = pygame.font.SysFont("arial", 16)
    if FONT_MED is None:
        FONT_MED = pygame.font.SysFont("arial", 20)
    if FONT_BIG is None:
        FONT_BIG = pygame.font.SysFont("arial", 32)
