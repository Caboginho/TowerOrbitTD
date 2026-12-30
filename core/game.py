import math
import random

import pygame

from entities.boss import Boss
from entities.boss_bomb import BossBomb
from entities.enemy import Enemy
from entities.effect import ExplosionEffect, LaserBeamEffect
from entities.floating_text import FloatingText
from entities.projectile import Projectile
from entities.planet import Planet
from settings import (
    BLACK,
    BLUE,
    COLOR_DAMAGE_ENEMY,
    COLOR_DAMAGE_PLANET,
    COLOR_HEAL,
    COLOR_SHIELD_ABSORB,
    FPS,
    GRAY,
    GREEN,
    HEIGHT,
    RED,
    TITLE,
    WIDTH,
    WHITE,
)
from core import theme
from core.input import InputState
from core.scene import Scene
from core.ui import HUD
from core.ui_components import Button, Panel, ProgressBar
from core.ui_layout import get_center_panel_rect, get_hud_rect, get_side_guide_rect
from core.ui_toast import ToastManager
from systems.combat_system import CombatSystem
from systems.config_system import load_config, save_config
from systems.drop_system import DropSystem
from systems.difficulty_system import DifficultySystem
from systems.mine_system import MineSystem
from systems.particle_system import ParticleSystem
from systems.score_system import get_top_scores, save_score
from systems.save_system import has_save, load_game, save_game
from systems.slot_system import SlotSystem
from systems.turret_system import TurretSystem
from systems.unlock_system import UnlockSystem
from systems.wave_system import WaveSystem
from content.definitions import DEFENSIVE_UNITS, OFFENSIVE_UNITS, PASSIVE_UNITS


