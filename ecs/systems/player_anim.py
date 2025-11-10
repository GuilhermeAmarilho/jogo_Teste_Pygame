import esper, math
from ecs.components import Sprite, Velocity, Shooter, PlayerTag

class PlayerAnimationSystem(esper.Processor):
    def process(self, dt: float):
        DEADZONE = 1e-3

        for ent, (sprite, vel, shooter, _player) in esper.get_components(Sprite, Velocity, Shooter, PlayerTag):
            if shooter.lock_timer > 0.0:
                continue

            moving = (abs(vel.vx) > DEADZONE or abs(vel.vy) > DEADZONE)

            if moving:
                sprite.anim_timer += dt
                if sprite.anim_timer >= sprite.anim_speed:
                    sprite.anim_timer = 0.0
                    sprite.frame = (sprite.frame + 1) % sprite.total_frames
                    
                shooter.last_angle = -math.degrees(math.atan2(vel.vx, -vel.vy))
            else:
                sprite.frame = 0
