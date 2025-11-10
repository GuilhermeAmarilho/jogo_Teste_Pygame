# Guardam os dados, como o banco de dados interno
from dataclasses import dataclass
import pygame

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
