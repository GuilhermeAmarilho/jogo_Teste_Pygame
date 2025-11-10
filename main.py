import sys
import pygame
import esper 
from dataclasses import dataclass
import random
import math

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
    cooldown: float = 0.25
    timer: float = 0.0
    ax: float = 0.0
    ay: float = -1.0
    lock_timer: float = 0.0
    last_angle: float = 0.0   # em graus; 0 = sprite "para cima"

@dataclass
class Score:
    value: int = 0

@dataclass
class EnemyValue:
    tenths: int  # valor do inimigo em décimos (ex.: 0.1 -> 1)

@dataclass
class Sprite:
    image: pygame.Surface
    width: int
    height: int
    frame: int = 0
    total_frames: int = 4      # 0–3 = movimento
    anim_timer: float = 0.0
    anim_speed: float = 0.12
    offset_x: int = 0
    offset_y: int = 0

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
WIN_SCORE = 200
SHOOT_LOCK = 0.12  # segundos travado durante a microanimação do tiro

def _game_is_running() -> bool:
    for _, (gs,) in esper.get_components(GameState):
        return gs.running
    return True  # fallback

def _reset_game():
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

# Desenha o resultado na tela
class RenderSystem(esper.Processor):
    def __init__(self, screen):
        super().__init__()
        self.screen = screen
        self.font = pygame.font.SysFont("consolas", 22)

        # Fundo opcional
        self.bg = None
        try:
            self.bg = pygame.image.load("background.png").convert()
            self.bg = pygame.transform.scale(self.bg, (WIDTH, HEIGHT))
        except Exception:
            self.bg = None  # se não houver imagem, usa fill

    def process(self, dt: float):
        # Fundo
        if self.bg:
            self.screen.blit(self.bg, (0, 0))
        else:
            self.screen.fill((10, 12, 20))

        # --- desenhar entidades ---
        for ent, pos in esper.get_component(Position):

            # SPRITES (player, etc.)
            if esper.has_component(ent, Sprite):
                sprite = esper.component_for_entity(ent, Sprite)
                # recorta o frame atual (largura/altura fixos)
                frame_rect = pygame.Rect(
                    sprite.frame * sprite.width, 0, sprite.width, sprite.height
                )
                frame_surf = sprite.image.subsurface(frame_rect)

                # Player: rotaciona pelo último ângulo conhecido
                if esper.has_component(ent, PlayerTag) and esper.has_component(ent, Shooter):
                    shooter = esper.component_for_entity(ent, Shooter)
                    angle = shooter.last_angle  # 0° = olhando para cima
                    rotated = pygame.transform.rotate(frame_surf, angle)
                    # manter centro alinhado
                    cx = pos.x + sprite.offset_x + sprite.width / 2
                    cy = pos.y + sprite.offset_y + sprite.height / 2
                    rect = rotated.get_rect(center=(cx, cy))
                    self.screen.blit(rotated, rect.topleft)
                else:
                    # sem rotação
                    self.screen.blit(
                        frame_surf, (pos.x + sprite.offset_x, pos.y + sprite.offset_y)
                    )

            # CÍRCULOS (balas, inimigos, etc.)
            elif esper.has_component(ent, RenderCircle):
                rend = esper.component_for_entity(ent, RenderCircle)

                # rastro nas balas
                if esper.has_component(ent, BulletTag) and esper.has_component(ent, Velocity):
                    vel = esper.component_for_entity(ent, Velocity)
                    if vel.vx != 0 or vel.vy != 0:
                        norm = (vel.vx**2 + vel.vy**2) ** 0.5
                        if norm > 0:
                            tail_length = 15
                            tx = pos.x - (vel.vx / norm) * tail_length
                            ty = pos.y - (vel.vy / norm) * tail_length
                            pygame.draw.line(self.screen, rend.color, (tx, ty), (pos.x, pos.y), 3)

                pygame.draw.circle(self.screen, rend.color, (int(pos.x), int(pos.y)), rend.radius)

        # --- estado do jogo / overlays ---
        running, lose, win = True, False, False
        for _, (gs,) in esper.get_components(GameState):
            running, lose, win = gs.running, gs.lose, getattr(gs, "win", False)
            break

        # score (em décimos → 1 casa)
        score_tenths = 0
        for _, (sc,) in esper.get_components(Score):
            score_tenths = sc.value
            break

        target_tenths = WIN_SCORE

        if not running and lose:
            m1 = self.font.render("GAME OVER", True, (0, 240, 0))
            m2 = self.font.render("Pressione R para reiniciar", True, (240, 0, 0))
            self.screen.blit(m1, (WIDTH//2 - m1.get_width()//2, HEIGHT//2 - 30))
            self.screen.blit(m2, (WIDTH//2 - m2.get_width()//2, HEIGHT//2 + 10))

        elif not running and win:
            m1 = self.font.render("VOCÊ VENCEU! :)", True, (0, 0, 240))
            m2 = self.font.render("Pressione R para jogar de novo", True, (240, 240, 240))
            self.screen.blit(m1, (WIDTH//2 - m1.get_width()//2, HEIGHT//2 - 30))
            self.screen.blit(m2, (WIDTH//2 - m2.get_width()//2, HEIGHT//2 + 10))

        else:
            hint = self.font.render(f"Score para vencer: {target_tenths/10:.1f}", True, (200, 0, 0))
            self.screen.blit(hint, (10, 10))

        # HUD do score
        hud = self.font.render(f"Score: {score_tenths/10:.1f}", True, (240, 0, 0))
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
    def __init__(self, sounds=None):
        super().__init__()
        self.sounds = sounds or {}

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
                _reset_game()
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


class PlayerAnimationSystem(esper.Processor):
    def process(self, dt: float):
        DEADZONE = 1e-3

        for ent, (sprite, vel, shooter, _player) in esper.get_components(Sprite, Velocity, Shooter, PlayerTag):
            # 1) Se está atirando — não muda frame, mas mantém o ângulo do tiro
            if shooter.lock_timer > 0.0:
                continue

            # 2) Movimento (anima + ajusta ângulo conforme direção)
            moving = (abs(vel.vx) > DEADZONE or abs(vel.vy) > DEADZONE)

            if moving:
                sprite.anim_timer += dt
                if sprite.anim_timer >= sprite.anim_speed:
                    sprite.anim_timer = 0.0
                    sprite.frame = (sprite.frame + 1) % sprite.total_frames

                # atualiza o ângulo pelo vetor velocidade
                shooter.last_angle = -math.degrees(math.atan2(vel.vx, -vel.vy))
            else:
                sprite.frame = 0

# Limitador para obstáculos
class ClampSystem(esper.Processor):
    def process(self, dt: float):
        for ent, (pos, col, _player) in esper.get_components(Position, CircleCollider, PlayerTag):
            r = col.r
            pos.x = max(r, min(WIDTH - r, pos.x))
            pos.y = max(r, min(HEIGHT - r, pos.y))

# Gerando inimigos aleatoriamente
class EnemySpawnSystem(esper.Processor):
    def __init__(self, interval: float = ENEMY_SPAWN_INTERVAL):
        super().__init__()
        self.interval = interval
        self.timer = 0.0

        # formato: (nome, velocidade, peso%, tenths, frame_index)
        # ordem dos frames na spritesheet: 0..5 (white, yellow, pink, purple, cyan, red)
        self.speed_tiers = [
            ("white",  80.0,  50,  1, 0),  # 0.1  -> frame 0
            ("yellow", 120.0, 30,  3, 1),  # 0.3  -> frame 1
            ("pink",   160.0, 10,  5, 2),  # 0.5  -> frame 2
            ("purple", 220.0,  6,  7, 3),  # 0.7  -> frame 3
            ("cyan",   240.0,  3, 10, 4),  # 1.0  -> frame 4
            ("red",    280.0,  1, 20, 5),  # 2.0  -> frame 5
        ]

        # carrega spritesheet de inimigos (48px de altura; frames lado a lado)
        self.enemy_sheet = pygame.image.load("enemy.png").convert_alpha()
        self.frame_w = 48
        self.frame_h = 48

        # 8 direções possíveis (normalizadas)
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
        # fallback (não deve acontecer)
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
        self.timer = self.interval  # reseta o timer

        # direção inicial (apenas para spawn na borda e velocidade inicial;
        # o EnemyHomingSystem depois ajusta para seguir o player)
        ax, ay = random.choice(self.dirs8)

        # escolhe tier (velocidade, pontuação, qual frame usar)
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
    def __init__(self, sounds=None):
        super().__init__()
        self.sounds = sounds or {}

    def process(self, dt: float):
        players  = list(esper.get_components(Position, CircleCollider, PlayerTag))
        enemies  = list(esper.get_components(Position, CircleCollider, EnemyTag))
        bullets  = list(esper.get_components(Position, CircleCollider, BulletTag))

        played_player_death = False
        to_remove = set()

        # 1) player × inimigo (GAME OVER)
        for p_ent, (p_pos, p_col, _ptag) in players:
            for e_ent, (e_pos, e_col, _etag) in enemies:
                if self._circle_overlap(p_pos, p_col, e_pos, e_col):
                    # estado de derrota
                    for _, (gs,) in esper.get_components(GameState):
                        gs.running = False
                        gs.lose = True
                    # toca som (uma vez)
                    if not played_player_death:
                        s = self.sounds.get("morte_jogador")
                        if s:
                            try: s.play()
                            except: pass
                        played_player_death = True
                    # opcional: remover o inimigo que encostou
                    to_remove.add(e_ent)

        # 2) bala × inimigo (pontuação)
        for b_ent, (b_pos, b_col, _btag) in bullets:
            for e_ent, (e_pos, e_col, _etag) in enemies:
                if e_ent in to_remove or b_ent in to_remove:
                    continue
                if self._circle_overlap(b_pos, b_col, e_pos, e_col):
                    to_remove.add(e_ent)
                    to_remove.add(b_ent)

                    # som da morte do inimigo
                    s = self.sounds.get("morte_inimigo")
                    if s:
                        try: s.play()
                        except: pass

                    # pontuação por inimigo (décimos)
                    add_tenths = 0
                    if esper.has_component(e_ent, EnemyValue):
                        add_tenths = esper.component_for_entity(e_ent, EnemyValue).tenths
                    for _, (sc,) in esper.get_components(Score):
                        sc.value += add_tenths

        # remover entidades marcadas (balas e/ou inimigos)
        for e in to_remove:
            esper.delete_entity(e)

    @staticmethod
    def _circle_overlap(p1: Position, c1: CircleCollider, p2: Position, c2: CircleCollider) -> bool:
        dx = p1.x - p2.x
        dy = p1.y - p2.y
        r  = c1.r + c2.r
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
    # mixer pode falhar em alguns PCs/VMs; tratamos pra não quebrar a janela
    try:
        pygame.mixer.init()
        audio_ok = True
    except Exception as e:
        print("Aviso: mixer não iniciou, seguindo sem som ->", e)
        audio_ok = False

    pygame.display.set_caption("ECS Game — com sons 🔊")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    # entidades globais
    esper.create_entity(GameState())
    esper.create_entity(Score())

    # carregar sons (se audio estiver ok)
    sounds = {}
    if audio_ok:
        try:
            som_tiro = pygame.mixer.Sound("shot.wav")
            som_inimigo = pygame.mixer.Sound("enemy_dead.wav")
            som_jogador = pygame.mixer.Sound("loose_game.wav")
            som_tiro.set_volume(0.4)
            som_inimigo.set_volume(0.5)
            som_jogador.set_volume(0.6)
            sounds = {
                "tiro": som_tiro,
                "morte_inimigo": som_inimigo,
                "morte_jogador": som_jogador,
            }
        except Exception as e:
            print("Aviso: falha ao carregar algum .wav ->", e)
            sounds = {}

    # player (spritesheet 48x48 com 4 frames de movimento)
    player_img = pygame.image.load("player.png").convert_alpha()
    esper.create_entity(
        Position(WIDTH/2, HEIGHT - 80),
        Velocity(0.0, 0.0),
        Sprite(player_img, width=48, height=48, offset_x=-24, offset_y=-24),
        CircleCollider(r=18),
        Shooter(),
        PlayerTag(),
    )

    # --- registrar sistemas (ordem/priority) ---
    esper.add_processor(InputSystem(sounds),        priority=8)
    esper.add_processor(EnemySpawnSystem(),         priority=7)
    esper.add_processor(EnemyHomingSystem(),        priority=6)
    esper.add_processor(MovementSystem(),           priority=5)
    esper.add_processor(PlayerAnimationSystem(),    priority=4)   # animação do player
    esper.add_processor(CollisionSystem(sounds),    priority=3)
    esper.add_processor(WinSystem(),                priority=2)
    esper.add_processor(CleanupSystem(),            priority=1)
    esper.add_processor(ClampSystem(),              priority=0)   # antes do render se quiser
    esper.add_processor(RenderSystem(screen),       priority=-1)  # por último a desenhar

    # --- loop principal ---
    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        esper.process(dt)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
