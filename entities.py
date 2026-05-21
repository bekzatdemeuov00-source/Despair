import pygame
import math
import random
from config import *
from utils import draw_text, check_los, bfs_path, draw_sprite, SPRITE_FRAMES

class Particle:
    def __init__(self, x, y, color, speed, angle, life, size=3):
        self.x = x
        self.y = y
        self.color = color
        self.dx = math.cos(angle) * speed
        self.dy = math.sin(angle) * speed
        self.life = life
        self.max_life = life
        self.size = size

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.life -= 1
        self.size = max(0, self.size * 0.95)

    def draw(self, surf, cx, cy):
        if self.life > 0 and self.size > 0.5:
            alpha = int(255 * (self.life / self.max_life))
            s = pygame.Surface((int(self.size*2), int(self.size*2)), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (int(self.size), int(self.size)), int(self.size))
            surf.blit(s, (int(self.x - cx - self.size), int(self.y - cy - self.size)))

class Slash:
    def __init__(self, x, y, angle, color, radius, arc_len, life, ptype='swipe'):
        self.x = x
        self.y = y
        self.angle = angle
        self.color = color
        self.radius = radius
        self.arc_len = arc_len
        self.life = life
        self.max_life = life
        self.ptype = ptype  # 'swipe' or 'thrust'

    def update(self):
        self.life -= 1

    def draw(self, surf, cx, cy):
        if self.life <= 0:
            return
        alpha = int(255 * (self.life / self.max_life))
        size = int(self.radius * 1.5)
        s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        center = size
        
        if self.ptype == 'swipe':
            points = [(center, center)]
            steps = 10
            start_a = self.angle - self.arc_len/2
            end_a = self.angle + self.arc_len/2
            for i in range(steps + 1):
                a = start_a + (end_a - start_a) * (i / steps)
                points.append((center + math.cos(a)*self.radius, center + math.sin(a)*self.radius))
            pygame.draw.polygon(s, (*self.color, alpha), points)
        elif self.ptype == 'thrust':
            points = [
                (center + math.cos(self.angle - 0.25)*12, center + math.sin(self.angle - 0.25)*12),
                (center + math.cos(self.angle)*self.radius, center + math.sin(self.angle)*self.radius),
                (center + math.cos(self.angle + 0.25)*12, center + math.sin(self.angle + 0.25)*12)
            ]
            pygame.draw.polygon(s, (*self.color, alpha), points)
            
        surf.blit(s, (int(self.x - cx - center), int(self.y - cy - center)))

