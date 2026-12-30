import pygame

from core.game import Game


def main() -> None:
    # Inicializa o Pygame e executa o loop principal do jogo
    pygame.init()
    game = Game()
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()
