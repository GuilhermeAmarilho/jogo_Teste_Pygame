import sys
import pygame
import esper 
from dataclasses import dataclass
import random

# Guardam os dados, como o banco de dados interno
@dataclass
class Position:
    x: float
    y: float

@dataclass
class RenderCircle:
    radius: int
    color: tuple[int, int, int]

@dataclass
class Velocity:
    vx: float
    vy: float

@dataclass
class CircleCollider:
    r: int  # raio para colisão (pode ser igual ao do RenderCircle)

@dataclass
class GameState:
    running: bool = True
    lose: bool = False
    win: bool = False

@dataclass
class Shooter:
    cooldown: float = 0.25  # segundos entre tiros
    timer: float = 0.0      # conta regressiva

@dataclass
class Score:
    value: int = 0

class EnemyTag:
    pass

class PlayerTag:
    pass

class BulletTag:
    pass

WIDTH, HEIGHT = 800, 600
BG = (10, 12, 20)
ENEMY_SPAWN_INTERVAL = 0.8   # um a cada ~0.8s
ENEMY_SPEED_MIN = 80.0
ENEMY_SPEED_MAX = 160.0
BULLET_SPEED = 480.0
BULLET_RADIUS = 6
BULLET_COLOR = (230, 230, 90)
WIN_SCORE = 20 

def _game_is_running() -> bool:
    for _, (gs,) in esper.get_components(GameState):
        return gs.running
    return True  # fallback