def _wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    """Quebra texto simples por largura maxima."""
    if max_width <= 0:
        return [text]
    words = text.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        test = word if not current else f"{current} {word}"
        if font.size(test)[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _wrap_lines(lines: list[str], font: pygame.font.Font, max_width: int) -> list[str]:
    wrapped: list[str] = []
    for line in lines:
        wrapped.extend(_wrap_text(line, font, max_width))
    return wrapped


class MainMenuScene(Scene):
    """Cena de menu principal."""

    def __init__(self, game):
        super().__init__(game)
        self.options = ["Jogar", "Continuar", "Guia", "Scores", "Sair"]
        self.selected_index = 0
        theme.init_fonts()
        self.title_font = theme.FONT_BIG
        self.option_font = theme.FONT_MED
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=185)
        self.buttons: list[Button] = []
        self.menu_enemies: list[dict] = []
        self._init_background_enemies()
        self._refresh_continue_state()
        self._rebuild_layout()

    def _init_background_enemies(self) -> None:
        self.menu_enemies = []
        for _ in range(12):
            pos = pygame.Vector2(
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT),
            )
            angle = random.uniform(0, 6.283)
            speed = random.uniform(10, 30)
            vel = pygame.Vector2(math.cos(angle), math.sin(angle)) * speed
            self.menu_enemies.append(
                {
                    "pos": pos,
                    "vel": vel,
                    "radius": random.randint(6, 12),
                }
            )

    def on_enter(self) -> None:
        self._refresh_continue_state()
        self._rebuild_layout()

    def on_resolution_change(self, width: int, height: int) -> None:
        self._refresh_continue_state()
        self._rebuild_layout()

    def _rebuild_layout(self) -> None:
        padding = theme.UI_PADDING["panel"]
        title_w, title_h = self.title_font.size("TOWER ORBIT TD")
        max_option_w = max(self.option_font.size(opt)[0] for opt in self.options)
        btn_w = max(theme.UI_SIZES["button_w"], max_option_w + theme.UI_PADDING["button"] * 2)
        btn_h = theme.UI_SIZES["button_h"]
        gap = max(10, int(btn_h * 0.35))

        panel_w = max(title_w, btn_w) + padding * 2
        panel_w = min(panel_w, WIDTH - 80)
        panel_w = max(320, int(panel_w))

        base_h = title_h + padding * 3 + len(self.options) * btn_h
        panel_h = base_h + gap * max(0, len(self.options) - 1)
        max_panel_h = HEIGHT - 120
        if panel_h > max_panel_h and len(self.options) > 1:
            available = max_panel_h - base_h
            gap = max(6, int(available / (len(self.options) - 1)))
            panel_h = base_h + gap * (len(self.options) - 1)
        panel_h = min(max_panel_h, int(panel_h))

        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, panel_w, panel_h)
        start_y = self.panel.rect.y + padding + title_h + padding
        x = self.panel.rect.centerx - btn_w // 2

        self.buttons = []
        for idx, text in enumerate(self.options):
            rect = pygame.Rect(x, start_y + idx * (btn_h + gap), btn_w, btn_h)
            self.buttons.append(Button(rect, text, lambda i=idx: self._activate_option(i)))
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        for idx, button in enumerate(self.buttons):
            if button.text == "Continuar":
                button.enabled = self.continue_enabled
            if idx == self.selected_index:
                button.color_idle = theme.UI_COLORS["accent"]
                button.color_hover = theme.UI_COLORS["accent"]
                button.border_color = (200, 220, 255)
            else:
                button.color_idle = theme.UI_COLORS["button_idle"]
                button.color_hover = theme.UI_COLORS["button_hover"]
                button.border_color = theme.UI_COLORS["border"]

    def _refresh_continue_state(self) -> None:
        self.continue_enabled = has_save()

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.running = False
                return
            if event.key == pygame.K_UP:
                self.selected_index = (self.selected_index - 1) % len(self.options)
                return
            if event.key == pygame.K_DOWN:
                self.selected_index = (self.selected_index + 1) % len(self.options)
                return
            if event.key == pygame.K_RETURN:
                self._activate_option(self.selected_index)
                return

        if event.type == pygame.MOUSEMOTION:
            for idx, button in enumerate(self.buttons):
                button.handle_event(event)
                if button.hovered:
                    self.selected_index = idx
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                button.handle_event(event)

    def _activate_option(self, index: int) -> None:
        if index == 0:
            self.game.start_game()
        elif index == 1:
            if not self.continue_enabled:
                return
            state = load_game()
            if not state:
                return
            self.game.start_game_from_state(state)
        elif index == 2:
            self.game.switch_scene("GuideScene")
        elif index == 3:
            self.game.switch_scene("ScoreScene")
        elif index == 4:
            self.game.running = False

    def update(self, dt: float) -> None:
        for enemy in self.menu_enemies:
            enemy["pos"] += enemy["vel"] * dt
            if enemy["pos"].x < -40:
                enemy["pos"].x = WIDTH + 40
            elif enemy["pos"].x > WIDTH + 40:
                enemy["pos"].x = -40
            if enemy["pos"].y < -40:
                enemy["pos"].y = HEIGHT + 40
            elif enemy["pos"].y > HEIGHT + 40:
                enemy["pos"].y = -40

    def draw(self, surface) -> None:
        surface.fill(theme.UI_COLORS["bg"])

        # Planeta ao centro
        center = (WIDTH // 2, HEIGHT // 2 - 140)
        pygame.draw.circle(surface, BLUE, center, 60)
        pygame.draw.circle(surface, GRAY, center, 60, 4)

        # Inimigos decorativos
        for enemy in self.menu_enemies:
            pos = enemy["pos"]
            pygame.draw.circle(
                surface,
                RED,
                (int(pos.x), int(pos.y)),
                int(enemy["radius"]),
            )

        self.panel.draw(surface)

        padding = theme.UI_PADDING["panel"]
        title = self.title_font.render("TOWER ORBIT TD", True, theme.UI_COLORS["text"])
        title_rect = title.get_rect(
            center=(self.panel.rect.centerx, self.panel.rect.y + padding + title.get_height() // 2)
        )
        surface.blit(title, title_rect)

        self._sync_buttons()
        for button in self.buttons:
            button.draw(surface)


class GuideScene(Scene):
    """Cena simples de guia."""

    def __init__(self, game):
        super().__init__(game)
        theme.init_fonts()
        self.font = theme.FONT_MED
        self.title_font = theme.FONT_BIG
        self.small_font = theme.FONT_SMALL
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=170)
        self.page_index = 0
        self.pages = [
            {
                "title": "CONTROLES",
                "lines": [
                    "- Mouse: apontar e clicar nos slots",
                    "- Teclado: escolha da unidade apos clicar no slot",
                    "- Q/W/E/R: unidades ofensivas",
                    "- A/S/D: defensivas | Z/X: passivas",
                    "- SPACE: Bomba (se cooldown pronto)",
                    "- Equip pause: clique slot -> escolha tecla -> volta",
                ],
            },
            {
                "title": "SLOTS E UNIDADES",
                "lines": [
                    "- Ofensivo: dano e controle (ex: Laser, Machinegun)",
                    "- Defensivo: protecao e armadilhas (ex: Shield, Mines)",
                    "- Passivo: bonus continuo (ex: Revitalization)",
                    "- Slots equipados disparam/ativam automaticamente",
                ],
            },
            {
                "title": "WAVES E BOSS",
                "lines": [
                    "- Waves ficam mais dificeis com o tempo",
                    "- Ao final da wave: aparece o boss",
                    "- Derrotar o boss libera recompensa",
                    "- Fase de upgrade: 30s antes da proxima wave",
                ],
            },
            {
                "title": "DICAS",
                "lines": [
                    "- Misture laser + minas para controle de grupos",
                    "- Priorize inimigos perigosos (shooter/healer)",
                    "- Use a bomba para limpar elites",
                    "- Ajuste builds conforme o pattern da wave",
                ],
            },
        ]
        self.buttons: list[Button] = []
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=160)
        self._wrapped_lines: list[str] = []
        self._line_font = self.font
        self._rebuild_layout()

    def on_resolution_change(self, width: int, height: int) -> None:
        self._rebuild_layout()

    def _rebuild_layout(self) -> None:
        padding = theme.UI_PADDING["panel"]
        page = self.pages[self.page_index]
        title_w = self.title_font.size(page["title"])[0]
        max_line_w = max(self.font.size(line)[0] for line in page["lines"])
        max_panel_w = min(WIDTH - 120, 920)
        panel_w = max(520, title_w, max_line_w) + padding * 2
        panel_w = min(max_panel_w, panel_w)

        inner_w = int(panel_w - padding * 2)
        line_font = self.font
        wrapped = _wrap_lines(page["lines"], line_font, inner_w)
        line_h = line_font.get_linesize()
        line_gap = 6
        lines_h = len(wrapped) * line_h + max(0, len(wrapped) - 1) * line_gap
        title_h = self.title_font.get_linesize()
        page_info_h = self.small_font.get_linesize()
        btn_h = theme.UI_SIZES["button_h"]
        button_gap = theme.UI_PADDING["small"]
        required_h = (
            padding * 3
            + title_h
            + lines_h
            + page_info_h
            + btn_h
            + button_gap * 2
        )
        max_panel_h = HEIGHT - 140
        if required_h > max_panel_h:
            line_font = self.small_font
            wrapped = _wrap_lines(page["lines"], line_font, inner_w)
            line_h = line_font.get_linesize()
            lines_h = len(wrapped) * line_h + max(0, len(wrapped) - 1) * line_gap
            required_h = (
                padding * 3
                + title_h
                + lines_h
                + page_info_h
                + btn_h
                + button_gap * 2
            )

        panel_h = min(max_panel_h, int(required_h))
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, int(panel_w), panel_h)
        self._wrapped_lines = wrapped
        self._line_font = line_font
        self._build_buttons()

    def _build_buttons(self) -> None:
        padding = theme.UI_PADDING["panel"]
        inner_w = self.panel.rect.width - padding * 2
        btn_h = theme.UI_SIZES["button_h"]
        gap = theme.UI_PADDING["small"]
        max_btn_text = max(
            self.font.size("Voltar")[0],
            self.font.size("Proximo")[0],
            self.font.size("Menu")[0],
        )
        btn_w = max(140, max_btn_text + theme.UI_PADDING["button"] * 2)
        total_w = btn_w * 3 + gap * 2
        if total_w > inner_w:
            btn_w = max(90, int((inner_w - gap * 2) / 3))
            total_w = btn_w * 3 + gap * 2
        start_x = self.panel.rect.centerx - total_w // 2
        y = self.panel.rect.bottom - padding - btn_h
        self.buttons = [
            Button(
                pygame.Rect(start_x, y, btn_w, btn_h),
                "Voltar",
                self._prev_page,
            ),
            Button(
                pygame.Rect(start_x + btn_w + gap, y, btn_w, btn_h),
                "Proximo",
                self._next_page,
            ),
            Button(
                pygame.Rect(start_x + (btn_w + gap) * 2, y, btn_w, btn_h),
                "Menu",
                self._back_to_menu,
            ),
        ]
        self._refresh_buttons()

    def _refresh_buttons(self) -> None:
        self.buttons[0].enabled = self.page_index > 0
        self.buttons[1].enabled = self.page_index < len(self.pages) - 1

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.switch_scene("MainMenuScene")
                return
            if event.key == pygame.K_LEFT:
                self._prev_page()
                return
            if event.key == pygame.K_RIGHT:
                self._next_page()
                return
            if event.key == pygame.K_RETURN:
                if self.page_index < len(self.pages) - 1:
                    self._next_page()
                else:
                    self._back_to_menu()
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                button.handle_event(event)
        if event.type == pygame.MOUSEMOTION:
            for button in self.buttons:
                button.handle_event(event)

    def _next_page(self) -> None:
        if self.page_index < len(self.pages) - 1:
            self.page_index += 1
            self._refresh_buttons()
            self._rebuild_layout()

    def _prev_page(self) -> None:
        if self.page_index > 0:
            self.page_index -= 1
            self._refresh_buttons()
            self._rebuild_layout()

    def _back_to_menu(self) -> None:
        self.game.switch_scene("MainMenuScene")

    def draw(self, surface) -> None:
        surface.fill(theme.UI_COLORS["bg"])
        self.panel.draw(surface)

        page = self.pages[self.page_index]
        padding = theme.UI_PADDING["panel"]
        title = self.title_font.render(page["title"], True, theme.UI_COLORS["text"])
        title_rect = title.get_rect(
            center=(self.panel.rect.centerx, self.panel.rect.y + padding + title.get_height() // 2)
        )
        surface.blit(title, title_rect)

        y = title_rect.bottom + padding
        x = self.panel.rect.x + padding
        line_gap = 6
        for line in self._wrapped_lines:
            label = self._line_font.render(line, True, theme.UI_COLORS["text"])
            surface.blit(label, (x, y))
            y += self._line_font.get_linesize() + line_gap

        page_info = self.small_font.render(
            f"Pagina {self.page_index + 1}/{len(self.pages)}",
            True,
            theme.UI_COLORS["muted"],
        )
        info_y = self.panel.rect.bottom - padding - theme.UI_SIZES["button_h"] - page_info.get_height() - 6
        surface.blit(
            page_info,
            page_info.get_rect(center=(self.panel.rect.centerx, info_y)),
        )

        for button in self.buttons:
            button.draw(surface)


class ScoreScene(Scene):
    """Cena simples de scores."""

    def __init__(self, game):
        super().__init__(game)
        theme.init_fonts()
        self.font = theme.FONT_MED
        self.title_font = theme.FONT_BIG
        self.small_font = theme.FONT_SMALL

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                self.game.switch_scene("MainMenuScene")
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.game.switch_scene("MainMenuScene")

    def on_resolution_change(self, width: int, height: int) -> None:
        return

    def draw(self, surface) -> None:
        surface.fill(theme.UI_COLORS["bg"])
        scores = get_top_scores(10)
        padding = theme.UI_PADDING["panel"]
        title = self.title_font.render("SCORES", True, theme.UI_COLORS["text"])

        lines: list[str] = []
        if not scores:
            lines.append("Sem scores ainda.")
        else:
            for idx, entry in enumerate(scores, start=1):
                diff = self._format_difficulty(entry.get("difficulty", "normal"))
                lines.append(
                    "#{0}  {1}  Score {2}  Wave {3}  {4}".format(
                        idx,
                        entry.get("name", "Player"),
                        entry.get("score", 0),
                        entry.get("wave", 0),
                        diff,
                    )
                )
                ts = entry.get("timestamp", "")
                if ts:
                    lines.append(ts)

        max_line_w = max([self.small_font.size(line)[0] for line in lines] + [title.get_width()])
        max_panel_w = min(WIDTH - 120, 920)
        panel_w = min(max_panel_w, max(520, max_line_w + padding * 2))
        inner_w = int(panel_w - padding * 2)
        wrapped_lines = _wrap_lines(lines, self.small_font, inner_w)

        line_h = self.small_font.get_linesize()
        line_gap = 4
        lines_h = len(wrapped_lines) * line_h + max(0, len(wrapped_lines) - 1) * line_gap
        hint = self.font.render("ESC ou ENTER para voltar.", True, theme.UI_COLORS["text"])
        required_h = padding * 3 + title.get_height() + lines_h + hint.get_height()
        max_panel_h = HEIGHT - 140
        if required_h > max_panel_h:
            line_gap = 2
            lines_h = len(wrapped_lines) * line_h + max(0, len(wrapped_lines) - 1) * line_gap
            required_h = padding * 3 + title.get_height() + lines_h + hint.get_height()
        if required_h > max_panel_h and wrapped_lines:
            available = max_panel_h - padding * 3 - title.get_height() - hint.get_height()
            max_lines = max(1, int(available / (line_h + line_gap)))
            wrapped_lines = wrapped_lines[:max_lines]
            lines_h = len(wrapped_lines) * line_h + max(0, len(wrapped_lines) - 1) * line_gap
            required_h = padding * 3 + title.get_height() + lines_h + hint.get_height()
        panel_h = min(max_panel_h, int(required_h))
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, int(panel_w), panel_h)

        self.panel.draw(surface)
        title_rect = title.get_rect(
            center=(self.panel.rect.centerx, self.panel.rect.y + padding + title.get_height() // 2)
        )
        surface.blit(title, title_rect)

        y = title_rect.bottom + padding
        x = self.panel.rect.x + padding
        for line in wrapped_lines:
            label = self.small_font.render(line, True, theme.UI_COLORS["text"])
            surface.blit(label, (x, y))
            y += line_h + line_gap

        hint_rect = hint.get_rect(
            center=(self.panel.rect.centerx, self.panel.rect.bottom - padding - hint.get_height() // 2)
        )
        surface.blit(hint, hint_rect)

    def _format_difficulty(self, diff: str) -> str:
        mapping = {
            "easy": "Facil",
            "normal": "Normal",
            "hard": "Dificil",
            "insane": "Insano",
        }
        return mapping.get(str(diff).lower(), "Normal")


class NickScene(Scene):
    """Cena para registro de nick."""

    def __init__(self, game):
        super().__init__(game)
        theme.init_fonts()
        self.font = theme.FONT_MED
        self.title_font = theme.FONT_BIG
        self.small_font = theme.FONT_SMALL
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=185)
        self.name = ""
        self.error_text = ""
        self.error_timer = 0.0
        self.field_rect = pygame.Rect(0, 0, 10, 10)
        self._hint_center_y = 0
        self._diff_title_center_y = 0
        self.difficulty_options = [
            ("easy", "Facil"),
            ("normal", "Normal"),
            ("hard", "Dificil"),
            ("insane", "Insano"),
        ]
        self.difficulty_id = "normal"
        self.difficulty_buttons: list[Button] = []

        self.confirm_button = Button(pygame.Rect(0, 0, 10, 10), "Confirmar", self._confirm)
        self.back_button = Button(pygame.Rect(0, 0, 10, 10), "Voltar", self._back)
        self._diff_layout = {
            "per_row": 4,
            "btn_w": 96,
            "btn_h": 30,
            "gap": 10,
            "y": 0,
            "start_x": 0,
        }
        self._rebuild_layout()

    def on_resolution_change(self, width: int, height: int) -> None:
        self._rebuild_layout()

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._back()
                return
            if event.key == pygame.K_RETURN:
                self._confirm()
                return
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                index = event.key - pygame.K_1
                if 0 <= index < len(self.difficulty_options):
                    self._select_difficulty(self.difficulty_options[index][0])
                return
            if event.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
                return
            if event.unicode:
                char = event.unicode
                if char.isalnum() or char in ("_", " "):
                    if len(self.name) < 16:
                        self.name += char
        if event.type == pygame.MOUSEMOTION:
            self.confirm_button.handle_event(event)
            self.back_button.handle_event(event)
            for button in self.difficulty_buttons:
                button.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.confirm_button.handle_event(event)
            self.back_button.handle_event(event)
            for button in self.difficulty_buttons:
                button.handle_event(event)

    def update(self, dt: float) -> None:
        if self.error_timer > 0:
            self.error_timer = max(0.0, self.error_timer - dt)

    def _confirm(self) -> None:
        trimmed = self.name.strip()
        if len(trimmed) < 3:
            self.error_text = "Nick precisa ter 3 a 16 caracteres."
            self.error_timer = 1.6
            return
        self.game.player_name = trimmed
        self.game.difficulty_id = self.difficulty_id
        self.game.start_game(force=True)

    def _back(self) -> None:
        self.game.switch_scene("MainMenuScene")

    def draw(self, surface) -> None:
        surface.fill(theme.UI_COLORS["bg"])
        self.panel.draw(surface)

        title = self.title_font.render("ESCOLHA SEU NICK", True, theme.UI_COLORS["text"])
        title_rect = title.get_rect(
            center=(self.panel.rect.centerx, self.panel.rect.y + theme.UI_PADDING["panel"] + title.get_height() // 2)
        )
        surface.blit(title, title_rect)

        pygame.draw.rect(surface, (30, 30, 35), self.field_rect, border_radius=6)
        pygame.draw.rect(surface, theme.UI_COLORS["border"], self.field_rect, 2, border_radius=6)

        text = self.font.render(self.name, True, theme.UI_COLORS["text"])
        surface.blit(text, (self.field_rect.x + 10, self.field_rect.y + 8))

        hint = self.small_font.render(
            "3 a 16 chars: letras, numeros, _ e espaco",
            True,
            theme.UI_COLORS["muted"],
        )
        hint_rect = hint.get_rect(
            center=(self.panel.rect.centerx, self._hint_center_y)
        )
        surface.blit(hint, hint_rect)

        diff_title = self.small_font.render("Dificuldade:", True, theme.UI_COLORS["text"])
        diff_title_rect = diff_title.get_rect(
            center=(self.panel.rect.centerx, self._diff_title_center_y)
        )
        surface.blit(diff_title, diff_title_rect)
        for button in self.difficulty_buttons:
            button.draw(surface)

        if self.error_timer > 0 and self.error_text:
            err = self.small_font.render(self.error_text, True, theme.UI_COLORS["danger"])
            surface.blit(
                err, err.get_rect(center=(self.panel.rect.centerx, self.field_rect.bottom + 2))
            )

        self.confirm_button.draw(surface)
        self.back_button.draw(surface)

    def _build_difficulty_buttons(self) -> None:
        btn_w = self._diff_layout["btn_w"]
        btn_h = self._diff_layout["btn_h"]
        gap = self._diff_layout["gap"]
        per_row = self._diff_layout["per_row"]
        start_x = self._diff_layout["start_x"]
        y = self._diff_layout["y"]
        self.difficulty_buttons = []
        for idx, (diff_id, label) in enumerate(self.difficulty_options):
            row = idx // per_row
            col = idx % per_row
            rect = pygame.Rect(start_x + col * (btn_w + gap), y + row * (btn_h + gap), btn_w, btn_h)
            button = Button(rect, label, lambda d=diff_id: self._select_difficulty(d))
            button._difficulty_id = diff_id
            self.difficulty_buttons.append(button)
        self._refresh_difficulty_buttons()

    def _rebuild_layout(self) -> None:
        padding = theme.UI_PADDING["panel"]
        max_panel_w = WIDTH - 120
        title_w = self.title_font.size("ESCOLHA SEU NICK")[0]
        hint_w = self.small_font.size("3 a 16 chars: letras, numeros, _ e espaco")[0]
        panel_w = max(420, title_w + padding * 2, hint_w + padding * 2, 360 + padding * 2)
        panel_w = min(max_panel_w, panel_w)
        inner_w = panel_w - padding * 2

        field_w = min(420, inner_w)
        field_w = max(260, field_w)
        field_h = 40

        title_h = self.title_font.get_linesize()
        hint_h = self.small_font.get_linesize()
        diff_title_h = self.small_font.get_linesize()
        btn_h = theme.UI_SIZES["button_h"]
        btn_gap = theme.UI_PADDING["small"]

        diff_gap = 10
        diff_btn_h = 30
        diff_btn_w = int((inner_w - diff_gap * 3) / 4)
        if diff_btn_w < 80:
            diff_per_row = 2
            diff_btn_w = int((inner_w - diff_gap) / 2)
        else:
            diff_per_row = 4
        diff_btn_w = max(70, diff_btn_w)
        diff_rows = max(1, math.ceil(len(self.difficulty_options) / diff_per_row))
        diff_block_h = diff_btn_h * diff_rows + diff_gap * max(0, diff_rows - 1)

        panel_h = (
            padding * 3
            + title_h
            + field_h
            + hint_h
            + diff_title_h
            + diff_block_h
            + btn_h
            + btn_gap * 3
        )
        panel_h = min(HEIGHT - 140, int(panel_h))
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, int(panel_w), panel_h)

        self.field_rect = pygame.Rect(
            self.panel.rect.centerx - field_w // 2,
            self.panel.rect.y + padding + title_h + padding,
            field_w,
            field_h,
        )

        self._hint_center_y = self.field_rect.bottom + 12
        self._diff_title_center_y = self._hint_center_y + hint_h + 10
        diff_title_top = self._diff_title_center_y - diff_title_h // 2
        diff_y = diff_title_top + diff_title_h + 8
        row_w = diff_per_row * diff_btn_w + (diff_per_row - 1) * diff_gap
        start_x = self.panel.rect.centerx - row_w // 2

        self._diff_layout = {
            "per_row": diff_per_row,
            "btn_w": diff_btn_w,
            "btn_h": diff_btn_h,
            "gap": diff_gap,
            "y": diff_y,
            "start_x": start_x,
        }

        btn_w = max(
            140, self.font.size("Confirmar")[0] + theme.UI_PADDING["button"] * 2
        )
        btn_w = min(btn_w, int((inner_w - 20) / 2))
        btn_y = self.panel.rect.bottom - padding - btn_h
        total_w = btn_w * 2 + 20
        start_x = self.panel.rect.centerx - total_w // 2

        self.confirm_button.rect = pygame.Rect(start_x, btn_y, btn_w, btn_h)
        self.back_button.rect = pygame.Rect(start_x + btn_w + 20, btn_y, btn_w, btn_h)

        self._build_difficulty_buttons()

    def _select_difficulty(self, diff_id: str) -> None:
        self.difficulty_id = diff_id
        self._refresh_difficulty_buttons()

    def _refresh_difficulty_buttons(self) -> None:
        for button in self.difficulty_buttons:
            selected = getattr(button, "_difficulty_id", "") == self.difficulty_id
            if selected:
                button.color_idle = theme.UI_COLORS["accent"]
                button.color_hover = (140, 185, 255)
                button.border_color = (200, 220, 255)
            else:
                button.color_idle = theme.UI_COLORS["button_idle"]
                button.color_hover = theme.UI_COLORS["button_hover"]
                button.border_color = theme.UI_COLORS["border"]


class BossRewardOverlay:
    """Overlay interativo para recompensa do chefao."""

    def __init__(self, scene) -> None:
        self.scene = scene
        self.active = False
        self.duration = 30.0
        self.timer = 0.0

        theme.init_fonts()
        self.title_font = theme.FONT_BIG
        self.text_font = theme.FONT_MED
        self.panel = Panel(
            get_center_panel_rect(WIDTH, HEIGHT, 560, 360),
            alpha=180,
        )
        self.progress = ProgressBar(
            pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 + 90, 400, 18),
            value=1.0,
        )
        self.buttons: list[Button] = []
        self.refresh_layout()

    def open(self) -> None:
        self.active = True
        self.timer = self.duration
        self._refresh_buttons()

    def close(self) -> None:
        self.active = False

    def _refresh_buttons(self) -> None:
        can_upgrade = self.scene.slot_upgrades < self.scene.SLOT_UPGRADES_MAX
        for button in self.buttons:
            button.enabled = can_upgrade

    def choose(self, kind: str) -> None:
        if not self.active:
            return
        self.scene.apply_reward(kind)
        self.close()

    def update(self, dt: float) -> None:
        if not self.active:
            return
        self.timer = max(0.0, self.timer - dt)
        self.progress.value = 0.0 if self.duration <= 0 else self.timer / self.duration
        if self.timer <= 0:
            self.scene.apply_reward("offensive")
            self.close()

    def handle_event(self, event) -> None:
        if not self.active:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                self.choose("offensive")
            elif event.key == pygame.K_2:
                self.choose("defensive")
            elif event.key == pygame.K_3:
                self.choose("passive")

        if event.type == pygame.MOUSEMOTION:
            for button in self.buttons:
                button.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                button.handle_event(event)

    def refresh_layout(self) -> None:
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, 560, 360)
        self.progress.rect = pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 + 90, 400, 18)

        btn_w = 170
        btn_h = 46
        self.buttons = [
            Button(
                pygame.Rect(WIDTH // 2 - 260, HEIGHT // 2 - 40, btn_w, btn_h),
                "1) Ofensivo",
                lambda: self.choose("offensive"),
            ),
            Button(
                pygame.Rect(WIDTH // 2 - 85, HEIGHT // 2 - 40, btn_w, btn_h),
                "2) Defensivo",
                lambda: self.choose("defensive"),
            ),
            Button(
                pygame.Rect(WIDTH // 2 + 90, HEIGHT // 2 - 40, btn_w, btn_h),
                "3) Passivo",
                lambda: self.choose("passive"),
            ),
        ]

    def draw(self, surface) -> None:
        if not self.active:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        surface.blit(overlay, (0, 0))

        self.panel.draw(surface)

        title = self.title_font.render("RECOMPENSA DO CHEFAO", True, theme.UI_COLORS["text"])
        surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120)))

        sub = self.text_font.render(
            "Escolha uma expansao de slot (tempo limitado)", True, theme.UI_COLORS["text"]
        )
        surface.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 80)))

        cap = self.scene.slot_capacity
        cap_text = self.text_font.render(
            f"Capacidade atual: OF {cap['offensive']} | DEF {cap['defensive']} | PASS {cap['passive']}",
            True,
            theme.UI_COLORS["text"],
        )
        surface.blit(cap_text, cap_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 60)))

        for button in self.buttons:
            button.draw(surface)

        self.progress.draw(surface)

        timer_text = self.text_font.render(f"{self.timer:0.0f}s", True, theme.UI_COLORS["text"])
        surface.blit(timer_text, timer_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 120)))


