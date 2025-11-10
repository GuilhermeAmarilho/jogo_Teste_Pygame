import esper
from ecs.components import GameState, Position, Velocity

def _game_is_running() -> bool:
    for _, (gs,) in esper.get_components(GameState):
        return gs.running
    return True  # fallback

# Usa os dados para fazer as alterações do mundo
class MovementSystem(esper.Processor):
    def process(self, dt: float):
        if not _game_is_running():
            return
        for ent, (pos, vel) in esper.get_components(Position, Velocity):
            pos.x += vel.vx * dt
            pos.y += vel.vy * dt