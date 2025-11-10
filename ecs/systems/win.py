import esper
from ecs.systems.movement import _game_is_running
from ecs.components import Score, GameState
from config import WIN_SCORE

# Marcando a vitória
class WinSystem(esper.Processor):
    def process(self, dt: float):
        # só verifica vitória enquanto o jogo roda
        if not _game_is_running():
            return
        # checa pontuação
        for _, (sc,) in esper.get_components(Score):
            if sc.value >= WIN_SCORE:
                for _, (gs,) in esper.get_components(GameState):
                    gs.running = False
                    gs.win = True
                break