class Projectile:
    def __init__(self, x, y, angle, speed, color, dmg, ptype="normal"):
        self.x = x
        self.y = y
        self.dx = math.cos(angle) * speed
        self.dy = math.sin(angle) * speed
        self.color = color
        self.dmg = dmg
        self.active = True
        self.radius = 6 if ptype in ("web", "acid") else 4
        self.ptype = ptype
        self.is_enemy = False  # Set to True for enemy spitters

    def update(self, walls):
        self.x += self.dx
        self.y += self.dy
        rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius*2, self.radius*2)
        for w in walls:
            if rect.colliderect(w):
                self.active = False
                break

    def draw(self, surf, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        pygame.draw.circle(surf, self.color, (px, py), self.radius)
        pygame.draw.circle(surf, (255, 255, 255), (px, py), int(self.radius*1.5), 1)

class PowerUp:
    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind  # 'hp', 'shield', 'cd'
        self.radius = 12
        self.timer = 0

    def draw(self, surf, cx, cy):
        self.timer += 0.1
        offset = math.sin(self.timer) * 5
        color = (0, 255, 0) if self.kind == 'hp' else (0, 255, 255) if self.kind == 'shield' else (255, 150, 0)
        px, py = int(self.x - cx), int(self.y - cy + offset)
        pygame.draw.circle(surf, color, (px, py), self.radius)
        pygame.draw.circle(surf, (255, 255, 255), (px, py), self.radius, 2)
        
        char = "+" if self.kind == 'hp' else "S" if self.kind == 'shield' else "R"
        draw_text(surf, char, 14, px, py, (0, 0, 0))

class Player:
    def __init__(self, x, y, pclass):
        self.x = x
        self.y = y
        self.pclass = pclass
        self.radius = 16
        self.rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius*2, self.radius*2)
        
        if pclass == "mantis":
            self.color = C_MANTIS
            self.max_hp = 120
            self.speed = 6.0
            self.attack_cd_max = 36        # Doubled from 18
            self.ability_cd_max = 240       # Doubled from 120
        elif pclass == "spider":
            self.color = C_SPIDER
            self.max_hp = 100
            self.speed = 5.0
            self.attack_cd_max = 40        # Doubled from 20
            self.ability_cd_max = 500      # Doubled from 250
        else:  # scorpion
            self.color = C_SCORPION
            self.max_hp = 150
            self.speed = 4.5
            self.attack_cd_max = 50        # Doubled from 25
            self.ability_cd_max = 400      # Doubled from 200

        self.hp = self.max_hp
        self.attack_cd = 0
        self.ability_cd = 0
        self.angle = 0
        self.invulnerable = 0
        self.dash_timer = 0
        self.shield_timer = 0
        self.dx = 0
        self.dy = 0
        self.dmg_mult = 1.0
        self.dash_kills = []

    def move(self, dx, dy, walls):
        if self.dash_timer <= 0:
            if dx != 0 and dy != 0:
                length = math.hypot(dx, dy)
                dx, dy = dx / length, dy / length
            self.dx, self.dy = dx, dy

        speed = 22 if self.dash_timer > 0 else self.speed
        
        # X movement and wall collision
        self.x += self.dx * speed
        self.rect.x = self.x - self.radius
        for w in walls:
            if self.rect.colliderect(w):
                if self.dx > 0: self.rect.right = w.left
                if self.dx < 0: self.rect.left = w.right
                self.x = self.rect.x + self.radius

        # Y movement and wall collision
        self.y += self.dy * speed
        self.rect.y = self.y - self.radius
        for w in walls:
            if self.rect.colliderect(w):
                if self.dy > 0: self.rect.bottom = w.top
                if self.dy < 0: self.rect.top = w.bottom
                self.y = self.rect.y + self.radius

    def update(self):
        if self.attack_cd > 0: self.attack_cd -= 1
        if self.ability_cd > 0: self.ability_cd -= 1
        if self.dash_timer > 0: self.dash_timer -= 1
        if self.invulnerable > 0: self.invulnerable -= 1
        
        if self.shield_timer > 0:
            self.shield_timer -= 1
            self.invulnerable = max(self.invulnerable, 2)

    def draw(self, surf, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        
        if self.shield_timer > 0:
            pygame.draw.circle(surf, C_WALL_NEON, (px, py), self.radius + 12, 2)
            
        # Invulnerable blink animation
        if self.invulnerable > 0 and self.shield_timer <= 0 and (self.invulnerable // 4) % 2 == 0:
            return

        is_moving = abs(self.dx) > 0.1 or abs(self.dy) > 0.1
        f_idx = (pygame.time.get_ticks() // 150) % 2 if is_moving else 0
        
        # Draw dash trail effect for mantis
        if self.dash_timer > 0 and self.pclass == 'mantis':
            trail_surf = pygame.Surface((self.radius*4, self.radius*4), pygame.SRCALPHA)
            trail_alpha = int(150 * (self.dash_timer / 15))
            pygame.draw.circle(trail_surf, (*self.color, trail_alpha), 
                             (self.radius*2, self.radius*2), self.radius + 8)
            surf.blit(trail_surf, (px - self.radius*2, py - self.radius*2))
        
        draw_sprite(surf, self.pclass, f_idx, px, py, self.angle)

class Enemy:
    def __init__(self, x, y, etype='grunt'):
        self.x = x
        self.y = y
        self.etype = etype  # 'grunt', 'spitter', 'boss'
        
        if etype == 'boss':
            self.radius = 36
            self.hp = self.max_hp = 800
            self.speed = 2.0
            self.dmg = 35
            self.attack_range = 50
            self.attack_cd_max = 90      # Doubled from 45
        elif etype == 'spitter':
            self.radius = 12
            self.hp = self.max_hp = 35
            self.speed = 2.5
            self.dmg = 12
            self.attack_range = 300
            self.attack_cd_max = 180     # Doubled from 90
        else:  # grunt
            self.radius = 15
            self.hp = self.max_hp = 50
            self.speed = 3.2
            self.dmg = 15
            self.attack_range = 35
            self.attack_cd_max = 120     # Doubled from 60

        self.rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius*2, self.radius*2)
        self.state = 'wander'
        self.angle = random.uniform(0, math.pi*2)
        self.state_timer = 60
        self.stun_timer = 0
        self.poison_timer = 0
        self.attack_cd = 0
        self.path_timer = 0
        self.path_dir = None
        self.projectiles_out = []

    def move(self, dx, dy, walls):
        self.x += dx * self.speed
        self.rect.x = self.x - self.radius
        for w in walls:
            if self.rect.colliderect(w):
                if dx > 0: self.rect.right = w.left
                if dx < 0: self.rect.left = w.right
                self.x = self.rect.x + self.radius
                self.path_dir = None

        self.y += dy * self.speed
        self.rect.y = self.y - self.radius
        for w in walls:
            if self.rect.colliderect(w):
                if dy > 0: self.rect.bottom = w.top
                if dy < 0: self.rect.top = w.bottom
                self.y = self.rect.y + self.radius
                self.path_dir = None

    def update(self, player, walls):
        if self.stun_timer > 0:
            self.stun_timer -= 1
            return

        if self.poison_timer > 0:
            self.poison_timer -= 1
            if self.poison_timer % 30 == 0:
                self.hp -= 8  # Stronger poison damage

        if self.attack_cd > 0:
            self.attack_cd -= 1

        dist = math.hypot(player.x - self.x, player.y - self.y)
        has_los = check_los(self.x, self.y, player.x, player.y, walls)

        # Chase vs Wander state transition
        if dist < 500:
            self.state = 'chase'
        else:
            if self.state == 'chase':
                self.state = 'wander'
                self.state_timer = 60
                self.path_dir = None

        if self.state == 'chase':
            self.angle = math.atan2(player.y - self.y, player.x - self.x)

            if has_los:
                self.path_dir = (math.cos(self.angle), math.sin(self.angle))
            else:
                self.path_timer -= 1
                if self.path_timer <= 0:
                    self.path_timer = 30
                    self.path_dir = bfs_path(self.x, self.y, player.x, player.y)

            if self.path_dir:
                self.move(self.path_dir[0], self.path_dir[1], walls)

            # Attack execution
            if self.etype in ('grunt', 'boss'):
                if dist < self.attack_range and self.attack_cd <= 0:
                    if player.invulnerable <= 0:
                        dmg_to_take = self.dmg
                        if player.shield_timer > 0:
                            player.shield_timer = 0
                        else:
                            player.hp -= dmg_to_take
                        player.invulnerable = 20
                    self.attack_cd = self.attack_cd_max
            elif self.etype == 'spitter':
                if dist < self.attack_range and has_los and self.attack_cd <= 0:
                    self.attack_cd = self.attack_cd_max
                    proj = Projectile(self.x, self.y, self.angle, 7, (150, 255, 80), self.dmg, 'acid')
                    proj.is_enemy = True
                    self.projectiles_out.append(proj)
        else:
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.angle = random.uniform(0, math.pi*2)
                self.state_timer = random.randint(30, 90)
                self.path_dir = (math.cos(self.angle), math.sin(self.angle))
            if self.path_dir:
                self.move(self.path_dir[0], self.path_dir[1], walls)

        # Update enemy projectiles
        for proj in self.projectiles_out[:]:
            proj.update(walls)
            if not proj.active:
                self.projectiles_out.remove(proj)

    def draw(self, surf, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)

        if self.etype == 'boss':
            t = pygame.time.get_ticks() / 500
            for r in range(3):
                alpha_r = self.radius + 8 + int(math.sin(t + r) * 6)
                pygame.draw.circle(surf, (200, 0, 0), (px, py), alpha_r, 2)

        if self.stun_timer > 0:
            pygame.draw.circle(surf, (100, 100, 255), (px, py), self.radius + 6)
        elif self.poison_timer > 0:
            pygame.draw.circle(surf, (100, 255, 100), (px, py), self.radius + 6)

        is_moving = self.state == 'chase' or self.state_timer > 0
        f_idx = (pygame.time.get_ticks() // 150) % 2 if is_moving else 0

        if self.etype == 'boss':
            base = SPRITE_FRAMES['enemy'][f_idx]
            scaled = pygame.transform.scale(base, (base.get_width()*2, base.get_height()*2))
            rotated = pygame.transform.rotate(scaled, -math.degrees(self.angle) - 90)
            rr = rotated.get_rect(center=(px, py))
            surf.blit(rotated, rr.topleft)
        elif self.etype == 'spitter':
            draw_sprite(surf, 'enemy', f_idx, px, py, self.angle)
            pygame.draw.circle(surf, (100, 255, 80), (px, py), self.radius, 2)
        else:
            draw_sprite(surf, 'enemy', f_idx, px, py, self.angle)

        if self.etype == 'boss':
            bar_w = 80
            bar_x = px - bar_w//2
            bar_y = py - self.radius - 14
            pygame.draw.rect(surf, (80,0,0), (bar_x, bar_y, bar_w, 8))
            pygame.draw.rect(surf, (255,40,40), (bar_x, bar_y, int(bar_w*(self.hp/self.max_hp)), 8))
            pygame.draw.rect(surf, (255,255,255), (bar_x, bar_y, bar_w, 8), 1)

        for proj in self.projectiles_out:
            proj.draw(surf, cx, cy)
