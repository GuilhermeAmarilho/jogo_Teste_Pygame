import esper
from config import ENEMY_SPEED_MAX, ENEMY_SPEED_MIN
from ecs.components import Position, PlayerTag, Velocity, EnemyTag
from ecs.systems.movement import _game_is_running

class EnemyHomingSystem(esper.Processor):
    def __init__(self, turn_smooth: float = 1.0):
        super().__init__()
        # turn_smooth ∈ (0,1] define o "quão rápido" alinha (1.0 = instantâneo)
        self.turn_smooth = turn_smooth

    def process(self, dt: float):
        if not _game_is_running():
            return

        # pega a posição do player (assumindo um só)
        players = list(esper.get_components(Position, PlayerTag))
        if not players:
            return
        _, (p_pos, _ptag) = players[0]

        for ent, (pos, vel, _etag) in esper.get_components(Position, Velocity, EnemyTag):
            # velocidade atual (magnitude)
            speed = (vel.vx**2 + vel.vy**2) ** 0.5
            if speed <= 1e-6:
                # se por acaso veio 0 (não deve), dá um padrão
                speed = (ENEMY_SPEED_MIN + ENEMY_SPEED_MAX) * 0.5

            # vetor direção até o player
            dx = p_pos.x - pos.x
            dy = p_pos.y - pos.y
            norm = (dx*dx + dy*dy) ** 0.5
            if norm <= 1e-6:
                continue

            nx, ny = dx / norm, dy / norm

            # alinhar a velocidade para olhar o player
            # (instantâneo)
            target_vx = nx * speed
            target_vy = ny * speed

            if self.turn_smooth >= 1.0:
                vel.vx, vel.vy = target_vx, target_vy
            else:
                # suavizado (lerp) se quiser curvas mais suaves
                a = min(1.0, self.turn_smooth * dt * 60.0)
                vel.vx = vel.vx + (target_vx - vel.vx) * a
                vel.vy = vel.vy + (target_vy - vel.vy) * a