def _reset_game():
    for _, (gs,) in esper.get_components(GameState):
        gs.running = True
        gs.lose = False
        gs.win  = False

    for ent, (pos, vel, _rend, _col, _player) in esper.get_components(
        Position, Velocity, RenderCircle, CircleCollider, PlayerTag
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


# Desenha o resultado na tela
class RenderSystem(esper.Processor):
    def __init__(self, screen):
        super().__init__()
        self.screen = screen
        self.font = pygame.font.SysFont("consolas", 22)

    def process(self, dt: float):
        self.screen.fill((10, 12, 20))

        # desenha todas as entidades (player, inimigos, balas)
        for ent, (pos, rend) in esper.get_components(Position, RenderCircle):
            pygame.draw.circle(self.screen, rend.color, (int(pos.x), int(pos.y)), rend.radius)

        # lê o estado do jogo
        running = True
        lose = False
        win = False
        for _, (gs,) in esper.get_components(GameState):
            running, lose, win = gs.running, gs.lose, getattr(gs, "win", False)
            break

        # mostra overlays dependendo do estado
        if not running and lose:
            m1 = self.font.render("GAME OVER", True, (240, 240, 240))
            m2 = self.font.render("Pressione R para reiniciar", True, (240, 240, 240))
            self.screen.blit(m1, (WIDTH//2 - m1.get_width()//2, HEIGHT//2 - 30))
            self.screen.blit(m2, (WIDTH//2 - m2.get_width()//2, HEIGHT//2 + 10))

        elif not running and win:
            m1 = self.font.render("VOCÊ VENCEU! :)", True, (240, 240, 240))
            m2 = self.font.render("Pressione R para jogar de novo", True, (240, 240, 240))
            self.screen.blit(m1, (WIDTH//2 - m1.get_width()//2, HEIGHT//2 - 30))
            self.screen.blit(m2, (WIDTH//2 - m2.get_width()//2, HEIGHT//2 + 10))

        else:
            hint = self.font.render(f"Score para vencer: {WIN_SCORE}", True, (200, 200, 200))
            self.screen.blit(hint, (10, 10))

        # desenha o HUD de pontuação
        score_value = 0
        for _, (sc,) in esper.get_components(Score):
            score_value = sc.value
            break

        hud = self.font.render(f"Score: {score_value}", True, (240, 240, 240))
        self.screen.blit(hud, (10, 35))

        pygame.display.flip()

# Usa os dados para fazer as alterações do mundo
class MovementSystem(esper.Processor):
    def process(self, dt: float):
        if not _game_is_running():
            return
        for ent, (pos, vel) in esper.get_components(Position, Velocity):
            pos.x += vel.vx * dt
            pos.y += vel.vy * dt

# Input do usuário
class InputSystem(esper.Processor):
    def process(self, dt: float):
        keys = pygame.key.get_pressed()

        # lê estado
        running = True
        for _, (gs,) in esper.get_components(GameState):
            running = gs.running
            break

        # se pausado: só aceita R para resetar
        if not running:
            if keys[pygame.K_r]:
                _reset_game()
            return

        # jogo rodando: mover e atirar só o player
        for ent, (pos, vel, shooter, _player) in esper.get_components(Position, Velocity, Shooter, PlayerTag):
            # movimento
            vel.vx = 0.0
            vel.vy = 0.0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                vel.vx = -200.0
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                vel.vx = 200.0
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                vel.vy = -200.0
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                vel.vy = 200.0

            # tiro (cooldown)
            shooter.timer -= dt
            if (keys[pygame.K_SPACE] or keys[pygame.K_RCTRL]) and shooter.timer <= 0.0:
                shooter.timer = shooter.cooldown
                # cria bala saindo um pouco acima do player
                esper.create_entity(
                    Position(pos.x, pos.y - 22),
                    Velocity(0.0, -BULLET_SPEED),
                    RenderCircle(radius=BULLET_RADIUS, color=BULLET_COLOR),
                    CircleCollider(r=BULLET_RADIUS),
                    BulletTag()
                )

# Limitador para obstáculos
class ClampSystem(esper.Processor):
    def process(self, dt: float):
        for ent, (pos, rend, _player) in esper.get_components(Position, RenderCircle, PlayerTag):
            r = rend.radius
            pos.x = max(r, min(WIDTH - r, pos.x))
            pos.y = max(r, min(HEIGHT - r, pos.y))

# Gerando inimigos aleatoriamente
class EnemySpawnSystem(esper.Processor):
    def __init__(self, interval: float = ENEMY_SPAWN_INTERVAL):
        super().__init__()
        self.interval = interval
        self.timer = 0.0

    def process(self, dt: float):
        if not _game_is_running():
            return
        self.timer -= dt
        if self.timer > 0.0:
            return

        # reseta o timer
        self.timer = self.interval

        # cria um inimigo descendo com velocidade aleatória
        x = random.randint(20, 780)
        y = -20
        speed = random.uniform(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)

        esper.create_entity(
            Position(x, y),
            Velocity(0.0, speed),
            RenderCircle(radius=16, color=(220, 80, 80)),
            CircleCollider(r=16),
            EnemyTag()
        )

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

# Sistema de colisão
class CollisionSystem(esper.Processor):
    def process(self, dt: float):
        # player × inimigo (game over)
        players = list(esper.get_components(Position, CircleCollider, PlayerTag))
        enemies = list(esper.get_components(Position, CircleCollider, EnemyTag))
        bullets = list(esper.get_components(Position, CircleCollider, BulletTag))

        # 1) player × inimigo
        for p_ent, (p_pos, p_col, _ptag) in players:
            for e_ent, (e_pos, e_col, _etag) in enemies:
                if self._circle_overlap(p_pos, p_col, e_pos, e_col):
                    for _, (gs,) in esper.get_components(GameState):
                        gs.running = False
                        gs.lose = True
                    esper.delete_entity(e_ent)

        # 2) bala × inimigo (pontuação)
        to_remove = set()
        for b_ent, (b_pos, b_col, _btag) in bullets:
            for e_ent, (e_pos, e_col, _etag) in enemies:
                if e_ent in to_remove or b_ent in to_remove:
                    continue
                if self._circle_overlap(b_pos, b_col, e_pos, e_col):
                    to_remove.add(e_ent)
                    to_remove.add(b_ent)
                    # incrementa pontuação
                    for _, (sc,) in esper.get_components(Score):
                        sc.value += 1

        for e in to_remove:
            esper.delete_entity(e)

    @staticmethod
    def _circle_overlap(p1: Position, c1: CircleCollider, p2: Position, c2: CircleCollider) -> bool:
        dx = p1.x - p2.x
        dy = p1.y - p2.y
        r = c1.r + c2.r
        return (dx*dx + dy*dy) <= (r*r)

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

def main():
    pygame.init()
    pygame.display.set_caption("ECS Game — passo 1 (Esper 3.4)")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    esper.create_entity(GameState())
    esper.create_entity(Score())   

    # cria um círculo verde parado, perto da base da tela
    PLAYER_COLOR = (80, 200, 120)

    # Player

    esper.create_entity(
        Position(WIDTH/2, HEIGHT - 80),
        Velocity(0.0, 0.0),
        RenderCircle(radius=18, color=(80, 200, 120)),
        CircleCollider(r=18),
        Shooter(), 
        PlayerTag()
    )   

    # registra só o sistema de render por enquanto
    esper.add_processor(InputSystem(),        priority=7)
    esper.add_processor(EnemySpawnSystem(),   priority=6)
    esper.add_processor(MovementSystem(),     priority=5)
    esper.add_processor(CollisionSystem(),    priority=4)
    esper.add_processor(WinSystem(),          priority=3)
    esper.add_processor(CleanupSystem(),      priority=2)
    esper.add_processor(ClampSystem(),        priority=1)
    esper.add_processor(RenderSystem(screen), priority=0)
    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        # nada de screen.fill nem display.flip aqui!
        esper.process(dt)
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
