# Sistema de colisão
import esper
from ecs.components import Position, CircleCollider, PlayerTag, EnemyTag, BulletTag, GameState, EnemyValue, Score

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
