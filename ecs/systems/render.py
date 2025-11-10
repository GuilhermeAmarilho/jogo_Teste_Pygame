import esper, pygame
from ecs.components import Position, Sprite, Shooter, PlayerTag, RenderCircle, Velocity, BulletTag, GameState, Score
from config import WIDTH, HEIGHT, WIN_SCORE

# Desenha o resultado na tela
class RenderSystem(esper.Processor):
    def __init__(self, screen):
        super().__init__()
        self.screen = screen
        self.font = pygame.font.SysFont("consolas", 22)

        # Fundo opcional
        self.bg = None
        try:
            self.bg = pygame.image.load("assets/background.png").convert()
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