class UpgradeOverlay:
    """Overlay de upgrades entre waves."""

    def __init__(self, scene) -> None:
        self.scene = scene
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=225)
        self.title_font = theme.FONT_BIG
        self.text_font = theme.FONT_MED
        self.small_font = theme.FONT_SMALL
        self.progress = ProgressBar(pygame.Rect(0, 0, 10, 12), value=1.0)
        self.upgrade_buttons: list[Button] = []
        self.item_buttons: list[Button] = []
        self.start_button: Button | None = None
        self.section_rects: list[pygame.Rect] = []
        self.wallet_rects: list[pygame.Rect] = []
        self.refresh_layout()

    def _build_buttons(self) -> None:
        padding = 24
        gap = 20
        col_w = (self.panel.rect.width - padding * 2 - gap) // 2
        left_x = self.panel.rect.x + padding
        right_x = left_x + col_w + gap
        button_inset = 12
        btn_w = col_w - button_inset * 2
        btn_h = 44
        start_y = self.panel.rect.y + 238
        spacing = 54
        self.upgrade_buttons = [
            Button(
                pygame.Rect(left_x + button_inset, start_y, btn_w, btn_h),
                "Vida máxima +20 · 25 moedas",
                lambda: self._buy("max_hp"),
                font=self.small_font,
            ),
            Button(
                pygame.Rect(left_x + button_inset, start_y + spacing, btn_w, btn_h),
                "Defesa +1 · 20 moedas",
                lambda: self._buy("defense"),
                font=self.small_font,
            ),
            Button(
                pygame.Rect(left_x + button_inset, start_y + spacing * 2, btn_w, btn_h),
                "Dano dos projéteis +2 · 30 moedas",
                lambda: self._buy("damage"),
                font=self.small_font,
            ),
            Button(
                pygame.Rect(left_x + button_inset, start_y + spacing * 3, btn_w, btn_h),
                "Recarga da metralhadora −0,02 s · 35 moedas",
                lambda: self._buy("cooldown"),
                font=self.small_font,
            ),
        ]
        item_h = btn_h
        item_spacing = spacing
        self.item_buttons = [
            Button(
                pygame.Rect(right_x + button_inset, start_y, btn_w, item_h),
                "Laser",
                lambda: self._buy_item("laser"),
                font=self.small_font,
            ),
            Button(
                pygame.Rect(right_x + button_inset, start_y + item_spacing, btn_w, item_h),
                "Metralhadora",
                lambda: self._buy_item("machinegun"),
                font=self.small_font,
            ),
            Button(
                pygame.Rect(right_x + button_inset, start_y + item_spacing * 2, btn_w, item_h),
                "Minas",
                lambda: self._buy_item("mines"),
                font=self.small_font,
            ),
            Button(
                pygame.Rect(right_x + button_inset, start_y + item_spacing * 3, btn_w, item_h),
                "Escudo",
                lambda: self._buy_item("shield"),
                font=self.small_font,
            ),
        ]
        self.start_button = Button(
            pygame.Rect(self.panel.rect.centerx - 170, self.panel.rect.y + 510, 340, 44),
            "Iniciar próxima onda  ·  ENTER",
            self._start_now,
            font=self.small_font,
        )

    def refresh_layout(self) -> None:
        panel_w = min(1120, WIDTH - 32)
        panel_h = min(620, HEIGHT - 24)
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, panel_w, panel_h)
        padding = 24
        progress_w = panel_w - padding * 2 - 24
        self.progress.rect = pygame.Rect(
            self.panel.rect.centerx - progress_w // 2,
            self.panel.rect.y + 74,
            progress_w,
            12,
        )
        wallet_w = min(260, (panel_w - padding * 2 - 20) // 2)
        wallet_gap = 16
        wallet_total = wallet_w * 2 + wallet_gap
        wallet_x = self.panel.rect.centerx - wallet_total // 2
        wallet_y = self.panel.rect.y + 118
        self.wallet_rects = [
            pygame.Rect(wallet_x, wallet_y, wallet_w, 42),
            pygame.Rect(wallet_x + wallet_w + wallet_gap, wallet_y, wallet_w, 42),
        ]
        col_w = (panel_w - padding * 2 - 20) // 2
        left_x = self.panel.rect.x + padding
        right_x = left_x + col_w + 20
        section_y = self.panel.rect.y + 166
        section_h = 300
        self.section_rects = [
            pygame.Rect(left_x, section_y, col_w, section_h),
            pygame.Rect(right_x, section_y, col_w, section_h),
        ]
        self._build_buttons()

    def _buy(self, key: str) -> None:
        self.scene.buy_upgrade(key)

    def _buy_item(self, key: str) -> None:
        self.scene.upgrade_item(key)

    def _start_now(self) -> None:
        self.scene.start_wave_now()

    def update(self, dt: float) -> None:
        return None

    def handle_event(self, event) -> None:
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for button in self.upgrade_buttons:
                button.handle_event(event)
            for button in self.item_buttons:
                button.handle_event(event)
            if self.start_button:
                self.start_button.handle_event(event)

    def draw(self, surface) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((5, 8, 14, 165))
        surface.blit(overlay, (0, 0))
        self.panel.draw(surface)

        timer = self.scene.between_waves_timer
        duration = max(1.0, self.scene.between_waves_duration)
        self.progress.value = max(0.0, min(1.0, timer / duration))

        title = self.title_font.render("DISTRIBUIÇÃO DE RECURSOS", True, theme.UI_COLORS["text"])
        surface.blit(
            title,
            title.get_rect(center=(self.panel.rect.centerx, self.panel.rect.y + 36)),
        )

        self.progress.draw(surface)
        timer_text = self.small_font.render(
            f"Próxima onda em {timer:0.0f}s", True, theme.UI_COLORS["muted"]
        )
        surface.blit(
            timer_text,
            timer_text.get_rect(center=(self.panel.rect.centerx, self.panel.rect.y + 101)),
        )

        wallet_labels = [
            (f"MOEDAS   {self.scene.coins}", (244, 204, 105)),
            (f"SUCATA   {self.scene.scrap}", (150, 196, 225)),
        ]
        for rect, (label, color) in zip(self.wallet_rects, wallet_labels):
            pygame.draw.rect(surface, (28, 34, 45), rect, border_radius=8)
            pygame.draw.rect(surface, color, rect, width=1, border_radius=8)
            balance = self.text_font.render(label, True, color)
            surface.blit(balance, balance.get_rect(center=rect.center))

        for index, rect in enumerate(self.section_rects):
            accent = (106, 160, 235) if index == 0 else (123, 190, 214)
            pygame.draw.rect(surface, (18, 23, 32), rect, border_radius=10)
            pygame.draw.rect(surface, (48, 59, 76), rect, width=1, border_radius=10)
            pygame.draw.line(surface, accent, (rect.x + 12, rect.y + 2), (rect.right - 12, rect.y + 2), 3)

        section_headers = [
            ("PLANETA", "Melhorias compradas com moedas"),
            ("SISTEMAS ORBITAIS", "Evolua armas e módulos com sucata"),
        ]
        for rect, (heading, description) in zip(self.section_rects, section_headers):
            heading_text = self.text_font.render(heading, True, theme.UI_COLORS["text"])
            surface.blit(heading_text, (rect.x + 14, rect.y + 14))
            description_text = self.small_font.render(description, True, theme.UI_COLORS["muted"])
            surface.blit(description_text, (rect.x + 14, rect.y + 42))

        labels = [
            ("max_hp", "Vida máxima +20"),
            ("defense", "Defesa +1"),
            ("damage", "Dano dos projéteis +2"),
            ("cooldown", "Recarga da metralhadora −0,02 s"),
        ]
        for idx, button in enumerate(self.upgrade_buttons):
            key, label = labels[idx]
            cost = self.scene.upgrade_costs[key]
            button.text = f"{label}  ·  {cost} moedas"
            button.enabled = self.scene.coins >= cost
            button.draw(surface)

        item_labels = [
            ("laser", "Laser"),
            ("machinegun", "Metralhadora"),
            ("mines", "Minas"),
            ("shield", "Escudo"),
        ]
        for idx, button in enumerate(self.item_buttons):
            key, label = item_labels[idx]
            level = self.scene.item_levels.get(key, 1)
            cost = self.scene.item_upgrade_cost(level)
            if level >= 3:
                button.text = f"{label}  ·  nível máximo"
                button.enabled = False
            else:
                button.text = f"{label}  ·  nível {level} → {level + 1}  ·  {cost} sucata"
                button.enabled = self.scene.scrap >= cost
            button.draw(surface)

        hint = self.small_font.render(
            "Escolha uma melhoria ou pressione Enter para começar antes do tempo acabar.",
            True,
            theme.UI_COLORS["muted"],
        )
        surface.blit(
            hint,
            hint.get_rect(center=(self.panel.rect.centerx, self.panel.rect.y + 482)),
        )
        if self.start_button:
            self.start_button.draw(surface)


class GameOverOverlay:
    """Overlay de fim de jogo com opcoes."""

    def __init__(self, scene) -> None:
        self.scene = scene
        self.active = False
        self.final_score = 0
        self.final_wave = 1

        self.title_font = theme.FONT_BIG
        self.text_font = theme.FONT_MED

        self.panel = Panel(
            get_center_panel_rect(WIDTH, HEIGHT, 520, 340),
            alpha=190,
        )
        self.buttons: list[Button] = []
        self.refresh_layout()

    def open(self, score: int, wave: int) -> None:
        self.active = True
        self.final_score = int(score)
        self.final_wave = int(wave)

    def close(self) -> None:
        self.active = False

    def _restart(self) -> None:
        self.scene.game.start_game()

    def _back_to_menu(self) -> None:
        self.scene.game.switch_scene("MainMenuScene")

    def handle_event(self, event) -> None:
        if not self.active:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back_to_menu()
            return
        if event.type == pygame.MOUSEMOTION:
            for button in self.buttons:
                button.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                button.handle_event(event)

    def refresh_layout(self) -> None:
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, 520, 340)
        btn_w = 200
        btn_h = 46
        self.buttons = [
            Button(
                pygame.Rect(WIDTH // 2 - btn_w - 20, HEIGHT // 2 + 40, btn_w, btn_h),
                "Jogar novamente",
                self._restart,
            ),
            Button(
                pygame.Rect(WIDTH // 2 + 20, HEIGHT // 2 + 40, btn_w, btn_h),
                "Menu",
                self._back_to_menu,
            ),
        ]

    def draw(self, surface) -> None:
        if not self.active:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        self.panel.draw(surface)

        title = self.title_font.render("GAME OVER", True, theme.UI_COLORS["text"])
        surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 90)))

        score_text = self.text_font.render(
            f"Score final: {self.final_score}", True, theme.UI_COLORS["text"]
        )
        surface.blit(score_text, score_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
        wave_text = self.text_font.render(
            f"Wave alcancada: {self.final_wave}", True, theme.UI_COLORS["text"]
        )
        surface.blit(wave_text, wave_text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        for button in self.buttons:
            button.draw(surface)


class Slider:
    """Slider simples (0..1) com arraste do mouse."""

    def __init__(self, rect: pygame.Rect, value: float = 1.0) -> None:
        self.rect = pygame.Rect(rect)
        self.value = float(value)
        self.dragging = False

    def handle_event(self, event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.dragging = True
                self._set_from_x(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_x(event.pos[0])

    def _set_from_x(self, x: int) -> None:
        if self.rect.width <= 0:
            self.value = 0.0
            return
        t = (x - self.rect.x) / float(self.rect.width)
        self.value = max(0.0, min(1.0, t))

    def draw(self, surface, font: pygame.font.Font, label: str) -> None:
        pygame.draw.rect(surface, (40, 45, 55), self.rect, border_radius=6)
        fill_w = int(self.rect.width * max(0.0, min(1.0, self.value)))
        if fill_w > 0:
            fill_rect = pygame.Rect(self.rect.x, self.rect.y, fill_w, self.rect.height)
            pygame.draw.rect(surface, theme.UI_COLORS["accent"], fill_rect, border_radius=6)
        pygame.draw.rect(surface, theme.UI_COLORS["border"], self.rect, 2, border_radius=6)

        knob_x = int(self.rect.x + self.value * self.rect.width)
        knob_y = self.rect.centery
        pygame.draw.circle(surface, theme.UI_COLORS["text"], (knob_x, knob_y), 7)
        pygame.draw.circle(surface, theme.UI_COLORS["border"], (knob_x, knob_y), 7, 2)

        percent = int(self.value * 100)
        text = f"{label}: {percent}%"
        label_surf = font.render(text, True, theme.UI_COLORS["text"])
        surface.blit(label_surf, (self.rect.x, self.rect.y - 22))


class PauseMenuOverlay:
    """Overlay de pausa com botoes principais."""

    def __init__(self, scene) -> None:
        self.scene = scene
        self.active = False
        self.title_font = theme.FONT_BIG
        self.button_font = theme.FONT_MED
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=190)
        self.buttons: list[Button] = []
        self.confirm_panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=200)
        self.confirm_buttons: list[Button] = []
        self.confirming_load = False
        self.refresh_layout()

    def refresh_layout(self) -> None:
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, 440, 400)
        btn_w = 240
        btn_h = 44
        start_y = HEIGHT // 2 - 80
        gap = 54
        self.buttons = [
            Button(
                pygame.Rect(WIDTH // 2 - btn_w // 2, start_y, btn_w, btn_h),
                "Retomar",
                self.close,
                font=self.button_font,
            ),
            Button(
                pygame.Rect(WIDTH // 2 - btn_w // 2, start_y + gap, btn_w, btn_h),
                "Salvar",
                self.scene.save_game_state,
                font=self.button_font,
            ),
            Button(
                pygame.Rect(WIDTH // 2 - btn_w // 2, start_y + gap * 2, btn_w, btn_h),
                "Carregar",
                self._prompt_load,
                font=self.button_font,
            ),
            Button(
                pygame.Rect(WIDTH // 2 - btn_w // 2, start_y + gap * 3, btn_w, btn_h),
                "Configuracoes",
                self.scene.open_settings,
                font=self.button_font,
            ),
            Button(
                pygame.Rect(WIDTH // 2 - btn_w // 2, start_y + gap * 4, btn_w, btn_h),
                "Menu Principal",
                self.scene.back_to_menu,
                font=self.button_font,
            ),
        ]
        self._build_confirm_buttons()

    def open(self) -> None:
        self.active = True
        self.confirming_load = False
        for button in self.buttons:
            if button.text == "Carregar":
                button.enabled = has_save()

    def close(self) -> None:
        self.active = False
        self.confirming_load = False

    def _prompt_load(self) -> None:
        if not has_save():
            self.scene.toast_manager.toast("Nenhum save encontrado")
            return
        self.confirming_load = True

    def _build_confirm_buttons(self) -> None:
        self.confirm_panel.rect = get_center_panel_rect(WIDTH, HEIGHT, 360, 200)
        btn_w = 140
        btn_h = 36
        y = self.confirm_panel.rect.y + 120
        self.confirm_buttons = [
            Button(
                pygame.Rect(self.confirm_panel.rect.centerx - btn_w - 10, y, btn_w, btn_h),
                "Confirmar",
                self._do_load,
                font=self.button_font,
            ),
            Button(
                pygame.Rect(self.confirm_panel.rect.centerx + 10, y, btn_w, btn_h),
                "Cancelar",
                self._cancel_load,
                font=self.button_font,
            ),
        ]

    def _do_load(self) -> None:
        self.confirming_load = False
        self.scene.load_game_state()
        self.close()

    def _cancel_load(self) -> None:
        self.confirming_load = False

    def handle_event(self, event) -> None:
        if not self.active:
            return
        if self.confirming_load:
            if event.type == pygame.MOUSEMOTION:
                for button in self.confirm_buttons:
                    button.handle_event(event)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for button in self.confirm_buttons:
                    button.handle_event(event)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self._cancel_load()
            return
        if event.type == pygame.MOUSEMOTION:
            for button in self.buttons:
                button.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                button.handle_event(event)

    def draw(self, surface) -> None:
        if not self.active:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))
        self.panel.draw(surface)
        title = self.title_font.render("PAUSADO", True, theme.UI_COLORS["text"])
        surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 140)))
        for button in self.buttons:
            button.draw(surface)

        if self.confirming_load:
            self.confirm_panel.draw(surface)
            msg = self.button_font.render("Carregar save atual?", True, theme.UI_COLORS["text"])
            surface.blit(
                msg,
                msg.get_rect(center=(self.confirm_panel.rect.centerx, self.confirm_panel.rect.y + 70)),
            )
            for button in self.confirm_buttons:
                button.draw(surface)


class SettingsOverlay:
    """Overlay de configuracoes (audio/video)."""

    def __init__(self, scene) -> None:
        self.scene = scene
        self.active = False
        self.tab = "audio"
        self.title_font = theme.FONT_BIG
        self.text_font = theme.FONT_SMALL
        self.panel = Panel(pygame.Rect(0, 0, 10, 10), alpha=190)
        self.tab_buttons: list[Button] = []
        self.back_button: Button | None = None
        self.apply_button: Button | None = None
        self.fullscreen_button: Button | None = None
        self.res_buttons: list[Button] = []

        self.master_slider = Slider(pygame.Rect(0, 0, 10, 10), 1.0)
        self.music_slider = Slider(pygame.Rect(0, 0, 10, 10), 0.6)
        self.sfx_slider = Slider(pygame.Rect(0, 0, 10, 10), 0.8)
        self._last_audio = (-1, -1, -1)

        self.resolutions = [(1280, 720), (1600, 900), (1920, 1080)]
        self.selected_resolution = (WIDTH, HEIGHT)
        self.fullscreen = False
        self.refresh_layout()
        self._sync_from_config()

    def refresh_layout(self) -> None:
        self.panel.rect = get_center_panel_rect(WIDTH, HEIGHT, 640, 480)
        tab_y = HEIGHT // 2 - 200
        self.tab_buttons = [
            Button(
                pygame.Rect(WIDTH // 2 - 220, tab_y, 140, 34),
                "Audio",
                lambda: self._set_tab("audio"),
            ),
            Button(
                pygame.Rect(WIDTH // 2 - 60, tab_y, 140, 34),
                "Graficos",
                lambda: self._set_tab("video"),
            ),
        ]
        self.back_button = Button(
            pygame.Rect(WIDTH // 2 + 90, tab_y, 160, 34),
            "Voltar",
            self.close,
        )

        slider_w = 360
        slider_x = WIDTH // 2 - slider_w // 2
        self.master_slider.rect = pygame.Rect(slider_x, HEIGHT // 2 - 90, slider_w, 18)
        self.music_slider.rect = pygame.Rect(slider_x, HEIGHT // 2 - 30, slider_w, 18)
        self.sfx_slider.rect = pygame.Rect(slider_x, HEIGHT // 2 + 30, slider_w, 18)

        self.fullscreen_button = Button(
            pygame.Rect(WIDTH // 2 - 220, HEIGHT // 2 - 70, 200, 36),
            "Fullscreen: OFF",
            self._toggle_fullscreen,
        )
        self.apply_button = Button(
            pygame.Rect(WIDTH // 2 + 30, HEIGHT // 2 + 100, 200, 36),
            "Aplicar",
            self._apply_video,
        )
        self._build_resolution_buttons()
        self._refresh_button_labels()

    def _build_resolution_buttons(self) -> None:
        self.res_buttons = []
        start_y = HEIGHT // 2 - 10
        btn_w = 160
        btn_h = 32
        gap = 10
        for idx, res in enumerate(self.resolutions):
            label = f"{res[0]}x{res[1]}"
            rect = pygame.Rect(WIDTH // 2 - 220, start_y + idx * (btn_h + gap), btn_w, btn_h)
            button = Button(rect, label, lambda r=res: self._select_resolution(r))
            button._resolution = res
            self.res_buttons.append(button)

    def _set_tab(self, tab: str) -> None:
        self.tab = tab

    def _sync_from_config(self) -> None:
        cfg = self.scene.game.config
        self.master_slider.value = cfg.get("master", 100) / 100.0
        self.music_slider.value = cfg.get("music", 60) / 100.0
        self.sfx_slider.value = cfg.get("sfx", 80) / 100.0
        self.fullscreen = bool(cfg.get("fullscreen", False))
        res = cfg.get("resolution", [WIDTH, HEIGHT])
        if isinstance(res, (list, tuple)) and len(res) == 2:
            self.selected_resolution = (int(res[0]), int(res[1]))
        self._last_audio = (-1, -1, -1)
        self._refresh_button_labels()

    def _refresh_button_labels(self) -> None:
        if self.fullscreen_button:
            self.fullscreen_button.text = (
                "Fullscreen: ON" if self.fullscreen else "Fullscreen: OFF"
            )
        for button in self.res_buttons:
            selected = getattr(button, "_resolution", None) == self.selected_resolution
            if selected:
                button.color_idle = (110, 140, 190)
                button.color_hover = (120, 155, 210)
                button.border_color = (200, 220, 255)
            else:
                button.color_idle = (70, 80, 95)
                button.color_hover = (95, 110, 130)
                button.border_color = (25, 25, 30)

    def _select_resolution(self, res: tuple[int, int]) -> None:
        self.selected_resolution = res
        self._refresh_button_labels()

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self._refresh_button_labels()

    def open(self) -> None:
        self.active = True
        self._sync_from_config()

    def close(self) -> None:
        self.active = False
        save_config(self.scene.game.config)
        self.scene.pause_menu.open()

    def handle_event(self, event) -> None:
        if not self.active:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
            return
        if event.type == pygame.MOUSEMOTION:
            for button in self.tab_buttons:
                button.handle_event(event)
            if self.back_button:
                self.back_button.handle_event(event)
            if self.tab == "video":
                if self.fullscreen_button:
                    self.fullscreen_button.handle_event(event)
                for button in self.res_buttons:
                    button.handle_event(event)
                if self.apply_button:
                    self.apply_button.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.tab_buttons:
                button.handle_event(event)
            if self.back_button:
                self.back_button.handle_event(event)

        if self.tab == "audio":
            self.master_slider.handle_event(event)
            self.music_slider.handle_event(event)
            self.sfx_slider.handle_event(event)
        else:
            if self.fullscreen_button:
                self.fullscreen_button.handle_event(event)
            for button in self.res_buttons:
                button.handle_event(event)
            if self.apply_button:
                self.apply_button.handle_event(event)

    def update(self, dt: float) -> None:
        if not self.active:
            return
        if self.tab == "audio":
            master = int(self.master_slider.value * 100)
            music = int(self.music_slider.value * 100)
            sfx = int(self.sfx_slider.value * 100)
            if (master, music, sfx) != self._last_audio:
                self._last_audio = (master, music, sfx)
                self.scene.game.apply_audio_settings(master, music, sfx)
                self.scene.game.config.update(
                    {"master": master, "music": music, "sfx": sfx}
                )

    def _apply_video(self) -> None:
        self.scene.game.apply_video_settings(self.selected_resolution, self.fullscreen)
        self.scene.game.config.update(
            {
                "fullscreen": self.fullscreen,
                "resolution": [self.selected_resolution[0], self.selected_resolution[1]],
            }
        )
        save_config(self.scene.game.config)

    def draw(self, surface) -> None:
        if not self.active:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))
        self.panel.draw(surface)

        title = self.title_font.render("CONFIGURACOES", True, theme.UI_COLORS["text"])
        surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 200)))

        for button in self.tab_buttons:
            button.draw(surface)
        if self.back_button:
            self.back_button.draw(surface)

        if self.tab == "audio":
            self.master_slider.draw(surface, self.text_font, "Master")
            self.music_slider.draw(surface, self.text_font, "Music")
            self.sfx_slider.draw(surface, self.text_font, "SFX")
        else:
            label = self.text_font.render("Resolucao:", True, theme.UI_COLORS["text"])
            surface.blit(label, (WIDTH // 2 - 220, HEIGHT // 2 - 40))
            if self.fullscreen_button:
                self.fullscreen_button.draw(surface)
            for button in self.res_buttons:
                button.draw(surface)
            if self.apply_button:
                self.apply_button.draw(surface)

class GameplayScene(Scene):
    """Cena de gameplay minimalista com planeta central e HUD basico."""

    def __init__(self, game, difficulty_id: str = "normal"):
        super().__init__(game)
        self.difficulty_id = difficulty_id
        theme.init_fonts()
        self.difficulty = DifficultySystem(difficulty_id)
        self.planet = Planet(
            pos=pygame.Vector2(WIDTH // 2, HEIGHT // 2),
            radius=56,
            max_hp=150,
            defense=0,
            regen_per_sec=0.0,
        )
        self.wave = 1
        self.coins = 50
        self.scrap = 0
        self.game_over = False
        self.score_saved = False

        # Listas de entidades e efeitos futuros
        self.enemies: list[Enemy] = []
        self.projectiles: list[Projectile] = []
        self.effects: list[ExplosionEffect] = []
        self.floating_texts: list[FloatingText] = []
        self.floating_font = theme.FONT_SMALL
        self.boss: Boss | None = None
        self.boss_bombs: list[BossBomb] = []
        self.particle_system = ParticleSystem(max_particles=800)
        self.trail_timer = 0.0

        # Render do mundo em surface para zoom fake
        self.world_surface = pygame.Surface((WIDTH, HEIGHT))
        self.base_zoom = 1.06
        self.zoom = self.base_zoom
        self.zoom_target = self.base_zoom
        self.zoom_timer = 0.0

        # Sistema de waves
        self.wave_system = WaveSystem(WIDTH, HEIGHT, self.planet.pos)
        self.wave_system.spawn_mult = self.difficulty.spawn_mult
        self.wave_system.start_next_wave()

        # Sistema de drops/pontos
        self.drop_system = DropSystem()

        # Bomba: dano em area
        self.bomb_cooldown = 3.0
        self.bomb_timer = 0.0
        self.bomb_radius = 140.0
        self.bomb_damage = 28

        # Upgrades simples
        self.upgrade_costs = {
            "max_hp": 25,
            "defense": 20,
            "damage": 30,
            "cooldown": 35,
        }
        self.upgrade_labels = {
            "max_hp": "+MaxHP (+20)",
            "defense": "+Defense (+1)",
            "damage": "+Dano projetil (+2)",
            "cooldown": "-Cooldown metralhadora (-0.02)",
        }

        # Capacidades (slots) desbloqueaveis
        self.slot_capacity = {"offensive": 2, "defensive": 1, "passive": 0}
        self.slot_upgrades = 0
        self.SLOT_UPGRADES_MAX = 10
        self.reward_overlay = BossRewardOverlay(self)
        self.game_over_overlay = GameOverOverlay(self)
        self.upgrade_overlay = UpgradeOverlay(self)
        self.pause_menu = PauseMenuOverlay(self)
        self.settings_overlay = SettingsOverlay(self)
        self.unlock_system = UnlockSystem()
        self.item_levels = {
            "laser": 1,
            "machinegun": 1,
            "mines": 1,
            "shield": 1,
        }
        self.slot_system = SlotSystem(self.planet.pos, self.slot_capacity)
        self.mine_system = MineSystem()
        self.mine_system.rebuild_from_slots(self.slot_system)
        self.turret_system = TurretSystem()
        self.between_waves_duration = 30.0
        self.between_waves_timer = 0.0
        self._between_waves_prev = False
        self.paused_for_equip = False
        self.selected_slot_for_equip = None
        self.equip_prompt_text = ""
        self.show_debug_panel = False
        self.selected_unit_kind = None
        self.selected_unit_id = None
        self.selected_unit_label = ""
        self.selected_level = 1
        self.last_clicked_slot = None
        self.equip_costs = {
            1: ("coins", 20),
            2: ("scrap", 12),
            3: ("scrap", 30),
        }
        self.toast_manager = ToastManager()
        self.hud_font = theme.FONT_SMALL
        self.hud_panel = Panel(get_hud_rect(WIDTH, HEIGHT), alpha=170)
        self.hp_bar = ProgressBar(
            pygame.Rect(self.hud_panel.rect.x + 12, self.hud_panel.rect.y + 28, 224, 12),
            fill_color=GREEN,
            back_color=(40, 45, 55),
        )
        self.shield_bar = ProgressBar(
            pygame.Rect(self.hud_panel.rect.x + 12, self.hud_panel.rect.y + 48, 224, 8),
            fill_color=COLOR_SHIELD_ABSORB,
            back_color=(40, 45, 55),
        )
        self.shield_count = 0
        self.revital_count = 0
        self.chain_count = 0
        self.skill_bar_panel = Panel(
            pygame.Rect(0, HEIGHT - 78, WIDTH, 78),
            alpha=150,
        )
        self.skill_buttons: list[Button] = []
        self._build_skill_buttons()
        self.guide_panel = Panel(get_side_guide_rect(WIDTH, HEIGHT), alpha=165)
        self.guide_font = theme.FONT_SMALL
        self.tip_index = 0
        self.tip_timer = 0.0
        self.tip_interval = 6.0
        self.tips = [
            "Use minas para waves em linha.",
            "Laser ajuda a focar elites.",
            "Shield regenera entre waves.",
            "Bomba limpa grupos densos.",
            "Chain reaction derrete hordas.",
        ]
        self._autosave_cooldown = 0.0
        self._threat_timer = 0.0
        self._threat_dir = None

    def handle_event(self, event) -> None:
        if self.game_over:
            self.game_over_overlay.handle_event(event)
            return
        if self.settings_overlay.active:
            self.settings_overlay.handle_event(event)
            return
        if self.pause_menu.active:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.pause_menu.close()
                return
            self.pause_menu.handle_event(event)
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.show_debug_panel = not self.show_debug_panel
            return
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_1,
            pygame.K_2,
            pygame.K_3,
        ):
            if self.paused_for_equip or self.selected_unit_id:
                level = event.key - pygame.K_0
                self._set_selected_level(level)
                return
        if self.reward_overlay.active:
            self.reward_overlay.handle_event(event)
            return
        if self.paused_for_equip:
            if event.type == pygame.KEYDOWN:
                self._handle_equip_key(event.key)
            return
        if event.type == pygame.KEYDOWN:
            select_map = {
                pygame.K_q: ("offensive", "laser", "Laser"),
                pygame.K_w: ("offensive", "machinegun", "MG"),
                pygame.K_e: ("offensive", "bomb", "Bomb"),
                pygame.K_r: ("offensive", "nuke", "Nuke"),
                pygame.K_a: ("defensive", "shield", "Shield"),
                pygame.K_s: ("defensive", "mines", "Mines"),
                pygame.K_d: ("defensive", "chain_reaction", "Chain"),
                pygame.K_z: ("passive", "radar", "Radar"),
                pygame.K_x: ("passive", "revitalization", "Revital"),
            }
            if event.key in select_map:
                kind, unit_id, label = select_map[event.key]
                self._select_unit(kind, unit_id, label)
                return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.selected_unit_id and not self.wave_system.between_waves:
                self._clear_selected_unit()
                return
            self.toggle_pause()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            if self.selected_unit_id and self.last_clicked_slot is not None:
                if self._equip_slot(
                    self.last_clicked_slot, self.selected_unit_id, self.selected_level
                ):
                    self._clear_selected_unit()
                return
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for button in self.skill_buttons:
                button.handle_event(event)
        if self.wave_system.between_waves:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self.start_wave_now()
                return
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                self.upgrade_overlay.handle_event(event)
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_1,
                pygame.K_2,
                pygame.K_3,
                pygame.K_4,
            ):
                self.try_buy_upgrade(event.key)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.try_bomb()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._try_select_slot(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._try_remove_slot(event.pos)

    def try_buy_upgrade(self, keycode: int) -> None:
        """Compra upgrades com teclas 1-4."""
        key_map = {
            pygame.K_1: "max_hp",
            pygame.K_2: "defense",
            pygame.K_3: "damage",
            pygame.K_4: "cooldown",
        }
        if keycode not in key_map:
            return

        self.buy_upgrade(key_map[keycode])

    def buy_upgrade(self, upgrade_key: str) -> bool:
        cost = self.upgrade_costs[upgrade_key]
        if self.coins < cost:
            self.toast_manager.toast("Moedas insuficientes")
            return False

        self.coins -= cost

        if upgrade_key == "max_hp":
            self.planet.max_hp += 20
            self.planet.hp += 20
        elif upgrade_key == "defense":
            self.planet.defense += 1
        elif upgrade_key == "damage":
            self.planet.projectile_damage += 2
        elif upgrade_key == "cooldown":
            self.planet.machinegun_cooldown = max(0.06, self.planet.machinegun_cooldown - 0.02)

        # Aumenta custo em 20% (arredondado)
        self.upgrade_costs[upgrade_key] = int(round(self.upgrade_costs[upgrade_key] * 1.2))
        self.toast_manager.toast("Upgrade comprado!")
        self.autosave()
        return True

    def apply_reward(self, kind: str) -> None:
        """Aplica recompensa de slot e inicia o timer entre waves."""
        if self.slot_upgrades >= self.SLOT_UPGRADES_MAX:
            if self.wave_system.between_waves:
                self.between_waves_timer = self.between_waves_duration
            return

        if kind == "offensive":
            self.slot_capacity["offensive"] += 1
        elif kind == "defensive":
            self.slot_capacity["defensive"] += 1
        elif kind == "passive":
            self.slot_capacity["passive"] += 1

        self.slot_upgrades += 1
        if self.wave_system.between_waves:
            self.between_waves_timer = self.between_waves_duration
        label = self._kind_label(kind)
        self.toast_manager.toast(f"Recompensa aplicada: +1 {label}")
        self.autosave(force=True)

    def start_wave_now(self) -> None:
        self.between_waves_timer = 0.0
        self.wave_system.start_next_wave()

    def toggle_pause(self) -> None:
        if self.pause_menu.active:
            self.pause_menu.close()
            return
        if self.paused_for_equip:
            self._exit_equip_pause()
        self.pause_menu.open()

    def open_settings(self) -> None:
        self.pause_menu.close()
        self.settings_overlay.open()

    def back_to_menu(self) -> None:
        self.pause_menu.close()
        self.settings_overlay.active = False
        self.game.switch_scene("MainMenuScene")

    def export_state(self) -> dict:
        slot_state = []
        is_between = self.wave_system.between_waves
        for slot in self.slot_system.slots:
            equipped = slot.equipped
            if isinstance(equipped, dict):
                equipped = {"id": equipped.get("id"), "level": int(equipped.get("level", 1))}
            slot_state.append(
                {
                    "kind": slot.kind,
                    "index": slot.index,
                    "equipped": equipped,
                    "locked": bool(slot.locked_until_wave_end) and not is_between,
                }
            )

        wave_state = {
            "current_index": self.wave_system.current_index,
            "last_wave_total_spawns": self.wave_system.last_wave_total_spawns,
            "current_total_target": self.wave_system.current_total_target,
            "current_start_quota": self.wave_system.current_start_quota,
            "between_waves": self.wave_system.between_waves,
            "pre_boss": self.wave_system.pre_boss,
            "boss_pending": self.wave_system.boss_pending,
            "boss_active": self.wave_system.boss_active,
            "between_waves_timer": self.between_waves_timer,
            "pre_boss_timer": self.wave_system.pre_boss_timer,
        }

        return {
            "player_name": getattr(self.game, "player_name", "") or "Player",
            "difficulty_id": self.difficulty_id,
            "wave_number": self.wave_system.wave_number,
            "wave_number_next": self.wave_system.wave_number,
            "wave_system": wave_state,
            "coins": self.coins,
            "scrap": self.scrap,
            "planet": {
                "hp": int(self.planet.hp),
                "max_hp": int(self.planet.max_hp),
                "defense": int(self.planet.defense),
                "shield_hp": float(self.planet.shield_hp),
                "shield_max": float(self.planet.shield_max),
                "projectile_damage": int(self.planet.projectile_damage),
                "machinegun_cooldown": float(self.planet.machinegun_cooldown),
                "regen_per_sec": float(self.planet.regen_per_sec),
            },
            "slot_capacity": dict(self.slot_capacity),
            "slot_upgrades": int(self.slot_upgrades),
            "upgrade_costs": dict(self.upgrade_costs),
            "slot_system": {
                "ring_rotation": dict(self.slot_system.ring_rotation),
                "slots": slot_state,
            },
            "unlock_system": {
                "unlocked": {
                    key: list(value) for key, value in self.unlock_system.unlocked.items()
                }
            },
            "item_levels": dict(getattr(self, "item_levels", {})),
        }

    def import_state(self, state: dict, force_between_waves: bool = True) -> None:
        if not isinstance(state, dict):
            return

        self.game.player_name = state.get("player_name", "") or "Player"
        self.difficulty_id = state.get("difficulty_id", "normal")
        self.difficulty = DifficultySystem(self.difficulty_id)
        self.wave_system = WaveSystem(WIDTH, HEIGHT, self.planet.pos)
        self.wave_system.spawn_mult = self.difficulty.spawn_mult

        wave_state = state.get("wave_system", {})
        next_wave = int(state.get("wave_number_next", state.get("wave_number", 1)))
        current_index = int(wave_state.get("current_index", next_wave - 1))
        self.wave_system.current_index = max(0, current_index)
        self.wave_system.last_wave_total_spawns = int(wave_state.get("last_wave_total_spawns", 0))
        self.wave_system.current_definition = self.wave_system._build_definition()
        self.wave_system._init_emitter_states()
        self.wave_system._compute_targets()
        if "current_total_target" in wave_state:
            self.wave_system.current_total_target = int(wave_state.get("current_total_target", 0))
        if "current_start_quota" in wave_state:
            self.wave_system.current_start_quota = int(wave_state.get("current_start_quota", 0))
        self.wave_system.between_waves = bool(wave_state.get("between_waves", True))
        self.wave_system.pre_boss = bool(wave_state.get("pre_boss", False))
        self.wave_system.pre_boss_timer = float(wave_state.get("pre_boss_timer", 0.0))
        self.wave_system.boss_pending = bool(wave_state.get("boss_pending", False))
        self.wave_system.boss_active = bool(wave_state.get("boss_active", False))
        self.wave_system.active = False

        self.coins = int(state.get("coins", 0))
        self.scrap = int(state.get("scrap", 0))

        planet_state = state.get("planet", {})
        self.planet.max_hp = int(planet_state.get("max_hp", self.planet.max_hp))
        self.planet.hp = int(planet_state.get("hp", self.planet.hp))
        self.planet.defense = int(planet_state.get("defense", self.planet.defense))
        self.planet.projectile_damage = int(
            planet_state.get("projectile_damage", self.planet.projectile_damage)
        )
        self.planet.machinegun_cooldown = float(
            planet_state.get("machinegun_cooldown", self.planet.machinegun_cooldown)
        )
        self.planet.regen_per_sec = float(
            planet_state.get("regen_per_sec", self.planet.regen_per_sec)
        )
        self.planet.shield_max = float(planet_state.get("shield_max", 0.0))
        self.planet.shield_hp = float(planet_state.get("shield_hp", 0.0))

        self.slot_capacity = dict(state.get("slot_capacity", self.slot_capacity))
        self.slot_upgrades = int(state.get("slot_upgrades", self.slot_upgrades))
        if "upgrade_costs" in state:
            self.upgrade_costs = dict(state.get("upgrade_costs", self.upgrade_costs))

        slot_state = state.get("slot_system", {})
        ring_rotation = slot_state.get("ring_rotation", {"offensive": 0.0, "defensive": 0.0})
        self.slot_system.ring_rotation = {
            "offensive": float(ring_rotation.get("offensive", 0.0)),
            "defensive": float(ring_rotation.get("defensive", 0.0)),
        }
        self.slot_system.rebuild(self.slot_capacity, preserve_equipped=False)
        saved_slots = {(s["kind"], int(s["index"])): s for s in slot_state.get("slots", []) if isinstance(s, dict)}
        for slot in self.slot_system.slots:
            key = (slot.kind, slot.index)
            if key in saved_slots:
                saved = saved_slots[key]
                slot.equipped = saved.get("equipped")
                slot.locked_until_wave_end = bool(saved.get("locked", False))
            else:
                slot.equipped = None
                slot.locked_until_wave_end = False
        self.mine_system.rebuild_from_slots(self.slot_system)

        unlocked = state.get("unlock_system", {}).get("unlocked", {})
        if isinstance(unlocked, dict):
            self.unlock_system.unlocked = {
                key: set(value) for key, value in unlocked.items()
            }

        if "item_levels" in state:
            self.item_levels = dict(state.get("item_levels", {}))

        # Limpa entidades em jogo para carregar em estado estavel
        self.enemies = []
        self.projectiles = []
        self.effects = []
        self.floating_texts = []
        self.boss = None
        self.boss_bombs = []

        if force_between_waves or not self.wave_system.between_waves:
            self.wave_system.between_waves = True
            self.wave_system.pre_boss = False
            self.wave_system.boss_pending = False
            self.wave_system.boss_active = False
            self.between_waves_timer = self.between_waves_duration
        else:
            self.wave_system.pre_boss = False
            self.wave_system.boss_pending = False
            self.wave_system.boss_active = False
            self.between_waves_timer = float(
                wave_state.get("between_waves_timer", self.between_waves_duration)
            )

        self._between_waves_prev = self.wave_system.between_waves
        self.paused_for_equip = False
        self.selected_unit_id = None
        self.selected_unit_kind = None
        self.selected_unit_label = ""
        self.selected_level = 1
        self.last_clicked_slot = None
        self.reward_overlay.active = False
        self.pause_menu.active = False
        self.settings_overlay.active = False

    def save_game_state(self) -> None:
        try:
            save_game(self.export_state())
            self.toast_manager.toast("Jogo salvo!")
        except OSError:
            self.toast_manager.toast("Falha ao salvar")

    def load_game_state(self) -> None:
        state = load_game()
        if not state:
            self.toast_manager.toast("Nenhum save encontrado")
            return
        self.import_state(state, force_between_waves=True)
        self.toast_manager.toast("Jogo carregado!")

    def save_snapshot(self) -> None:
        self.save_game_state()

    def autosave(self, force: bool = False) -> None:
        if not force and not self.wave_system.between_waves:
            return
        if not force and self._autosave_cooldown > 0:
            return
        try:
            save_game(self.export_state())
            self.toast_manager.toast("Auto-salvo")
            self._autosave_cooldown = 0.5
        except OSError:
            self.toast_manager.toast("Falha ao salvar")

    def item_upgrade_cost(self, level: int) -> int:
        if level <= 1:
            return 10
        if level == 2:
            return 25
        return 0

    def upgrade_item(self, key: str) -> bool:
        level = self.item_levels.get(key, 1)
        if level >= 3:
            return False
        cost = self.item_upgrade_cost(level)
        if self.scrap < cost:
            self.toast_manager.toast("Sucata insuficiente")
            return False
        self.scrap -= cost
        self.item_levels[key] = level + 1
        self.toast_manager.toast(f"{key.upper()} nivel {level + 1}")
        self.autosave()
        return True

    def try_bomb(self) -> None:
        """Ativa a bomba se o cooldown permitir."""
        if self.bomb_timer > 0:
            return

        mouse_pos = self._screen_to_world(pygame.mouse.get_pos())
        nuke_level = self._highest_equipped_level("nuke", "offensive")
        if nuke_level > 0:
            self._detonate_nuke(mouse_pos, nuke_level)
            self.bomb_timer = self.bomb_cooldown
            return

        bomb_level = self._highest_equipped_level("bomb", "offensive")
        if not self.unlock_system.is_unlocked("offensive", "bomb"):
            wave = self.unlock_system.get_unlock_wave("offensive", "bomb")
            if wave is None:
                self.toast_manager.toast("Bomba bloqueada")
            else:
                self.toast_manager.toast(f"Bomba bloqueada - apos wave {wave}")
            return

        bomb_damage = self.bomb_damage
        bomb_radius = self.bomb_radius
        bomb_color = WHITE
        if bomb_level > 0:
            level_def = self._bomb_level_def(bomb_level)
            stats = level_def.get("stats", {})
            style = level_def.get("style", {})
            bomb_damage = int(stats.get("damage", bomb_damage))
            bomb_radius = float(stats.get("radius", bomb_radius))
            bomb_color = style.get("explosion_color", WHITE)

        CombatSystem.apply_aoe(
            mouse_pos,
            bomb_radius,
            bomb_damage,
            self.enemies,
            self._on_enemy_damage,
        )

        self.effects.append(
            ExplosionEffect(center=mouse_pos, max_radius=bomb_radius, lifetime=0.6, color=bomb_color)
        )
        self.particle_system.emit_explosion(mouse_pos)
        self._trigger_zoom_punch(1.10, 0.15)
        self.bomb_timer = self.bomb_cooldown

    def _detonate_nuke(self, center: pygame.Vector2, level: int) -> None:
        level_def = self._nuke_level_def(level)
        stats = level_def.get("stats", {})
        style = level_def.get("style", {})

        damage = int(stats.get("damage", 120))
        radius = float(stats.get("radius", 220))
        arc_count = int(stats.get("arc_count", 0))
        arc_damage = int(stats.get("arc_damage", 0))
        arc_range = float(stats.get("arc_range", radius + 80))

        explosion_color = style.get("explosion_color", WHITE)
        arc_color = style.get("arc_color", (200, 200, 255))

        targets = self.enemies[:]
        if self.boss is not None and self.boss.alive:
            targets.append(self.boss)

        CombatSystem.apply_aoe(center, radius, damage, targets, self._on_enemy_damage)
        self.effects.append(
            ExplosionEffect(center=center, max_radius=radius, lifetime=0.8, color=explosion_color)
        )
        self.particle_system.emit_explosion(center)
        self._trigger_zoom_punch(1.12, 0.2)

        if arc_count > 0 and arc_damage > 0:
            range_sq = arc_range * arc_range
            arc_targets: list[tuple[float, object]] = []
            for enemy in targets:
                if not enemy.alive:
                    continue
                dist_sq = (enemy.pos - center).length_squared()
                if dist_sq <= range_sq:
                    arc_targets.append((dist_sq, enemy))
            arc_targets.sort(key=lambda item: item[0])
            for _, enemy in arc_targets[:arc_count]:
                applied = enemy.take_damage(arc_damage)
                if applied > 0:
                    self._on_enemy_damage(enemy, applied)
                self.effects.append(
                    LaserBeamEffect(
                        start=center,
                        end=enemy.pos,
                        color=arc_color,
                        lifetime=0.12,
                        width=2,
                    )
                )

    def _nuke_level_def(self, level: int) -> dict:
        unit = OFFENSIVE_UNITS.get("nuke", {})
        levels = unit.get("levels", {})
        return levels.get(int(level)) or levels.get(1) or {}

    def _bomb_level_def(self, level: int) -> dict:
        unit = OFFENSIVE_UNITS.get("bomb", {})
        levels = unit.get("levels", {})
        return levels.get(int(level)) or levels.get(1) or {}

    def _try_select_slot(self, mouse_pos) -> None:
        if self.paused_for_equip:
            return
        cursor = self._screen_to_world(mouse_pos)
        slot = self.slot_system.get_slot_at(cursor)
        if slot is None:
            if self.selected_unit_id:
                self._clear_selected_unit()
            return
        self.last_clicked_slot = slot
        if slot.locked_until_wave_end:
            self.toast_manager.toast("Nivel 3 travado ate o fim da wave")
            return
        if self.selected_unit_id:
            if not self._equip_slot(slot, self.selected_unit_id, self.selected_level):
                return
            self._clear_selected_unit()
            return
        self.selected_level = 1
        self.paused_for_equip = True
        self.selected_slot_for_equip = slot
        self.equip_prompt_text = self._prompt_for_kind(slot.kind)

    def _handle_equip_key(self, keycode: int) -> None:
        if keycode == pygame.K_ESCAPE:
            self._exit_equip_pause()
            return
        if keycode in (pygame.K_1, pygame.K_2, pygame.K_3):
            self._set_selected_level(keycode - pygame.K_0)
            return
        if keycode == pygame.K_BACKSPACE:
            if self.selected_slot_for_equip is not None:
                self._remove_slot_equipment(self.selected_slot_for_equip)
            self._exit_equip_pause()
            return

        if self.selected_slot_for_equip is None:
            self._exit_equip_pause()
            return

        slot = self.selected_slot_for_equip
        if slot.locked_until_wave_end:
            self.toast_manager.toast("Nivel 3 travado ate o fim da wave")
            return
        mapping = self._equip_key_map(slot.kind)
        if keycode not in mapping:
            self.toast_manager.toast("Tecla invalida para este slot")
            return

        unit_id = mapping[keycode]
        if self._equip_slot(slot, unit_id, self.selected_level):
            self._exit_equip_pause()

    def _exit_equip_pause(self) -> None:
        self.paused_for_equip = False
        self.selected_slot_for_equip = None
        self.equip_prompt_text = ""

    def _build_skill_buttons(self) -> None:
        defs = [
            ("offensive", "laser", "Laser"),
            ("offensive", "machinegun", "MG"),
            ("offensive", "bomb", "Bomb"),
            ("offensive", "nuke", "Nuke"),
            ("defensive", "shield", "Shield"),
            ("defensive", "mines", "Mines"),
            ("defensive", "chain_reaction", "Chain"),
            ("passive", "radar", "Radar"),
            ("passive", "revitalization", "Revital"),
        ]
        btn_w = 110
        btn_h = 32
        gap = 8
        total_w = len(defs) * btn_w + (len(defs) - 1) * gap
        start_x = (WIDTH - total_w) // 2
        y = HEIGHT - 54
        self.skill_buttons = []
        for idx, (kind, unit_id, label) in enumerate(defs):
            rect = pygame.Rect(start_x + idx * (btn_w + gap), y, btn_w, btn_h)
            button = Button(
                rect, label, lambda k=kind, u=unit_id, l=label: self._select_unit(k, u, l)
            )
            button._kind = kind
            button._unit_id = unit_id
            button._label = label
            self.skill_buttons.append(button)

    def _select_unit(self, kind: str, unit_id: str, label: str) -> None:
        if not self.unlock_system.is_unlocked(kind, unit_id):
            wave = self.unlock_system.get_unlock_wave(kind, unit_id)
            if wave is None:
                self.toast_manager.toast("Bloqueado")
            else:
                self.toast_manager.toast(f"Bloqueado - apos wave {wave}")
            return
        self.selected_unit_kind = kind
        self.selected_unit_id = unit_id
        self.selected_unit_label = label
        self.selected_level = 1
        tipo = self._kind_label(kind)
        self.toast_manager.toast(f"Selecionado: {label} (clique em slot {tipo})")

    def _clear_selected_unit(self) -> None:
        self.selected_unit_kind = None
        self.selected_unit_id = None
        self.selected_unit_label = ""
        self.selected_level = 1

    def _set_selected_level(self, level: int) -> None:
        self.selected_level = max(1, min(3, int(level)))
        if self.paused_for_equip and self.selected_slot_for_equip is not None:
            self.equip_prompt_text = self._prompt_for_kind(
                self.selected_slot_for_equip.kind
            )

    def _update_skill_button_state(self) -> None:
        for button in self.skill_buttons:
            kind = getattr(button, "_kind", "offensive")
            unit_id = getattr(button, "_unit_id", "")
            locked = not self.unlock_system.is_unlocked(kind, unit_id)
            button._locked = locked
            button._unlock_wave = self.unlock_system.get_unlock_wave(kind, unit_id)
            has_capacity = self.slot_capacity.get(kind, 0) > 0
            button.enabled = has_capacity and not locked

    def _equip_slot(self, slot, unit_id: str, level: int) -> bool:
        if slot.locked_until_wave_end:
            self.toast_manager.toast("Nivel 3 travado ate o fim da wave")
            return False
        if slot.kind != self.selected_unit_kind and self.selected_unit_id:
            if slot.kind != self.selected_unit_kind:
                self.toast_manager.toast("Slot errado para esta unidade")
                return False

        if not self.unlock_system.is_unlocked(slot.kind, unit_id):
            wave = self.unlock_system.get_unlock_wave(slot.kind, unit_id)
            if wave is None:
                self.toast_manager.toast("Bloqueado")
            else:
                self.toast_manager.toast(f"Bloqueado - apos wave {wave}")
            return False

        current_id, current_level = self._slot_equip_info(slot)
        if current_id == unit_id and current_level == level:
            self.toast_manager.toast("Ja equipado")
            return False

        level = max(1, min(3, int(level)))

        if current_id is not None:
            if not self._can_afford(current_level, is_remove=True):
                return False
        if not self._can_afford(level, is_remove=False):
            return False

        if current_id is not None:
            self._apply_cost(current_level, is_remove=True)
        self._apply_cost(level, is_remove=False)

        slot.equipped = {"id": unit_id, "level": level}
        slot.locked_until_wave_end = level == 3

        if current_id == "mines" or unit_id == "mines":
            self.mine_system.rebuild_from_slots(self.slot_system)

        return True

    def _try_remove_slot(self, mouse_pos) -> None:
        cursor = self._screen_to_world(mouse_pos)
        slot = self.slot_system.get_slot_at(cursor)
        if slot is None:
            return
        self.last_clicked_slot = slot
        self._remove_slot_equipment(slot)

    def _remove_slot_equipment(self, slot) -> bool:
        unit_id, level = self._slot_equip_info(slot)
        if unit_id is None:
            return False
        if slot.locked_until_wave_end:
            self.toast_manager.toast("Nivel 3 travado ate o fim da wave")
            return False
        if not self._can_afford(level, is_remove=True):
            return False
        self._apply_cost(level, is_remove=True)
        slot.equipped = None
        slot.locked_until_wave_end = False
        if unit_id == "mines":
            self.mine_system.rebuild_from_slots(self.slot_system)
        self.toast_manager.toast("Removido")
        return True

    def _can_afford(self, level: int, is_remove: bool) -> bool:
        currency, amount = self.equip_costs.get(level, ("coins", 0))
        label = "remover" if is_remove else "equipar"
        if currency == "coins":
            if self.coins < amount:
                self.toast_manager.toast(f"Moedas insuficientes para {label}")
                return False
        else:
            if self.scrap < amount:
                self.toast_manager.toast(f"Sucata insuficiente para {label}")
                return False
        return True

    def _apply_cost(self, level: int, is_remove: bool) -> None:
        currency, amount = self.equip_costs.get(level, ("coins", 0))
        if currency == "coins":
            self.coins -= amount
        else:
            self.scrap -= amount

    def _slot_equip_info(self, slot) -> tuple[str | None, int]:
        equipped = slot.equipped
        if isinstance(equipped, dict):
            return equipped.get("id"), int(equipped.get("level", 1))
        if isinstance(equipped, str):
            return equipped, 1
        return None, 0

    def _highest_equipped_level(self, unit_id: str, kind: str | None = None) -> int:
        highest = 0
        for slot in self.slot_system.slots:
            if kind is not None and slot.kind != kind:
                continue
            equipped_id, level = self._slot_equip_info(slot)
            if equipped_id == unit_id:
                highest = max(highest, level)
        return highest

    def _has_level3_equipped(self) -> bool:
        for slot in self.slot_system.slots:
            _, level = self._slot_equip_info(slot)
            if level == 3:
                return True
        return False

    def _has_equipped_unit(self, unit_id: str, kind: str | None = None) -> bool:
        for slot in self.slot_system.slots:
            equipped_id, _ = self._slot_equip_info(slot)
            if equipped_id != unit_id:
                continue
            if kind is None or slot.kind == kind:
                return True
        return False

    def spawn_text(self, pos: pygame.Vector2, text: str, color: tuple[int, int, int]) -> None:
        if len(self.floating_texts) >= 200:
            self.floating_texts = self.floating_texts[-180:]
        self.floating_texts.append(FloatingText(pos=pos, text=text, color=color))

    def _on_enemy_damage(self, enemy, amount: int) -> None:
        if amount <= 0:
            return
        pos = enemy.pos + pygame.Vector2(0, -18)
        self.spawn_text(pos, f"-{amount}", COLOR_DAMAGE_ENEMY)

    def _on_enemy_heal(self, enemy, amount: int) -> None:
        if amount <= 0:
            return
        pos = enemy.pos + pygame.Vector2(0, -22)
        self.spawn_text(pos, f"+{amount}", COLOR_HEAL)

    def _on_planet_damage(self, absorbed: int, hp_damage: int) -> None:
        base = self.planet.pos
        if absorbed > 0:
            self.spawn_text(base + pygame.Vector2(-26, -70), f"-{absorbed}", COLOR_SHIELD_ABSORB)
        if hp_damage > 0:
            self.spawn_text(base + pygame.Vector2(26, -86), f"-{hp_damage}", COLOR_DAMAGE_PLANET)

    def choose_enemy_type(self, wave_number: int, pattern: str) -> str:
        """Escolhe o tipo de inimigo com base na wave e no padrao de spawn."""
        shooter_chance = 0.0
        healer_chance = 0.0
        mp_diver_chance = 0.0

        if wave_number >= 2:
            shooter_chance = min(0.25, 0.10 + 0.01 * (wave_number - 2))
        if wave_number >= 4:
            healer_chance = min(0.18, 0.06 + 0.008 * (wave_number - 4))
        if wave_number >= 6:
            mp_diver_chance = min(0.22, 0.07 + 0.01 * (wave_number - 6))

        if pattern == "line":
            shooter_chance = min(0.35, shooter_chance + 0.08)
        elif pattern == "pincer":
            mp_diver_chance = min(0.30, mp_diver_chance + 0.08)

        roll = random.random()
        acc = 0.0
        for kind, chance in (
            ("shooter", shooter_chance),
            ("healer", healer_chance),
            ("mp_diver", mp_diver_chance),
        ):
            acc += chance
            if roll < acc:
                return kind

        return "kamikaze"

    def _count_enemies_by_type(self) -> dict:
        counts = {"kamikaze": 0, "shooter": 0, "healer": 0, "mp_diver": 0}
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            kind = getattr(enemy, "enemy_type", "kamikaze")
            if kind in counts:
                counts[kind] += 1
            else:
                counts["kamikaze"] += 1
        return counts

    def update(self, dt: float) -> None:
        if self.game_over:
            return
        self.toast_manager.update(dt)
        self._update_guide_tip(dt)
        if self._autosave_cooldown > 0:
            self._autosave_cooldown = max(0.0, self._autosave_cooldown - dt)
        if self.zoom_timer > 0:
            self.zoom_timer = max(0.0, self.zoom_timer - dt)
            if self.zoom_timer <= 0:
                self.zoom_target = self.base_zoom
        self.zoom += (self.zoom_target - self.zoom) * min(1.0, dt * 8.0)
        # Atualiza slots (animacao) mesmo em pausas/overlays
        self.slot_system.update(dt)
        if self.reward_overlay.active:
            self.reward_overlay.update(dt)
            return
        if self.settings_overlay.active:
            self.settings_overlay.update(dt)
            return
        if self.pause_menu.active:
            return
        if self.wave_system.between_waves and not self.reward_overlay.active:
            if not self._between_waves_prev:
                self._unlock_level3_slots()
                if self.between_waves_timer <= 0:
                    self.between_waves_timer = self.between_waves_duration
            self.upgrade_overlay.update(dt)
            if not self.paused_for_equip:
                if self.between_waves_timer > 0:
                    self.between_waves_timer = max(0.0, self.between_waves_timer - dt)
                if self.between_waves_timer <= 0 and not self.wave_system.active:
                    self.wave_system.start_next_wave()
        self._between_waves_prev = self.wave_system.between_waves

        if self.paused_for_equip:
            return

        self.particle_system.update(dt)

        # Spawns controlados pelo sistema de waves (emitters)
        scalars = self.wave_system.wave_scalars
        dmg_mult_total = scalars["damage_mult"] * self.difficulty.enemy_damage_effective
        hp_mult_total = scalars["hp_mult"] * self.difficulty.enemy_hp_mult
        alive_enemies = sum(1 for enemy in self.enemies if enemy.alive)
        spawn_requests = self.wave_system.update(dt, alive_enemies)
        for req in spawn_requests:
            pos = req["pos"]
            wave_number = self.wave_system.wave_number
            enemy_type = req.get("enemy_type") or self.choose_enemy_type(wave_number, "random")

            hp_mult = hp_mult_total
            speed_mult = scalars["speed_mult"]
            damage_mult = dmg_mult_total

            elite_chance = scalars["elite_chance"] + float(req.get("elite_bonus", 0.0))
            elite = random.random() < min(0.8, elite_chance)
            elite_hp_mult = 1.6 if elite else 1.0
            elite_speed_mult = 1.2 if elite else 1.0

            # Sinergia: healer costuma aparecer junto de "tanks" (elites)
            if elite and wave_number >= 4 and enemy_type == "kamikaze":
                if random.random() < 0.25:
                    enemy_type = "healer"

            if enemy_type == "shooter":
                base_hp = 26
                base_speed = 105.0
                base_damage = 8
            elif enemy_type == "healer":
                base_hp = 42
                base_speed = 95.0
                base_damage = 10
            elif enemy_type == "mp_diver":
                base_hp = 36
                base_speed = 110.0
                base_damage = 14
            else:
                base_hp = 30
                base_speed = 120.0
                base_damage = 10

            hp = int(base_hp * hp_mult * elite_hp_mult)
            speed = base_speed * speed_mult * elite_speed_mult
            damage = int(base_damage * damage_mult)

            enemy = Enemy(
                pos=pos,
                speed=speed,
                hp=hp,
                damage_on_hit=damage,
                enemy_type=enemy_type,
            )
            enemy.is_elite = elite

            if enemy_type == "shooter":
                enemy.shoot_interval = 1.2
                enemy._shoot_timer = enemy.shoot_interval
                enemy.projectile_damage = max(1, int(6 * damage_mult))
                enemy.projectile_speed = 320.0
            elif enemy_type == "healer":
                enemy.heal_interval = 1.7
                enemy._heal_timer = enemy.heal_interval
                enemy.heal_amount = 10
            elif enemy_type == "mp_diver":
                enemy.mp_max = 100.0
                enemy.mp = enemy.mp_max
                enemy.mp_drain_per_sec = 24.0

            drop_mult = scalars.get("drop_mult", 1.0) * self.difficulty.drop_mult
            if enemy_type in ("shooter", "healer", "mp_diver"):
                drop_mult *= 1.3
            if elite:
                drop_mult *= 1.6
            enemy.drop_mult = drop_mult
            self.enemies.append(enemy)

        # Se o sistema sinalizou boss pendente, spawna o boss
        if self.wave_system.boss_pending and self.boss is None:
            self._spawn_boss()
        if self.wave_system.pre_boss and self.zoom_timer <= 0:
            self._trigger_zoom_punch(1.08, 0.2)

        # Atualiza planeta e inimigos
        self.slot_system.set_center(self.planet.pos)
        if self.slot_system.needs_refresh(self.slot_capacity):
            self.slot_system.rebuild(self.slot_capacity, preserve_equipped=True)
            if self.paused_for_equip:
                self._exit_equip_pause()
            self.mine_system.rebuild_from_slots(self.slot_system)
            self._threat_timer = 0.0

        self.shield_count = self._count_equipped_unit("shield", "defensive")
        self.chain_count = self._count_equipped_unit("chain_reaction", "defensive")

        shield_total = 0.0
        shield_level_max = 0
        shield_regen_between = 0.0
        revital_bonus = 0.0
        self.revital_count = 0
        for slot in self.slot_system.slots:
            unit_id, level = self._slot_equip_info(slot)
            if unit_id == "shield" and slot.kind == "defensive":
                shield_total += self._shield_value_for_level(level)
                shield_level_max = max(shield_level_max, level)
                shield_regen_between = max(
                    shield_regen_between, self._shield_regen_for_level(level)
                )
            if unit_id == "revitalization" and slot.kind == "passive":
                self.revital_count += 1
                revital_bonus += self._revital_regen_for_level(level)

        self.planet.configure_shield(shield_total)
        if shield_total > 0:
            self.planet.shield_color = self._shield_color_for_level(shield_level_max)
            self.planet.shield_layers = self._shield_layers_for_level(shield_level_max)
            self.planet.shield_regen_between = shield_regen_between or 80.0
        else:
            self.planet.shield_color = COLOR_SHIELD_ABSORB
            self.planet.shield_layers = 1
            self.planet.shield_regen_between = 0.0
        self.planet.update(
            dt,
            in_between_waves=self.wave_system.between_waves,
            regen_bonus=revital_bonus,
        )

        if self.bomb_timer > 0:
            self.bomb_timer = max(0.0, self.bomb_timer - dt)

        self.mine_system.update(
            dt,
            self.enemies,
            self.effects,
            self._on_enemy_damage,
            self.particle_system.emit_explosion,
        )

        for enemy in self.enemies:
            if not enemy.alive:
                continue
            enemy.update(dt, self.planet.pos, self.enemies, self.projectiles, self._on_enemy_heal)

            # Colisao simples por distancia
            distance = enemy.pos.distance_to(self.planet.pos)
            if enemy.can_damage_planet and distance <= enemy.radius + self.planet.radius:
                absorbed, hp_damage = self.planet.take_damage(enemy.damage_on_hit)
                self._on_planet_damage(absorbed, hp_damage)
                enemy.alive = False

        # Atualiza boss orbital e spawna adds/bombas
        if self._threat_timer <= 0.0:
            self._threat_dir = self._get_threat_direction()
            self._threat_timer = 2.0
        else:
            self._threat_timer = max(0.0, self._threat_timer - dt)
        if self.boss is not None and self.boss.alive:
            boss_result = self.boss.update(
                dt,
                self.planet.pos,
                self.enemies,
                self.projectiles,
                self.effects,
                self.wave_system.wave_number,
                self.slot_system,
                self.planet,
                self._on_planet_damage,
                self._threat_dir,
            )
            for req in boss_result.get("minions", []):
                pos = req.get("pos")
                enemy_type = req.get("enemy_type", "kamikaze")
                if not isinstance(pos, pygame.Vector2):
                    continue
                if enemy_type == "healer":
                    base_hp = 30
                    base_speed = 90.0
                    base_damage = 8
                else:
                    base_hp = 14
                    base_speed = 140.0
                    base_damage = 6
                hp = int(base_hp * hp_mult_total)
                speed = base_speed * scalars["speed_mult"]
                damage = int(base_damage * dmg_mult_total)
                minion = Enemy(
                    pos=pos,
                    speed=speed,
                    hp=hp,
                    damage_on_hit=damage,
                    radius=10,
                    show_hp_bar=False,
                    enemy_type=enemy_type,
                )
                if enemy_type == "healer":
                    minion.heal_interval = 1.7
                    minion._heal_timer = minion.heal_interval
                    minion.heal_amount = 8
                self.enemies.append(minion)

            for bomb in boss_result.get("bombs", []):
                if isinstance(bomb, BossBomb):
                    self.boss_bombs.append(bomb)

            boss_distance = self.boss.pos.distance_to(self.planet.pos)
            if (
                self.boss.can_damage_planet
                and boss_distance <= self.boss.radius + self.planet.radius
            ):
                absorbed, hp_damage = self.planet.take_damage(self.boss.damage_on_hit)
                self._on_planet_damage(absorbed, hp_damage)
                self.boss.alive = False

        # Atualiza bombas do boss
        if self.boss_bombs:
            for bomb in self.boss_bombs:
                bomb.update(dt)
                if bomb.exploded:
                    self.effects.append(
                        ExplosionEffect(center=bomb.pos, max_radius=bomb.explosion_radius)
                    )
                    self.particle_system.emit_explosion(bomb.pos)
                    if bomb.pos.distance_to(self.planet.pos) <= (
                        bomb.explosion_radius + self.planet.radius
                    ):
                        absorbed, hp_damage = self.planet.take_damage(bomb.damage)
                        self._on_planet_damage(absorbed, hp_damage)
            self.boss_bombs = [bomb for bomb in self.boss_bombs if bomb.alive]

        # Trilhas simples dos inimigos (thrusters)
        self.trail_timer += dt
        if self.trail_timer >= 0.06:
            self.trail_timer -= 0.06
            for enemy in self.enemies:
                if not enemy.alive:
                    continue
                self.particle_system.emit_trail(
                    enemy.pos, enemy.vel, count=1, color=self._trail_color(enemy)
                )
            if self.boss is not None and self.boss.alive:
                self.particle_system.emit_trail(
                    self.boss.pos, self.boss.vel, count=2, color=(200, 120, 120)
                )

        # Armas ofensivas baseadas em slots (machinegun / laser)
        target_list = self.enemies[:]
        if self.boss is not None and self.boss.alive:
            target_list.append(self.boss)

        damage_bonus = max(0, self.planet.projectile_damage - 6)
        mg_cooldown = self.planet.machinegun_cooldown
        self.turret_system.update(
            dt,
            self.slot_system,
            target_list,
            self.projectiles,
            self.effects,
            mg_cooldown,
            damage_bonus,
            self._on_enemy_damage,
        )

        # Atualiza projeteis
        for projectile in self.projectiles:
            projectile.update(dt)

        # Colisoes entre projeteis e inimigos
        combat_targets = self.enemies[:]
        if self.boss is not None and self.boss.alive:
            combat_targets.append(self.boss)
        CombatSystem.handle_projectiles_vs_enemies(
            self.projectiles, combat_targets, self._on_enemy_damage
        )
        CombatSystem.handle_projectiles_vs_planet(
            self.projectiles, self.planet, self._on_planet_damage
        )

        # Processa mortes (pontos e chain reaction) uma vez por inimigo
        if self.chain_count > 0:
            chain_radius = 60 + (self.chain_count - 1) * 12
            chain_damage = 22 + (self.chain_count - 1) * 6
        else:
            chain_radius = 0
            chain_damage = 0

        processed_new = True
        while processed_new:
            processed_new = False
            for enemy in self.enemies:
                if enemy.alive or enemy.death_processed:
                    continue
                enemy.death_processed = True
                base_points = self.drop_system.points_for_enemy(enemy)
                mult = getattr(enemy, "drop_mult", 1.0)
                self.coins += int(base_points * mult)
                self.scrap += int(
                    self.drop_system.scrap_for_enemy(enemy) * self.difficulty.drop_mult
                )
                if self.chain_count > 0:
                    self.effects.append(
                        ExplosionEffect(center=enemy.pos, max_radius=chain_radius)
                    )
                    self.particle_system.emit_explosion(enemy.pos)
                    CombatSystem.apply_aoe(
                        enemy.pos,
                        chain_radius,
                        chain_damage,
                        self.enemies,
                        self._on_enemy_damage,
                    )
                processed_new = True

        if self.boss is not None and not self.boss.alive and not self.boss.death_processed:
            self.boss.death_processed = True
            base_points = self.drop_system.points_for_enemy(self.boss)
            mult = getattr(self.boss, "drop_mult", 1.0)
            self.coins += int(base_points * mult)
            self.scrap += int(self.drop_system.scrap_for_enemy(self.boss) * self.difficulty.drop_mult)

        # Remove inimigos mortos
        self.enemies = [enemy for enemy in self.enemies if enemy.alive]
        self.projectiles = [p for p in self.projectiles if p.alive]

        # Atualiza efeitos e remove expirados
        for effect in self.effects:
            effect.update(dt)
        self.effects = [effect for effect in self.effects if effect.alive]

        for text in self.floating_texts:
            text.update(dt)
        self.floating_texts = [text for text in self.floating_texts if text.alive]

        # Boss derrotado -> recompensa e fim da wave
        if self.boss is not None and not self.boss.alive:
            boss_wave = self.wave_system.wave_number
            self.boss = None
            self.wave_system.boss_defeated()
            unlocked = self.unlock_system.unlock_for_wave(boss_wave)
            for _, unit_id in unlocked:
                name = self._unit_display_name(unit_id)
                self.toast_manager.toast(f"Desbloqueado: {name}")
            if self.slot_upgrades < self.SLOT_UPGRADES_MAX:
                self.reward_overlay.open()
                self._exit_equip_pause()
            else:
                self.between_waves_timer = self.between_waves_duration
                self.autosave(force=True)

        # Timer entre waves (inicia apos recompensa)
        # (Processado no inicio do update)

        # Game over se HP do planeta zerar
        if self.planet.hp <= 0:
            self.game_over = True
            if not self.score_saved:
                player_name = getattr(self.game, "player_name", "") or "Player"
                difficulty = getattr(self.game, "difficulty_id", "normal")
                save_score(
                    player_name,
                    self.coins,
                    self.wave_system.wave_number,
                    difficulty,
                )
                self.score_saved = True
            if not self.game_over_overlay.active:
                self.game_over_overlay.open(self.coins, self.wave_system.wave_number)

    def draw(self, surface) -> None:
        world = self.world_surface
        world.fill(BLACK)

        # Particulas
        self.particle_system.draw(world)

        # Planeta no centro da tela
        self.planet.draw(world)

        # Slots orbitais
        self.slot_system.draw(world)

        # Minas
        self.mine_system.draw(world)

        # Inimigos
        for enemy in self.enemies:
            enemy.draw(world)

        # Boss
        if self.boss is not None and self.boss.alive:
            self.boss.draw(world)

        # Projeteis
        for projectile in self.projectiles:
            projectile.draw(world)

        # Bombas do boss
        for bomb in self.boss_bombs:
            bomb.draw(world)

        # Efeitos
        for effect in self.effects:
            effect.draw(world)

        # Floating texts
        for text in self.floating_texts:
            text.draw(world, self.floating_font)

        scaled_w = max(1, int(WIDTH * self.zoom))
        scaled_h = max(1, int(HEIGHT * self.zoom))
        scaled = pygame.transform.smoothscale(world, (scaled_w, scaled_h))
        offset_x = (WIDTH - scaled_w) // 2
        offset_y = (HEIGHT - scaled_h) // 2
        surface.fill(BLACK)
        surface.blit(scaled, (offset_x, offset_y))

        # HUD minima
        self._draw_minimal_hud(surface)
        self._draw_guide_panel(surface)

        # Painel de detalhes (toggle TAB)
        if self.show_debug_panel:
            self._draw_debug_panel(surface)

        # Barra de habilidades
        self._update_skill_button_state()
        self.skill_bar_panel.draw(surface)
        for button in self.skill_buttons:
            button.draw(surface)
        self._draw_skill_tooltip(surface)
        # Barra de HP simples no topo central para clareza
        bar_w = 300
        bar_h = 16
        bar_x = (WIDTH - bar_w) // 2
        bar_y = 20
        pygame.draw.rect(surface, RED, (bar_x, bar_y, bar_w, bar_h))
        hp_ratio = self.planet.hp / self.planet.max_hp if self.planet.max_hp > 0 else 0
        pygame.draw.rect(surface, GREEN, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))
        pygame.draw.rect(surface, GRAY, (bar_x, bar_y, bar_w, bar_h), 2)

        # Texto de game over
        if self.game_over:
            self.game_over_overlay.draw(surface)
            return

        if self.wave_system.between_waves and not self.reward_overlay.active:
            self.upgrade_overlay.draw(surface)

        if self.wave_system.pre_boss:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 120))
            surface.blit(overlay, (0, 0))
            msg = self.hud_font.render("CHEFAO CHEGANDO...", True, theme.UI_COLORS["text"])
            rect = msg.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 80))
            surface.blit(msg, rect)

        if self.paused_for_equip:
            self._draw_equip_overlay(surface)

        if self.reward_overlay.active:
            self.reward_overlay.draw(surface)

        if self.pause_menu.active:
            self.pause_menu.draw(surface)

        if self.settings_overlay.active:
            self.settings_overlay.draw(surface)

        self.toast_manager.draw(surface)
        self._draw_crosshair(surface)

    def _random_edge_position(self) -> pygame.Vector2:
        """Retorna uma posicao aleatoria em alguma borda da tela."""
        side = random.choice(["top", "bottom", "left", "right"])
        if side == "top":
            return pygame.Vector2(random.uniform(0, WIDTH), -30)
        if side == "bottom":
            return pygame.Vector2(random.uniform(0, WIDTH), HEIGHT + 30)
        if side == "left":
            return pygame.Vector2(-30, random.uniform(0, HEIGHT))
        return pygame.Vector2(WIDTH + 30, random.uniform(0, HEIGHT))

    def _spawn_boss(self) -> None:
        """Cria o boss ao final da wave."""
        pos = self._random_edge_position()
        base_hp = 320
        base_damage = 25
        hp = int(base_hp * self.difficulty.enemy_hp_mult)
        damage = int(base_damage * self.difficulty.enemy_damage_effective)
        player_power = self._estimate_player_power()
        self.boss = Boss(
            pos=pos,
            hp=hp,
            damage_on_hit=damage,
            wave_number=self.wave_system.wave_number,
            player_power=player_power,
        )
        self.boss.projectile_damage_mult = 1.0
        self.wave_system.start_boss()
        self._trigger_zoom_punch(1.09, 0.25)

    def _count_equipped_slots(self) -> dict:
        counts = {"offensive": 0, "defensive": 0, "passive": 0}
        for slot in self.slot_system.slots:
            if slot.equipped:
                counts[slot.kind] += 1
        return counts

    def _estimate_player_power(self) -> float:
        offensive = 0
        defensive = 0
        passive = 0
        sum_levels_off = 0
        for slot in self.slot_system.slots:
            unit_id, level = self._slot_equip_info(slot)
            if not unit_id:
                continue
            if slot.kind == "offensive":
                offensive += 1
                sum_levels_off += int(level)
            elif slot.kind == "defensive":
                defensive += 1
            elif slot.kind == "passive":
                passive += 1
        power = offensive * 1.3 + sum_levels_off * 0.6 + defensive * 0.7 + passive * 0.4
        return min(10.0, power)

    def _count_equipped_unit(self, unit_id: str, kind: str | None = None) -> int:
        total = 0
        for slot in self.slot_system.slots:
            equipped_id, _ = self._slot_equip_info(slot)
            if equipped_id != unit_id:
                continue
            if kind is None or slot.kind == kind:
                total += 1
        return total

    def _get_threat_direction(self) -> pygame.Vector2 | None:
        soma = pygame.Vector2(0, 0)
        count = 0
        for slot in self.slot_system.slots:
            if slot.kind != "offensive" or not slot.equipped:
                continue
            v = slot.pos - self.planet.pos
            if v.length_squared() > 0:
                soma += v.normalize()
                count += 1
        if count == 0 or soma.length_squared() == 0:
            return None
        return soma.normalize()

    def _kind_label(self, kind: str | None) -> str:
        if kind == "offensive":
            return "ofensivo"
        if kind == "defensive":
            return "defensivo"
        if kind == "passive":
            return "passivo"
        return "?"

    def _equip_key_map(self, kind: str) -> dict:
        if kind == "offensive":
            return {
                pygame.K_q: "laser",
                pygame.K_w: "machinegun",
                pygame.K_e: "bomb",
                pygame.K_r: "nuke",
            }
        if kind == "defensive":
            return {
                pygame.K_a: "shield",
                pygame.K_s: "mines",
                pygame.K_d: "chain_reaction",
            }
        if kind == "passive":
            return {
                pygame.K_z: "radar",
                pygame.K_x: "revitalization",
            }
        return {}

    def _prompt_for_kind(self, kind: str) -> str:
        if kind == "offensive":
            return f"Escolha: Q Laser | W Machinegun | E Bomb | R Nuke  (Nivel {self.selected_level})"
        if kind == "defensive":
            return f"Escolha: A Shield | S Mines | D Chain Reaction  (Nivel {self.selected_level})"
        if kind == "passive":
            return f"Escolha: Z Radar | X Revitalization  (Nivel {self.selected_level})"
        return ""

    def _draw_equip_overlay(self, surface) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        if self.selected_slot_for_equip is None:
            return

        slot = self.selected_slot_for_equip
        slot_center = self._world_to_screen(slot.pos)
        pygame.draw.circle(
            surface,
            WHITE,
            slot_center,
            int((slot.radius + 8) * self.zoom),
            3,
        )

        tipo = self._kind_label(slot.kind)
        title = f"EQUIPAR SLOT {tipo.upper()} #{slot.index + 1}"
        label = self.game.hud.font.render(title, True, theme.UI_COLORS["text"])
        rect = label.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120))
        surface.blit(label, rect)

        prompt = self.equip_prompt_text
        if prompt:
            label = self.game.hud.font.render(prompt, True, theme.UI_COLORS["text"])
            rect = label.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 80))
            surface.blit(label, rect)

        cancel = "ESC cancela"
        label = self.game.hud.font.render(cancel, True, theme.UI_COLORS["text"])
        rect = label.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
        surface.blit(label, rect)

    def _draw_crosshair(self, surface) -> None:
        mouse_pos = pygame.mouse.get_pos()
        x, y = mouse_pos
        color = theme.UI_COLORS["text"]
        pygame.draw.circle(surface, color, (x, y), 6, 1)
        pygame.draw.line(surface, color, (x - 10, y), (x - 2, y), 1)
        pygame.draw.line(surface, color, (x + 2, y), (x + 10, y), 1)
        pygame.draw.line(surface, color, (x, y - 10), (x, y - 2), 1)
        pygame.draw.line(surface, color, (x, y + 2), (x, y + 10), 1)

    def on_resolution_change(self, width: int, height: int) -> None:
        old_center = self.planet.pos.copy()
        new_center = pygame.Vector2(width // 2, height // 2)
        delta = new_center - old_center

        self.planet.pos = new_center
        for enemy in self.enemies:
            enemy.pos += delta
        for projectile in self.projectiles:
            projectile.pos += delta
        for effect in self.effects:
            if hasattr(effect, "center"):
                effect.center += delta
            if hasattr(effect, "start"):
                effect.start += delta
            if hasattr(effect, "end"):
                effect.end += delta
        for text in self.floating_texts:
            text.pos += delta
        if self.boss is not None:
            self.boss.pos += delta
        for particle in self.particle_system.particles:
            particle.pos += delta

        self.world_surface = pygame.Surface((width, height))
        self.wave_system.set_bounds(width, height, self.planet.pos)

        self.slot_system.set_center(self.planet.pos)
        self.slot_system.rebuild(self.slot_capacity, preserve_equipped=True)
        self.mine_system.rebuild_from_slots(self.slot_system)

        self.hud_panel.rect = get_hud_rect(width, height)
        self.hp_bar.rect = pygame.Rect(self.hud_panel.rect.x + 12, self.hud_panel.rect.y + 28, 224, 12)
        self.shield_bar.rect = pygame.Rect(self.hud_panel.rect.x + 12, self.hud_panel.rect.y + 48, 224, 8)
        self.skill_bar_panel.rect = pygame.Rect(0, height - 78, width, 78)
        self._build_skill_buttons()
        self.guide_panel.rect = get_side_guide_rect(width, height)

        self.reward_overlay.refresh_layout()
        self.upgrade_overlay.refresh_layout()
        self.game_over_overlay.refresh_layout()
        self.pause_menu.refresh_layout()
        self.settings_overlay.refresh_layout()

    def _get_zoom_offset(self) -> tuple[int, int, int, int]:
        scaled_w = max(1, int(WIDTH * self.zoom))
        scaled_h = max(1, int(HEIGHT * self.zoom))
        offset_x = (WIDTH - scaled_w) // 2
        offset_y = (HEIGHT - scaled_h) // 2
        return offset_x, offset_y, scaled_w, scaled_h

    def _screen_to_world(self, pos) -> pygame.Vector2:
        offset_x, offset_y, _, _ = self._get_zoom_offset()
        return pygame.Vector2(
            (pos[0] - offset_x) / self.zoom,
            (pos[1] - offset_y) / self.zoom,
        )

    def _world_to_screen(self, pos: pygame.Vector2) -> tuple[int, int]:
        offset_x, offset_y, _, _ = self._get_zoom_offset()
        return (
            int(pos.x * self.zoom + offset_x),
            int(pos.y * self.zoom + offset_y),
        )

    def _trigger_zoom_punch(self, target: float, duration: float) -> None:
        if target > self.zoom_target:
            self.zoom_target = target
        self.zoom_timer = max(self.zoom_timer, duration)

    def _trail_color(self, enemy: Enemy) -> tuple[int, int, int]:
        kind = getattr(enemy, "enemy_type", "kamikaze")
        if kind == "shooter":
            return (200, 140, 90)
        if kind == "healer":
            return (120, 200, 140)
        if kind == "mp_diver":
            return (120, 160, 220)
        return (190, 110, 110)

    def _draw_minimal_hud(self, surface) -> None:
        self.hud_panel.draw(surface)

        hp_ratio = self.planet.hp / self.planet.max_hp if self.planet.max_hp > 0 else 0.0
        self.hp_bar.value = max(0.0, min(1.0, hp_ratio))
        self.hp_bar.draw(surface)

        base_x = self.hud_panel.rect.x + 12
        base_y = self.hud_panel.rect.y + 8
        hp_text = self.hud_font.render(
            f"HP {int(self.planet.hp)}/{self.planet.max_hp}", True, WHITE
        )
        surface.blit(hp_text, (base_x, base_y))

        y_info = self.hud_panel.rect.y + 68
        if self.planet.shield_max > 0:
            shield_ratio = (
                self.planet.shield_hp / self.planet.shield_max
                if self.planet.shield_max > 0
                else 0.0
            )
            self.shield_bar.fill_color = self.planet.shield_color
            self.shield_bar.value = max(0.0, min(1.0, shield_ratio))
            self.shield_bar.draw(surface)
            y_info = self.hud_panel.rect.y + 78

        wave_text = self.hud_font.render(
            f"Wave {self.wave_system.wave_number}", True, WHITE
        )
        surface.blit(wave_text, (base_x, y_info))
        points_text = self.hud_font.render(f"Moedas {self.coins}", True, WHITE)
        surface.blit(points_text, (base_x, y_info + 20))
        scrap_text = self.hud_font.render(f"Sucata {self.scrap}", True, WHITE)
        surface.blit(scrap_text, (base_x, y_info + 40))
        if self.bomb_timer <= 0:
            bomb_label = "Bomba: OK"
        else:
            bomb_label = f"Bomba: {self.bomb_timer:0.1f}s"
        bomb_text = self.hud_font.render(bomb_label, True, WHITE)
        surface.blit(bomb_text, (base_x, y_info + 60))

    def _update_guide_tip(self, dt: float) -> None:
        if not self.tips:
            return
        self.tip_timer += dt
        if self.tip_timer >= self.tip_interval:
            self.tip_timer = 0.0
            self.tip_index = (self.tip_index + 1) % len(self.tips)

    def _draw_guide_panel(self, surface) -> None:
        self.guide_panel.draw(surface)
        x = self.guide_panel.rect.x + 12
        y = self.guide_panel.rect.y + 12
        title = self.guide_font.render("GUIA", True, theme.UI_COLORS["text"])
        surface.blit(title, (x, y))
        y += 22

        next_unlock = self.unlock_system.get_next_unlock()
        if next_unlock:
            unit_name = self._unit_display_name(next_unlock["unit"])
            wave = next_unlock["wave"]
            text = f"Prox: {unit_name} (Wave {wave} Boss)"
        else:
            text = "Prox: tudo desbloqueado"
        label = self.guide_font.render(text, True, theme.UI_COLORS["text"])
        surface.blit(label, (x, y))
        y += 22

        if self.tips:
            tip = self.tips[self.tip_index]
            tip_label = self.guide_font.render(
                f"Dica: {tip}", True, theme.UI_COLORS["text"]
            )
            surface.blit(tip_label, (x, y))
            y += 22

        wave_info = self.guide_font.render(
            f"Target: {self.wave_system.current_total_target} | Start: {self.wave_system.current_start_quota}",
            True,
            theme.UI_COLORS["text"],
        )
        surface.blit(wave_info, (x, y))
        y += 20

        diff_label = self.guide_font.render(
            f"Dificuldade: {self.difficulty.label}", True, theme.UI_COLORS["text"]
        )
        surface.blit(diff_label, (x, y))
        y += 20

        if self.last_clicked_slot is not None and self.last_clicked_slot.locked_until_wave_end:
            locked_label = self.guide_font.render(
                "Travado ate fim da wave", True, theme.UI_COLORS["text"]
            )
            surface.blit(locked_label, (x, y))
            y += 20

        if self.selected_unit_id:
            label = self._unit_display_name(self.selected_unit_id)
            sel = self.guide_font.render(
                f"Selecionado: {label} L{self.selected_level}", True, theme.UI_COLORS["text"]
            )
            surface.blit(sel, (x, y))

    def _unit_display_name(self, unit_id: str) -> str:
        for catalog in (OFFENSIVE_UNITS, DEFENSIVE_UNITS, PASSIVE_UNITS):
            if unit_id in catalog:
                name = catalog[unit_id].get("name")
                if name:
                    return str(name).upper()
        return str(unit_id).upper()

    def _shield_value_for_level(self, level: int) -> float:
        level_def = self._shield_level_def(level)
        stats = level_def.get("stats", {})
        return float(stats.get("shield_per_slot", 60.0))

    def _shield_regen_for_level(self, level: int) -> float:
        level_def = self._shield_level_def(level)
        stats = level_def.get("stats", {})
        return float(stats.get("regen_between", 80.0))

    def _shield_layers_for_level(self, level: int) -> int:
        level_def = self._shield_level_def(level)
        stats = level_def.get("stats", {})
        return int(stats.get("layers", 1))

    def _shield_color_for_level(self, level: int) -> tuple[int, int, int]:
        level_def = self._shield_level_def(level)
        style = level_def.get("style", {})
        return tuple(style.get("ring_color", COLOR_SHIELD_ABSORB))

    def _shield_level_def(self, level: int) -> dict:
        unit = DEFENSIVE_UNITS.get("shield", {})
        levels = unit.get("levels", {})
        return levels.get(int(level)) or levels.get(1) or {}

    def _revital_regen_for_level(self, level: int) -> float:
        unit = PASSIVE_UNITS.get("revitalization", {})
        levels = unit.get("levels", {})
        level_def = levels.get(int(level)) or levels.get(1) or {}
        stats = level_def.get("stats", {})
        return float(stats.get("regen", 4.0))

    def _unlock_level3_slots(self) -> None:
        for slot in self.slot_system.slots:
            slot.locked_until_wave_end = False

    def _draw_skill_tooltip(self, surface) -> None:
        hovered = None
        for button in self.skill_buttons:
            if getattr(button, "_locked", False) and button.hovered:
                hovered = button
                break
        if hovered is None:
            return

        wave = getattr(hovered, "_unlock_wave", None)
        if wave is None:
            text = "Bloqueado"
        else:
            text = f"Bloqueado - apos wave {wave}"

        mouse_x, mouse_y = pygame.mouse.get_pos()
        padding = 8
        label = self.hud_font.render(text, True, WHITE)
        width = label.get_width() + padding * 2
        height = label.get_height() + padding * 2
        rect = pygame.Rect(mouse_x + 14, mouse_y - height - 8, width, height)
        panel = Panel(rect, color=(0, 0, 0), alpha=190, border_width=2)
        panel.draw(surface)
        surface.blit(label, (rect.x + padding, rect.y + padding))

    def _draw_debug_panel(self, surface) -> None:
        scalars = self.wave_system.wave_scalars
        equipped_counts = self._count_equipped_slots()
        type_counts = self._count_enemies_by_type()
        mg_slots = self._count_equipped_unit("machinegun", "offensive")
        laser_slots = self._count_equipped_unit("laser", "offensive")
        mines_count = self._count_equipped_unit("mines", "defensive")
        lines = [
            f"Wave: {self.wave_system.current_wave_name}",
            f"Diff hp x{scalars['hp_mult']:.2f} spd x{scalars['speed_mult']:.2f} dmg x{scalars['damage_mult']:.2f}",
            f"Slots cap: Of {self.slot_capacity['offensive']} | Def {self.slot_capacity['defensive']} | Pass {self.slot_capacity['passive']}",
            f"Slots eq: Of {equipped_counts['offensive']} | Def {equipped_counts['defensive']} | Pass {equipped_counts['passive']}",
            f"MG {mg_slots} | Laser {laser_slots} | Chain {'ON' if self.chain_count > 0 else 'OFF'} | Minas {mines_count}",
            f"Tipos: K {type_counts['kamikaze']} | S {type_counts['shooter']} | H {type_counts['healer']} | MP {type_counts['mp_diver']}",
        ]

        padding = 10
        line_h = 20
        width = 360
        height = padding * 2 + line_h * len(lines)
        rect = pygame.Rect(WIDTH - width - 16, 12, width, height)
        panel = Panel(rect, color=(0, 0, 0), alpha=170)
        panel.draw(surface)
        y = rect.y + padding
        for line in lines:
            label = self.hud_font.render(line, True, WHITE)
            surface.blit(label, (rect.x + padding, y))
            y += line_h


class Game:
    """Classe principal do jogo com loop FPS fixo e gerenciamento de cenas."""

    def __init__(self) -> None:
        self.config = load_config()
        theme.init_fonts()
        resolution = self.config.get("resolution", [WIDTH, HEIGHT])
        if isinstance(resolution, (list, tuple)) and len(resolution) == 2:
            self._update_dimensions(int(resolution[0]), int(resolution[1]))
        flags = pygame.FULLSCREEN if self.config.get("fullscreen", False) else 0
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.input_state = InputState()
        self.running = True
        self.player_name = ""
        self.difficulty_id = "normal"
        self.audio_master = int(self.config.get("master", 100))
        self.audio_music = int(self.config.get("music", 60))
        self.audio_sfx = int(self.config.get("sfx", 80))

        self.font = theme.FONT_MED
        self.hud = HUD(self.font)
        self.apply_audio_settings(self.audio_master, self.audio_music, self.audio_sfx)

        self.scenes = {
            "MainMenuScene": MainMenuScene(self),
            "GuideScene": GuideScene(self),
            "ScoreScene": ScoreScene(self),
            "NickScene": NickScene(self),
        }
        self.current_scene = self.scenes["MainMenuScene"]
        self.current_scene.on_enter()

    def switch_scene(self, name: str) -> None:
        if name not in self.scenes:
            return
        self.current_scene.on_exit()
        self.current_scene = self.scenes[name]
        self.current_scene.on_enter()

    def apply_video_settings(self, resolution: tuple[int, int], fullscreen: bool) -> None:
        width, height = int(resolution[0]), int(resolution[1])
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode((width, height), flags)
        self._update_dimensions(width, height)
        self.config["resolution"] = [width, height]
        self.config["fullscreen"] = bool(fullscreen)
        save_config(self.config)
        self._refresh_scene_layouts(width, height)

    def apply_audio_settings(self, master: int, music: int, sfx: int) -> None:
        self.audio_master = int(max(0, min(100, master)))
        self.audio_music = int(max(0, min(100, music)))
        self.audio_sfx = int(max(0, min(100, sfx)))
        self.config["master"] = self.audio_master
        self.config["music"] = self.audio_music
        self.config["sfx"] = self.audio_sfx
        if pygame.mixer.get_init():
            volume = (self.audio_master / 100.0) * (self.audio_music / 100.0)
            pygame.mixer.music.set_volume(volume)

    def _update_dimensions(self, width: int, height: int) -> None:
        import settings as settings_module

        settings_module.WIDTH = int(width)
        settings_module.HEIGHT = int(height)
        global WIDTH, HEIGHT
        WIDTH = int(width)
        HEIGHT = int(height)

    def _refresh_scene_layouts(self, width: int, height: int) -> None:
        for scene in self.scenes.values():
            if hasattr(scene, "on_resolution_change"):
                scene.on_resolution_change(width, height)

    def start_game(self, force: bool = False) -> None:
        if not force and not self.player_name:
            self.switch_scene("NickScene")
            return
        self.current_scene.on_exit()
        self.scenes["GameplayScene"] = GameplayScene(self, self.difficulty_id)
        self.current_scene = self.scenes["GameplayScene"]
        self.current_scene.on_enter()

    def start_game_from_state(self, state: dict) -> None:
        if not isinstance(state, dict):
            return
        self.player_name = state.get("player_name", "") or self.player_name
        self.difficulty_id = state.get("difficulty_id", self.difficulty_id)
        self.current_scene.on_exit()
        self.scenes["GameplayScene"] = GameplayScene(self, self.difficulty_id)
        self.current_scene = self.scenes["GameplayScene"]
        self.current_scene.on_enter()
        if hasattr(self.current_scene, "import_state"):
            self.current_scene.import_state(state, force_between_waves=True)

    def run(self) -> None:
        """Loop principal: eventos -> update(dt) -> draw()."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                self.input_state.handle_event(event)
                self.current_scene.handle_event(event)

            if self.input_state.quit_requested:
                self.running = False
                continue

            self.current_scene.update(dt)
            self.current_scene.draw(self.screen)
            pygame.display.flip()
