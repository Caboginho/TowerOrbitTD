class Scene:
    """Classe base de cena. Cada cena lida com sua logica e desenho."""

    def __init__(self, game):
        self.game = game

    def on_enter(self) -> None:
        """Chamado quando a cena se torna ativa."""
        return None

    def on_exit(self) -> None:
        """Chamado quando a cena e substituida."""
        return None

    def handle_event(self, event) -> None:
        """Processa um evento do pygame."""
        return None

    def update(self, dt: float) -> None:
        """Atualiza a cena com delta time em segundos."""
        return None

    def draw(self, surface) -> None:
        """Desenha a cena na superficie fornecida."""
        return None
