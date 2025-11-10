import pygame, math, esper, random
from ecs.components import Velocity, Position, Sprite, CircleCollider, EnemyTag, EnemyValue
from config import ENEMY_SPAWN_INTERVAL, WIDTH, HEIGHT
from ecs.systems.movement import _game_is_running


# Gerando inimigos aleatoriamente
class EnemySpawnSystem(esper.Processor):
    def __init__(self, interval: float = ENEMY_SPAWN_INTERVAL):
        super().__init__()
        self.interval = interval
        self.timer = 0.0

        self.speed_tiers = [
            ("white",  80.0,  50,  1, 0),  # 0.1  -> frame 0
            ("yellow", 120.0, 30,  3, 1),  # 0.3  -> frame 1
            ("pink",   160.0, 10,  5, 2),  # 0.5  -> frame 2
            ("purple", 220.0,  6,  7, 3),  # 0.7  -> frame 3
            ("cyan",   240.0,  3, 10, 4),  # 1.0  -> frame 4
            ("red",    280.0,  1, 20, 5),  # 2.0  -> frame 5
        ]

        self.enemy_sheet = pygame.image.load("assets/enemy.png").convert_alpha()
        self.frame_w = 48
        self.frame_h = 48

        DIAG = 1 / math.sqrt(2)
        self.dirs8 = [
            (-1.0,  0.0),  # ←
            ( 1.0,  0.0),  # →
            ( 0.0, -1.0),  # ↑
            ( 0.0,  1.0),  # ↓
            (-DIAG, -DIAG),  # ↖
            ( DIAG, -DIAG),  # ↗
            (-DIAG,  DIAG),  # ↙
            ( DIAG,  DIAG),  # ↘
        ]

    def _pick_tier(self):
        """Escolhe um tier pelo peso."""
        total_weight = sum(t[2] for t in self.speed_tiers)
        roll = random.uniform(0, total_weight)
        acc = 0.0
        for name, speed, weight, tenths, frame_idx in self.speed_tiers:
            acc += weight
            if roll <= acc:
                return name, speed, tenths, frame_idx
        return self.speed_tiers[0][0], self.speed_tiers[0][1], self.speed_tiers[0][3], self.speed_tiers[0][4]

    def _frame_surface(self, frame_idx: int) -> pygame.Surface:
        """Recorta o frame 48x48 do índice dado."""
        sx = frame_idx * self.frame_w
        sy = 0
        rect = pygame.Rect(sx, sy, self.frame_w, self.frame_h)
        return self.enemy_sheet.subsurface(rect)

    def process(self, dt: float):
        if not _game_is_running():
            return

        self.timer -= dt
        if self.timer > 0.0:
            return
        self.timer = self.interval 
        
        ax, ay = random.choice(self.dirs8)

        name, chosen_speed, chosen_tenths, frame_idx = self._pick_tier()

        # spawn na borda com base na direção
        margin = 20
        if ay > 0:  # vindo de cima para baixo
            x = random.uniform(margin, WIDTH - margin)
            y = -margin
        elif ay < 0:  # vindo de baixo para cima
            x = random.uniform(margin, WIDTH - margin)
            y = HEIGHT + margin
        elif ax > 0:  # vindo da esquerda para a direita
            x = -margin
            y = random.uniform(margin, HEIGHT - margin)
        else:        # vindo da direita para a esquerda
            x = WIDTH + margin
            y = random.uniform(margin, HEIGHT - margin)

        # recorta o frame do inimigo
        enemy_frame = self._frame_surface(frame_idx)

        # cria inimigo com sprite (48x48), collider circular e valor em décimos
        esper.create_entity(
            Position(x, y),
            Velocity(ax * chosen_speed, ay * chosen_speed),
            Sprite(enemy_frame, width=48, height=48, offset_x=-24, offset_y=-24),
            CircleCollider(r=18),
            EnemyTag(),
            EnemyValue(tenths=chosen_tenths),
        )
