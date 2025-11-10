import esper
from config import HEIGHT, WIDTH
from ecs.components import PlayerTag, Position, RenderCircle

# Limpando inimigos que já foram
class CleanupSystem(esper.Processor):
    def process(self, dt: float):
        for ent, (pos, rend) in esper.get_components(Position, RenderCircle):
            # não remover o jogador
            if esper.has_component(ent, PlayerTag):
                continue
            r = rend.radius
            off = (
                pos.y > HEIGHT + r + 10 or
                pos.y < -r - 10 or
                pos.x < -r - 10 or
                pos.x > WIDTH + r + 10
            )
            if off:
                esper.delete_entity(ent)