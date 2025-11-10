import pygame, esper, math
from ecs.components import GameState, PlayerTag, Position, Shooter, Velocity, CircleCollider, BulletTag, EnemyTag, Score, RenderCircle
from config import HEIGHT, WIDTH, BULLET_COLOR, BULLET_RADIUS, BULLET_SPEED, SHOOT_LOCK

class InputSystem(esper.Processor):
    def __init__(self, sounds=None):
        super().__init__()
        self.sounds = sounds or {}

    def _reset_game(self):
        for _, (gs,) in esper.get_components(GameState):
            gs.running = True
            gs.lose = False
            gs.win  = False

        # remove RenderCircle do filtro
        for ent, (pos, vel, _col, _player) in esper.get_components(
            Position, Velocity, CircleCollider, PlayerTag
        ):
            pos.x = WIDTH / 2
            pos.y = HEIGHT - 80
            vel.vx = 0.0
            vel.vy = 0.0

        for _, (sc,) in esper.get_components(Score):
            sc.value = 0

        for ent, (_,) in esper.get_components(EnemyTag):
            esper.delete_entity(ent)
        for ent, (_,) in esper.get_components(BulletTag):
            esper.delete_entity(ent)


    def process(self, dt: float):
        keys = pygame.key.get_pressed()

        # estado do jogo
        running = True
        for _, (gs,) in esper.get_components(GameState):
            running = gs.running
            break

        # pausado: só aceita R
        if not running:
            if keys[pygame.K_r]:
                self._reset_game()
            return

        for ent, (pos, vel, shooter, _player) in esper.get_components(Position, Velocity, Shooter, PlayerTag):
            # timers
            shooter.timer -= dt
            shooter.lock_timer = max(0.0, shooter.lock_timer - dt)

            # --- MOVIMENTO (WASD) ---
            if shooter.lock_timer > 0.0:
                # travado durante a microanimação do tiro
                vel.vx = 0.0
                vel.vy = 0.0
            else:
                vx = 0.0
                vy = 0.0
                if keys[pygame.K_a]: vx -= 200.0
                if keys[pygame.K_d]: vx += 200.0
                if keys[pygame.K_w]: vy -= 200.0
                if keys[pygame.K_s]: vy += 200.0
                vel.vx, vel.vy = vx, vy

                # se está se movendo (e não atirando), atualiza ângulo pelo movimento
                if abs(vx) > 1e-3 or abs(vy) > 1e-3:
                    shooter.last_angle = -math.degrees(math.atan2(vx, -vy))

            # --- TIRO (setas, estilo Isaac) ---
            dirx = 0
            diry = 0
            if keys[pygame.K_LEFT]:  dirx -= 1
            if keys[pygame.K_RIGHT]: dirx += 1
            if keys[pygame.K_UP]:    diry -= 1
            if keys[pygame.K_DOWN]:  diry += 1

            if (dirx != 0 or diry != 0) and shooter.timer <= 0.0 and shooter.lock_timer <= 0.0:
                shooter.timer = shooter.cooldown
                shooter.lock_timer = SHOOT_LOCK  # pequena "parada" do tiro

                # normaliza diagonal
                if dirx != 0 and diry != 0:
                    inv = 1 / math.sqrt(2)
                    ax, ay = dirx * inv, diry * inv
                else:
                    ax, ay = float(dirx), float(diry)

                # guarda direção e ângulo do tiro
                shooter.ax, shooter.ay = ax, ay
                shooter.last_angle = -math.degrees(math.atan2(ax, -ay))

                # cria a bala
                esper.create_entity(
                    Position(pos.x, pos.y - 22),
                    Velocity(ax * BULLET_SPEED, ay * BULLET_SPEED),
                    RenderCircle(radius=BULLET_RADIUS, color=BULLET_COLOR),
                    CircleCollider(r=BULLET_RADIUS),
                    BulletTag()
                )

                # som do tiro
                s = self.sounds.get("tiro")
                if s:
                    try:
                        s.play()
                    except:
                        pass
