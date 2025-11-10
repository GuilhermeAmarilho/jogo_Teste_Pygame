import esper
from ecs.components import Position, CircleCollider, PlayerTag
from config import WIDTH, HEIGHT

# Limitador para obstáculos
class ClampSystem(esper.Processor):
    def process(self, dt: float):
        for ent, (pos, col, _player) in esper.get_components(Position, CircleCollider, PlayerTag):
            r = col.r
            pos.x = max(r, min(WIDTH - r, pos.x))
            pos.y = max(r, min(HEIGHT - r, pos.y))
