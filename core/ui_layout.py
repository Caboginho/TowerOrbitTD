import pygame


def get_hud_rect(width: int, height: int) -> pygame.Rect:
    return pygame.Rect(12, 12, 260, 200)


def get_side_guide_rect(width: int, height: int) -> pygame.Rect:
    panel_w = 300
    return pygame.Rect(width - panel_w - 12, 12, panel_w, 130)


def get_center_panel_rect(
    width: int, height: int, panel_width: int = 520, panel_height: int = 420
) -> pygame.Rect:
    x = width // 2 - panel_width // 2
    y = height // 2 - panel_height // 2
    return pygame.Rect(x, y, panel_width, panel_height)
