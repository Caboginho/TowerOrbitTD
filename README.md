# Tower Orbit TD

Tower defense em Python/Pygame no qual o jogador protege um planeta contra ondas de inimigos e chefes. A partida permite combinar unidades ofensivas, defensivas e passivas, configurar slots, escolher dificuldade, salvar e retomar o progresso e consultar pontuações.

## Requisitos

- Python 3.11 ou superior.
- Windows, Linux ou macOS com suporte gráfico SDL.

## Instalação e execução no Windows

Abra o PowerShell nesta pasta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Depois da instalação, também pode iniciar com `run.bat`.

No Linux ou macOS, crie o ambiente com `python3 -m venv .venv`, instale por `.venv/bin/python -m pip install -r requirements.txt` e inicie com `.venv/bin/python main.py`.

## Como jogar

No menu, use as setas e Enter ou clique nos botões. Abra **Guia** para ver os controles dentro do jogo.

- Mouse: selecionar slots, posicionar unidades e interagir com menus.
- Q/W/E/R: unidades ofensivas.
- A/S/D: unidades defensivas.
- Z/X: unidades passivas.
- Espaço: usar a bomba quando estiver recarregada.
- Esc: voltar ou abrir o menu de pausa, conforme a tela.

Os slots equipados ativam suas unidades automaticamente. Depois das ondas e chefes, use as fases de melhoria para fortalecer a defesa. Configurações, pontuações e partida salva ficam nos arquivos JSON da pasta do projeto.

## Estrutura

`core/` controla a janela, cenas e interface; `entities/` contém planeta, inimigos e projéteis; `systems/` implementa ondas, combate, melhorias, placar e salvamento; `content/` define unidades e ondas.

Os diagramas UML de casos de uso e componentes estão em [`docs/uml`](docs/uml/).
