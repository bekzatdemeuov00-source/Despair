from __future__ import annotations

# pyrefly: ignore [missing-import]
import pygame


class Bullet(pygame.sprite.Sprite):
    def __init__(
        self,
        pos: pygame.Vector2,
        direction: pygame.Vector2,
        speed: float,
        damage: int,
        owner: str,
        color: tuple[int, int, int],
        lifetime: float = 1.2,
        effect: str | None = None,
    ) -> None:
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.direction = direction.normalize() if direction.length_squared() > 0 else pygame.Vector2(1, 0)
        self.speed = speed
        self.damage = damage
        self.owner = owner
        self.lifetime = lifetime
        self.effect = effect
        self.trail: list[pygame.Vector2] = []
        self.radius = 4 if owner == "player" else 5
        self.image = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (self.radius, self.radius), self.radius)
        self.rect = self.image.get_rect(center=self.pos)

    def update(self, dt: float, walls: list[pygame.Rect]) -> None:
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.trail.clear()
            self.kill()
            return
        self.trail.append(self.pos.copy())
        if len(self.trail) > 6:
            self.trail.pop(0)
        self.pos += self.direction * self.speed * dt
        self.rect.center = self.pos
        if self.rect.collidelist(walls) != -1:
            self.trail.clear()
            self.kill()
