import sys, pygame, esper
from config import *
from ecs.components import GameState, PlayerTag, CircleCollider, Velocity, Position, Score, Sprite, Shooter
from ecs.systems.movement import MovementSystem
from ecs.systems.render import RenderSystem
from ecs.systems.input import InputSystem
from ecs.systems.player_anim import PlayerAnimationSystem
from ecs.systems.clamp import ClampSystem
from ecs.systems.spawn import EnemySpawnSystem
from ecs.systems.clean import CleanupSystem
from ecs.systems.homing import EnemyHomingSystem
from ecs.systems.collision import CollisionSystem
from ecs.systems.win import WinSystem

def main():
    pygame.init()
    try:
        pygame.mixer.init()
        audio_ok = True
    except Exception as e:
        print("Aviso: mixer não iniciou, seguindo sem som ->", e)
        audio_ok = False

    pygame.display.set_caption("Simulação de Colisões com ECS")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    esper.create_entity(GameState())
    esper.create_entity(Score())

    # carregar os sons
    sounds = {}
    if audio_ok:
        try:
            som_tiro = pygame.mixer.Sound("assets/shot.wav")
            som_inimigo = pygame.mixer.Sound("assets/enemy_dead.wav")
            som_jogador = pygame.mixer.Sound("assets/loose_game.wav")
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

    # player 48x48 com 4 frames de movimento
    player_img = pygame.image.load("assets/player.png").convert_alpha()
    esper.create_entity(
        Position(WIDTH/2, HEIGHT - 80),
        Velocity(0.0, 0.0),
        Sprite(player_img, width=48, height=48, offset_x=-24, offset_y=-24),
        CircleCollider(r=18),
        Shooter(),
        PlayerTag(),
    )

    esper.add_processor(InputSystem(sounds),        priority=8)
    esper.add_processor(EnemySpawnSystem(),         priority=7)
    esper.add_processor(EnemyHomingSystem(),        priority=6)
    esper.add_processor(MovementSystem(),           priority=5)
    esper.add_processor(PlayerAnimationSystem(),    priority=4)
    esper.add_processor(CollisionSystem(sounds),    priority=3)
    esper.add_processor(WinSystem(),                priority=2)
    esper.add_processor(CleanupSystem(),            priority=1)
    esper.add_processor(ClampSystem(),              priority=0) 
    esper.add_processor(RenderSystem(screen),       priority=-1)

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
