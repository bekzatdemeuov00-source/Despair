import pygame
import math
import random
import sys
import array
import heapq
from collections import deque

# --- CONFIG & INITIALIZATION ---
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Despair")
clock = pygame.time.Clock()
FPS = 60

# --- BACKGROUND MUSIC (procedural ambient drone) ---
def _make_music():
    rate = 44100
    dur = 4  # seconds, loops
    n = rate * dur
    buf = array.array('h')
    for i in range(n):
        t = i / rate
        v = (math.sin(2*math.pi*55*t)*0.4 +
             math.sin(2*math.pi*82.5*t)*0.25 +
             math.sin(2*math.pi*110*t)*0.15 +
             math.sin(2*math.pi*27.5*t)*0.2)
        buf.append(int(v * 6000))
    return pygame.mixer.Sound(buffer=buf)

try:
    import numpy as np
    def _make_music_np():
        rate = 44100
        dur = 4
        t = np.linspace(0, dur, rate*dur, False)
        wave = (np.sin(2*np.pi*55*t)*0.4 +
                np.sin(2*np.pi*82.5*t)*0.25 +
                np.sin(2*np.pi*110*t)*0.15 +
                np.sin(2*np.pi*27.5*t)*0.2)
        samples = (wave * 6000).astype(np.int16)
        snd = pygame.sndarray.make_sound(samples)
        return snd
    BG_MUSIC = _make_music_np()
except Exception:
    try:
        BG_MUSIC = _make_music()
    except Exception:
        BG_MUSIC = None

if BG_MUSIC:
    BG_MUSIC.set_volume(0.35)
    BG_MUSIC.play(loops=-1)

# --- CONSTANTS & COLORS ---
TILE = 64
MAP_COLS, MAP_ROWS = 60, 60
MAP_W, MAP_H = MAP_COLS * TILE, MAP_ROWS * TILE

# Colors
C_BG = (12, 12, 18)
C_WALL = (25, 25, 35)
C_WALL_NEON = (0, 255, 255)
C_MANTIS = (57, 255, 20)
C_SPIDER = (191, 0, 255)
C_SCORPION = (255, 255, 0)
C_ENEMY = (255, 40, 80)
C_BLOOD_RED = (200, 20, 20)
C_BLOOD_GREEN = (50, 200, 50)
C_TEXT = (240, 240, 240)

# --- MAP LAYOUT ---
MAP = [
    "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
    "W.......................W................W.................W",
    "W....WWWWWWWWWWWWWW.....W.....WWWWW......W.....WWWWWWWW.....W",
    "W....W............W...........W...W............W......W.....W",
    "W....W............W.....W.....W...W......W.....W......W.....W",
    "W....W....WWWW....W.....W.....W...W......W.....W......W.....W",
    "W.........W..W..........W................W............W.....W",
    "W....W....WWWW....W.....WWWWWWW...WWWWWWWW.....W......W.....W",
    "W....W............W.............W..............W......W.....W",
    "W....WWWWWW..WWWWWWWWWWWW.......W.......WWWWWWWW......W.....W",
    "W.......................W.......W.......W...................W",
    "W.......................W.......W.......W...................W",
    "W....WWWWWWWWWWWWWWW....W.......W.......W....WWWWWWWWWWWW...W",
    "W....W.............W............W............W..........W...W",
    "W....W.............W....WWWWWWWWWWWWWWWWW....W..........W...W",
    "W....W.....W.......W....W...............W....W....W.....W...W",
    "W..........W............W...............W.........W.........W",
    "W....W.....W.......W....W...............W....W....W.....W...W",
    "W....WWWWWWWWWWWWWWW....W.......W.......W....WWWWWWWWWWWW...W",
    "W.......................W.......W.......W...................W",
    "W...............................W...........................W",
    "WWWWWWWWWW...WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW...WWWWWWWWW",
    "W.......................W...............W...................W",
    "W....WWWWWW...WWWWWW....W.......W.......W....WWWWWW...WWWW..W",
    "W....W....W...W....W............W............W....W...W..W..W",
    "W....W....W...W....W....W.......W.......W....W....W...W..W..W",
    "W....W....W........W....W.......W.......W....W....W...W..W..W",
    "W....W....WWWWWWWWWW....W.......W.......W....W....WWWWW..W..W",
    "W....W..................W.......W.......W....W...........W..W",
    "W....WWWWWWWWWWWWWWWWWWWW.......W.......WWWWWWWWWWWWWWWWWW..W",
    "W...............................W...........................W",
    "W.......................W.......W.......W...................W",
    "WWWWWWWWWWWWWWWWWWW.....W.......W.......W.....WWWWWWWWWWWWWWW",
    "W.................W.............W.............W.............W",
    "W.....WWWWWWWW....W.....WWWWWWWWWWWWWWWWW.....W....WWWWWW...W",
    "W.....W......W..........W...............W..........W....W...W",
    "W.....W......W....W.....W...............W.....W....W....W...W",
    "W.....W......W....W.....W...............W.....W....W....W...W",
    "W.....WWWWWWWW....W.....W...............W.....W....WWWWWW...W",
    "W.................W.....W.......W.......W.....W.............W",
    "W.......................W.......W.......W...................W",
    "WWWWWWWWWW...WWWWWWWWWWWW.......W.......WWWWWWWWWWWW...WWWWWW",
    "W.......................W.......W.......W...................W",
    "W....WWWWWWWWWWWWWWW....W.......W.......W....WWWWWWWWWWWW...W",
    "W....W.............W............W............W..........W...W",
    "W....W.............W....WWWWWWWWWWWWWWWWW....W..........W...W",
    "W....W.....W.......W....W...............W....W....W.....W...W",
    "W..........W............W...............W.........W.........W",
    "W....W.....W.......W....W...............W....W....W.....W...W",
    "W....WWWWWWWWWWWWWWWW...W.......W.......W....WWWWWWWWWWWW...W",
    "W.......................W.......W.......W...................W",
    "W...............................W...........................W",
    "W....WWWWWWWWWWWWWW.....WWWWWWWWWWWWWWWWW.....WWWWWWWWWW....W",
    "W....W............W.............W.............W........W....W",
    "W....W............W.....W.......W.......W.....W........W....W",
    "W....W............W.....W.......W.......W.....W........W....W",
    "W....WWWWWW..WWWWWW.....W...............W.....WWWWWW..WW....W",
    "W.......................W...............W...................W",
    "W.......................W...............W...................W",
    "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW"
]

# =========================
# REALISTIC 16x16 INSECTS
# =========================

SPRITE_MANTIS = [
    [
        "......22.......",
        ".....2222......",
        "....221122.....",
        "...22111222....",
        "...22111222....",
        "....211112.....",
        "....211112.....",
        "...21111112....",
        "..2111111112...",
        "..2111111112...",
        "...21111112....",
        "....211112.....",
        "...22.11.22....",
        "..22..11..22...",
        "......22.......",
        ".....22........"
    ],
    [
        "......22.......",
        ".....2222......",
        "....221122.....",
        "...22111222....",
        "...22111222....",
        "....211112.....",
        "...2111112.....",
        "..211111112....",
        "..2111111112...",
        "...211111112...",
        "...21111112....",
        "....211112.....",
        "..22..11..22...",
        ".22...11...22..",
        "......22.......",
        ".....22........"
    ]
]


SPRITE_SPIDER = [
    [
        "......22.......",
        ".....2222......",
        "...22111122....",
        "..2211111122...",
        "..2111111112...",
        ".211114411112..",
        ".211111111112..",
        "..2111111112...",
        "...22111122....",
        ".22.211112.22..",
        "22..211112..22.",
        "....211112.....",
        "...2.2112.2....",
        "..2..2112..2...",
        "......22.......",
        ".....2..2......"
    ],
    [
        "......22.......",
        "...22111122....",
        "..2211111122...",
        ".211111111112..",
        ".211114411112..",
        ".211111111112..",
        "..2111111112...",
        "...22111122....",
        ".22.211112.22..",
        "22..211112..22.",
        "..2..2112..2...",
        "...2.2112.2....",
        "....211112.....",
        "......22.......",
        ".....2..2......",
        "................"
    ]
]


SPRITE_SCORPION = [
    [
        ".....22........",
        "....2222.......",
        "...221122......",
        "..22111122.....",
        "..211111112....",
        ".21111111112...",
        "..211111112....",
        "...2111112.....",
        "....21112......",
        ".....2112......",
        "....221122.....",
        "...22.11.22....",
        "..2..2112..2...",
        ".2...2112...2..",
        ".....22.22.....",
        "....2....2....."
    ],
    [
        ".....22........",
        "....2222.......",
        "...221122......",
        "..22111122.....",
        "..211111112....",
        ".21111111112...",
        "..211111112....",
        "...2111112.....",
        ".....2112......",
        "....21112......",
        "...221122.....",
        "..2..2112..2...",
        ".2...2112...2..",
        ".....22.22.....",
        "....2....2.....",
        "................"
    ]
]


SPRITE_ENEMY = [
    [
        "....221122.....",
        "...22111122....",
        "..2211111122...",
        "..2111111112...",
        ".211112211112..",
        "..2111122112...",
        "...21111112....",
        "..2111111112...",
        "...21111112....",
        "..2111122112...",
        ".211112211112..",
        "..2111111112...",
        "...22111122....",
        "....221122.....",
        ".....22........",
        "................"
    ],
    [
        "....221122.....",
        "...22111122....",
        "..2111111112...",
        ".211111111112..",
        "..2111122112...",
        "...21111112....",
        "..2111111112...",
        "...21111112....",
        "..2111122112...",
        ".211112211112..",
        "..2211111122...",
        "...22111122....",
        "....221122.....",
        ".....22........",
        "................",
        "................"
    ]
]


LOGO_MANTIS = [
    "......2222......",
    ".....221122.....",
    "....22111122....",
    "...2211111122...",
    "...2111111112...",
    "...2111111112...",
    "...2111111112...",
    "...2111111112...",
    "...2111111112...",
    "...2111111112...",
    "....21111112....",
    ".....211112.....",
    "....22.11.22....",
    "...22..11..22...",
    "......22........",
    ".....22........."
]
COLOR_MAPS = {
    'mantis': {'1': C_MANTIS, '2': (30, 150, 30), '3': (255, 0, 255)},
    'spider': {'1': C_SPIDER, '2': (100, 0, 150), '3': (255, 0, 0)},
    'scorpion': {'1': C_SCORPION, '2': (150, 150, 0), '3': (255, 0, 0)},
    'enemy': {'1': C_ENEMY, '2': (150, 20, 40), '3': (255, 255, 0)}
}

def create_sprite_surface(sprite_data, c_map, scale=4):
    h, w = len(sprite_data), len(sprite_data[0])
    surf = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
    for y, row in enumerate(sprite_data):
        for x, char in enumerate(row):
            if char in c_map:
                pygame.draw.rect(surf, c_map[char], (x*scale, y*scale, scale, scale))
    return surf

def create_frames(sprite_array, name, scale=4):
    return [create_sprite_surface(f, COLOR_MAPS[name], scale) for f in sprite_array]

# Pre-render all sprites to surfaces
FRAMES_MANTIS = create_frames(SPRITE_MANTIS, 'mantis', 4)
FRAMES_SPIDER = create_frames(SPRITE_SPIDER, 'spider', 4)
FRAMES_SCORPION = create_frames(SPRITE_SCORPION, 'scorpion', 4)
FRAMES_ENEMY = create_frames(SPRITE_ENEMY, 'enemy', 4)
LOGO_SURF = create_sprite_surface(LOGO_MANTIS, {'1': C_MANTIS, '2': (20, 80, 20), '3': (255, 0, 255), '4': (255,255,255)}, 12)

def draw_sprite(surf, frames, frame_idx, x, y, angle):
    rotated = pygame.transform.rotate(frames[frame_idx], -math.degrees(angle) - 90)
    rect = rotated.get_rect(center=(int(x), int(y)))
    surf.blit(rotated, rect.topleft)

# --- UTILITY FUNCTIONS ---
def draw_text(surf, text, size, x, y, color=C_TEXT, align="center"):
    font = pygame.font.SysFont("courier", size, bold=True)
    txt_surf = font.render(text, True, color)
    txt_rect = txt_surf.get_rect()
    if align == "center":
        txt_rect.center = (x, y)
    elif align == "topleft":
        txt_rect.topleft = (x, y)
    elif align == "topright":
        txt_rect.topright = (x, y)
    surf.blit(txt_surf, txt_rect)

def check_los(x1, y1, x2, y2, walls):
    line = (x1, y1, x2, y2)
    for w in walls:
        if w.clipline(line):
            return False
    return True

# --- CLASSES ---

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
        self.ptype = ptype

    def update(self):
        self.life -= 1

    def draw(self, surf, cx, cy):
        if self.life <= 0: return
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
        self.radius = 6 if ptype == "web" else 4
        self.ptype = ptype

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
        self.kind = kind # 'hp', 'shield', 'cd'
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
            self.max_hp = 100
            self.speed = 5.5
            self.attack_cd_max = 24
            self.ability_cd_max = 90
        elif pclass == "spider":
            self.color = C_SPIDER
            self.max_hp = 80
            self.speed = 4.5
            self.attack_cd_max = 30
            self.ability_cd_max = 180
        else: # scorpion
            self.color = C_SCORPION
            self.max_hp = 120
            self.speed = 4.0
            self.attack_cd_max = 35
            self.ability_cd_max = 150

        self.hp = self.max_hp
        self.attack_cd = 0
        self.ability_cd = 0
        self.angle = 0
        self.invulnerable = 0
        self.dash_timer = 0
        self.shield_timer = 0
        self.dx = 0
        self.dy = 0

    def move(self, dx, dy, walls):
        if self.dash_timer <= 0:
            if dx != 0 and dy != 0:
                length = math.hypot(dx, dy)
                dx, dy = dx / length, dy / length
            self.dx, self.dy = dx, dy

        speed = 18 if self.dash_timer > 0 else self.speed
        
        self.x += self.dx * speed
        self.rect.x = self.x - self.radius
        for w in walls:
            if self.rect.colliderect(w):
                if self.dx > 0: self.rect.right = w.left
                if self.dx < 0: self.rect.left = w.right
                self.x = self.rect.x + self.radius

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
            
        if self.invulnerable > 0 and self.shield_timer <= 0 and (self.invulnerable // 4) % 2 == 0:
            return

        # Choose frames based on class
        frames = FRAMES_MANTIS if self.pclass == 'mantis' else FRAMES_SPIDER if self.pclass == 'spider' else FRAMES_SCORPION
        
        # Simple animation logic based on movement
        is_moving = abs(self.dx) > 0.1 or abs(self.dy) > 0.1
        f_idx = (pygame.time.get_ticks() // 150) % 2 if is_moving else 0
        
        draw_sprite(surf, frames, f_idx, px, py, self.angle)

# --- BFS PATHFINDING ---
_NAV_GRID = None
_NAV_COLS = 0
_NAV_ROWS = 0

def build_nav_grid():
    global _NAV_GRID, _NAV_COLS, _NAV_ROWS
    _NAV_ROWS = len(MAP)
    _NAV_COLS = len(MAP[0]) if MAP else 0
    _NAV_GRID = [[MAP[r][c] != 'W' for c in range(_NAV_COLS)] for r in range(_NAV_ROWS)]

def bfs_path(sx, sy, gx, gy):
    """Returns next (dx,dy) step toward goal using BFS on tile grid."""
    if _NAV_GRID is None: return None
    sr, sc = int(sy // TILE), int(sx // TILE)
    gr, gc = int(gy // TILE), int(gx // TILE)
    if sr == gr and sc == gc: return None
    sr = max(0, min(sr, _NAV_ROWS-1))
    sc = max(0, min(sc, _NAV_COLS-1))
    gr = max(0, min(gr, _NAV_ROWS-1))
    gc = max(0, min(gc, _NAV_COLS-1))
    if not _NAV_GRID[gr][gc]: return None
    
    queue = deque([(sr, sc, None)])
    visited = {(sr, sc): None}
    dirs = [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]
    found = False
    while queue:
        r, c, first = queue.popleft()
        if r == gr and c == gc:
            found = True
            # trace back the first step
            step = (r, c)
            cur = (r, c)
            while visited[cur] is not None:
                step = cur
                cur = visited[cur]
            # convert tile step to direction
            dr = step[0] - sr
            dc = step[1] - sc
            length = math.hypot(dr, dc)
            return (dc/length, dr/length) if length > 0 else None
        for dr, dc in dirs:
            nr, nc = r+dr, c+dc
            if 0 <= nr < _NAV_ROWS and 0 <= nc < _NAV_COLS and _NAV_GRID[nr][nc] and (nr,nc) not in visited:
                visited[(nr,nc)] = (r,c)
                queue.append((nr, nc, first))
    return None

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
            self.attack_cd_max = 45
        elif etype == 'spitter':
            self.radius = 12
            self.hp = self.max_hp = 35
            self.speed = 2.5
            self.dmg = 12
            self.attack_range = 300
            self.attack_cd_max = 90
        else:  # grunt
            self.radius = 15
            self.hp = self.max_hp = 50
            self.speed = 3.2
            self.dmg = 15
            self.attack_range = 35
            self.attack_cd_max = 60

        self.rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius*2, self.radius*2)
        self.state = 'wander'
        self.angle = random.uniform(0, math.pi*2)
        self.state_timer = 60
        self.stun_timer = 0
        self.poison_timer = 0
        self.attack_cd = 0
        self.path_timer = 0  # throttle pathfinding
        self.path_dir = None
        self.projectiles_out = []  # spitter own projectiles

    def move(self, dx, dy, walls):
        self.x += dx * self.speed
        self.rect.x = self.x - self.radius
        for w in walls:
            if self.rect.colliderect(w):
                if dx > 0: self.rect.right = w.left
                if dx < 0: self.rect.left = w.right
                self.x = self.rect.x + self.radius
                self.path_dir = None  # recalculate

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
                self.hp -= 5

        if self.attack_cd > 0: self.attack_cd -= 1

        dist = math.hypot(player.x - self.x, player.y - self.y)
        has_los = check_los(self.x, self.y, player.x, player.y, walls)

        # State transitions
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
                # Direct movement
                self.path_dir = (math.cos(self.angle), math.sin(self.angle))
            else:
                # BFS pathfinding - recalculate every 30 frames
                self.path_timer -= 1
                if self.path_timer <= 0:
                    self.path_timer = 30
                    self.path_dir = bfs_path(self.x, self.y, player.x, player.y)

            if self.path_dir:
                self.move(self.path_dir[0], self.path_dir[1], walls)

            # Melee attack (grunt/boss)
            if self.etype in ('grunt', 'boss'):
                if dist < self.attack_range and self.attack_cd <= 0:
                    if player.invulnerable <= 0:
                        player.hp -= self.dmg
                        player.invulnerable = 20
                    self.attack_cd = self.attack_cd_max

            # Ranged attack (spitter)
            elif self.etype == 'spitter':
                if dist < self.attack_range and has_los and self.attack_cd <= 0:
                    self.attack_cd = self.attack_cd_max
                    proj = Projectile(self.x, self.y, self.angle, 7,
                                      (150, 255, 80), self.dmg, 'acid')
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

        # Update own projectiles
        for proj in self.projectiles_out[:]:
            proj.update(walls)
            if not proj.active:
                self.projectiles_out.remove(proj)

    def draw(self, surf, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)

        if self.etype == 'boss':
            # Boss glow rings
            t = pygame.time.get_ticks() / 500
            for r in range(3):
                alpha_r = self.radius + 8 + int(math.sin(t + r) * 6)
                pygame.draw.circle(surf, (200, 0, 0), (px, py), alpha_r, 2)

        # Status tints
        if self.stun_timer > 0:
            pygame.draw.circle(surf, (100, 100, 255), (px, py), self.radius + 6)
        elif self.poison_timer > 0:
            pygame.draw.circle(surf, (100, 255, 100), (px, py), self.radius + 6)

        is_moving = self.state == 'chase' or self.state_timer > 0
        f_idx = (pygame.time.get_ticks() // 150) % 2 if is_moving else 0

        if self.etype == 'boss':
            # Scale boss sprite
            base = FRAMES_ENEMY[f_idx]
            scaled = pygame.transform.scale(base, (base.get_width()*2, base.get_height()*2))
            rotated = pygame.transform.rotate(scaled, -math.degrees(self.angle) - 90)
            rr = rotated.get_rect(center=(px, py))
            surf.blit(rotated, rr.topleft)
        elif self.etype == 'spitter':
            draw_sprite(surf, FRAMES_ENEMY, f_idx, px, py, self.angle)
            # acid tint overlay
            pygame.draw.circle(surf, (100, 255, 80), (px, py), self.radius, 2)
        else:
            draw_sprite(surf, FRAMES_ENEMY, f_idx, px, py, self.angle)

        # HP bar for boss
        if self.etype == 'boss':
            bar_w = 80
            bar_x = px - bar_w//2
            bar_y = py - self.radius - 14
            pygame.draw.rect(surf, (80,0,0), (bar_x, bar_y, bar_w, 8))
            pygame.draw.rect(surf, (255,40,40), (bar_x, bar_y, int(bar_w*(self.hp/self.max_hp)), 8))
            pygame.draw.rect(surf, (255,255,255), (bar_x, bar_y, bar_w, 8), 1)

        # Draw own projectiles
        for proj in self.projectiles_out:
            proj.draw(surf, cx, cy)

# --- GAME MANAGER ---

# All possible upgrades
ALL_UPGRADES = [
    {'id':'dmg',    'name':'LETHALITY',   'desc':'+25% Attack Damage',  'color':(255, 80, 80)},
    {'id':'speed',  'name':'SWIFTNESS',   'desc':'+15% Move Speed',     'color':(80, 200, 255)},
    {'id':'hp',     'name':'FORTITUDE',   'desc':'+40 Max HP (heals)',   'color':(80, 255, 120)},
    {'id':'cdmax',  'name':'HASTE',       'desc':'-20% Ability Cooldown','color':(255, 200, 0)},
    {'id':'atk_cd', 'name':'FRENZY',      'desc':'-20% Attack Cooldown', 'color':(255, 130, 0)},
    {'id':'shield', 'name':'CARAPACE',    'desc':'Shield on wave start', 'color':(0, 200, 255)},
]

class Game:
    def __init__(self):
        self.state = 'MENU'
        self.player_class = 'mantis'
        self.camera_x = 0
        self.camera_y = 0
        self.shake = 0
        self.blood_surf = pygame.Surface((MAP_W, MAP_H), pygame.SRCALPHA)
        self.blood_surf.fill((0,0,0,0))
        self.btn_restart = pygame.Rect(0,0,0,0)
        self.upgrade_choices = []
        self.upgrade_rects = []
        build_nav_grid()
        self.reset_game()

    def reset_game(self):
        self.walls = []
        for row_i, row in enumerate(MAP):
            for col_i, char in enumerate(row):
                if char == 'W':
                    self.walls.append(pygame.Rect(col_i * TILE, row_i * TILE, TILE, TILE))

        self.player = Player(150, 150, self.player_class)
        self.enemies = []
        self.projectiles = []
        self.particles = []
        self.slashes = []
        self.powerups = []
        self.kills = 0
        self.wave = 1
        self.blood_surf.fill((0,0,0,0))

        self.spawn_wave()
        for _ in range(6): self.spawn_powerup()

    def spawn_wave(self):
        is_boss_wave = self.wave % 5 == 0
        count = random.randint(30, 40)
        for i in range(count):
            # 20% chance spitter, rest grunts
            etype = 'spitter' if (not is_boss_wave and random.random() < 0.2) else 'grunt'
            self._spawn_one_enemy(etype)
        if is_boss_wave:
            self._spawn_one_enemy('boss')

    def _spawn_one_enemy(self, etype='grunt'):
        r = 36 if etype == 'boss' else 15
        for _ in range(500):
            x = random.randint(TILE*2, MAP_W - TILE*2)
            y = random.randint(TILE*2, MAP_H - TILE*2)
            rect = pygame.Rect(x-r, y-r, r*2, r*2)
            if not any(w.colliderect(rect) for w in self.walls):
                if math.hypot(x - self.player.x, y - self.player.y) > 400:
                    self.enemies.append(Enemy(x, y, etype))
                    break

    def spawn_enemy(self):
        self._spawn_one_enemy('grunt')

    def spawn_powerup(self):
        while True:
            x = random.randint(TILE, MAP_W - TILE)
            y = random.randint(TILE, MAP_H - TILE)
            rect = pygame.Rect(x-12, y-12, 24, 24)
            if not any(w.colliderect(rect) for w in self.walls):
                self.powerups.append(PowerUp(x, y, random.choice(['hp', 'shield', 'cd'])))
                break

    def add_blood(self, x, y, color):
        for _ in range(random.randint(6, 15)):
            bx = x + random.randint(-25, 25)
            by = y + random.randint(-25, 25)
            size = random.randint(3, 8)
            pygame.draw.circle(self.blood_surf, color, (int(bx), int(by)), size)

    def spawn_particles(self, x, y, color, count=10, speed=5):
        for _ in range(count):
            self.particles.append(Particle(x, y, color, random.uniform(speed/2, speed), random.uniform(0, math.pi*2), random.randint(15, 30)))

import pygame
import sys
import math
import random

# ==========================================
# CONFIGURATIONS & GLOBAL CONSTANTS
# ==========================================
WIDTH, HEIGHT = 1024, 768
FPS = 60
MAP_W, MAP_H = 2048, 2048

# Color Palette
C_BG = (15, 15, 22)
C_WALL = (40, 40, 50)
C_WALL_NEON = (0, 255, 200)
C_TEXT = (220, 220, 250)
C_BLOOD_RED = (200, 20, 20)
C_BLOOD_GREEN = (40, 180, 40)

C_MANTIS = (255, 240, 100)
C_SPIDER = (200, 80, 255)
C_SCORPION = (255, 100, 60)

# Upgrade Pool Registration
ALL_UPGRADES = [
    {'id': 'dmg', 'name': 'Adrenaline Rush', 'desc': '+25% Damage Multiplier', 'color': (255, 50, 50)},
    {'id': 'speed', 'name': 'Hyper-drive', 'desc': '+15% Move Speed', 'color': (50, 255, 100)},
    {'id': 'hp', 'name': 'Carapace Plating', 'desc': '+40 Max HP / Heal', 'color': (50, 150, 255)},
    {'id': 'cdmax', 'name': 'Neural Sync', 'desc': '-20% Ability Cooldown', 'color': (255, 100, 255)},
    {'id': 'atk_cd', 'name': 'Rapid Strikes', 'desc': '-20% Attack Delay', 'color': (255, 200, 50)},
    {'id': 'shield', 'name': 'Static Shield', 'desc': 'Grant Rechargeable Shield', 'color': (50, 255, 255)},
]

# Helper text renderer function
def draw_text(surface, text, size, x, y, color=C_TEXT, align="center"):
    font = pygame.font.SysFont("Arial", size, bold=True)
    text_surf = font.render(str(text), True, color)
    text_rect = text_surf.get_rect()
    if align == "center": text_rect.center = (x, y)
    elif align == "topleft": text_rect.topleft = (x, y)
    elif align == "topright": text_rect.topright = (x, y)
    surface.blit(text_surf, text_rect)


# ==========================================
# SUB-SYSTEM GAME OBJECTS CLASSES
# ==========================================
class Player:
    def __init__(self, pclass):
        self.pclass = pclass
        self.x, self.y = MAP_W // 2, MAP_H // 2
        self.radius = 20
        self.angle = 0.0
        
        # Base stats dependent on class configuration
        self.max_hp = 100
        self.hp = 100
        self.speed = 5.0
        self.dmg_mult = 1.0
        self.attack_cd = 0
        self.attack_cd_max = 25
        self.ability_cd = 0
        self.ability_cd_max = 180
        
        # Triggers
        self.dash_timer = 0
        self.dx, self.dy = 0, 0
        self.invulnerable = 0
        self.shield_timer = 0

        if pclass == 'mantis': self.color = C_MANTIS
        elif pclass == 'spider': self.color = C_SPIDER; self.attack_cd_max = 20
        elif pclass == 'scorpion': self.color = C_SCORPION

    def move(self, dx, dy, walls):
        current_speed = self.speed * 2.5 if self.dash_timer > 0 else self.speed
        move_x = (self.dx if self.dash_timer > 0 else dx)
        move_y = (self.dy if self.dash_timer > 0 else dy)
        
        # Normalize vector 
        if move_x != 0 or move_y != 0:
            length = math.hypot(move_x, move_y)
            self.x += (move_x / length) * current_speed
            self.y += (move_y / length) * current_speed

        # Map Boundaries Hardlock
        self.x = max(self.radius, min(MAP_W - self.radius, self.x))
        self.y = max(self.radius, min(MAP_H - self.radius, self.y))

    def update(self):
        if self.attack_cd > 0: self.attack_cd -= 1
        if self.ability_cd > 0: self.ability_cd -= 1
        if self.dash_timer > 0: self.dash_timer -= 1
        if self.invulnerable > 0: self.invulnerable -= 1
        if self.shield_timer > 0: self.shield_timer -= 1

    def draw(self, surface, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        if self.invulnerable > 0 and pygame.time.get_ticks() % 100 < 50:
            return  # Blink rendering logic for damage frames
        pygame.draw.circle(surface, self.color, (px, py), self.radius)
        # Direction Indicator Pointer
        ex = px + int(math.cos(self.angle) * (self.radius + 10))
        ey = py + int(math.sin(self.angle) * (self.radius + 10))
        pygame.draw.line(surface, (255, 255, 255), (px, py), (ex, ey), 4)
        if self.shield_timer > 0:
            pygame.draw.circle(surface, (0, 255, 255), (px, py), self.radius + 6, 2)


class Enemy:
    def __init__(self, x, y, etype='grunt'):
        self.x, self.y = x, y
        self.etype = etype
        self.stun_timer = 0
        self.poison_timer = 0
        self.projectiles_out = []
        
        if etype == 'boss':
            self.radius = 45
            self.hp = 1200
            self.speed = 2.2
            self.color = (220, 30, 30)
        elif etype == 'spitter':
            self.radius = 18
            self.hp = 50
            self.speed = 3.0
            self.color = (150, 220, 50)
            self.shoot_cd = random.randint(30, 90)
        else:
            self.radius = 15
            self.hp = 35
            self.speed = 3.8
            self.color = C_BLOOD_GREEN

    def update(self, player, walls):
        if self.stun_timer > 0:
            self.stun_timer -= 1
            return
        
        if self.poison_timer > 0:
            self.poison_timer -= 1
            if self.poison_timer % 10 == 0: self.hp -= 1

        # Simple Steering Behaviors AI tracking towards the player 
        dist = math.hypot(player.x - self.x, player.y - self.y)
        if dist > 0:
            angle = math.atan2(player.y - self.y, player.x - self.x)
            
            if self.etype == 'spitter' and dist < 300:
                # Spitter keeps its distance while pelting projectiles
                self.x -= math.cos(angle) * (self.speed * 0.5)
                self.y -= math.sin(angle) * (self.speed * 0.5)
            else:
                self.x += math.cos(angle) * self.speed
                self.y += math.sin(angle) * self.speed

        # Ranged shooting mechanism execution
        if self.etype == 'spitter':
            self.shoot_cd -= 1
            if self.shoot_cd <= 0:
                self.shoot_cd = 100
                ang = math.atan2(player.y - self.y, player.x - self.x)
                self.projectiles_out.append(Projectile(self.x, self.y, ang, 6, (150, 255, 80), 12))

        # Dynamic cleanup for children objects arrays
        for p in self.projectiles_out[:]:
            p.update(walls)
            if not p.active: self.projectiles_out.remove(p)

    def draw(self, surface, cx, cy):
        ex, ey = int(self.x - cx), int(self.y - cy)
        pygame.draw.circle(surface, self.color, (ex, ey), self.radius)
        for p in self.projectiles_out:
            p.draw(surface, cx, cy)


class Projectile:
    def __init__(self, x, y, angle, speed, color, dmg, ptype="normal"):
        self.x, self.y = x, y
        self.angle = angle
        self.speed = speed
        self.color = color
        self.dmg = dmg
        self.ptype = ptype
        self.radius = 6 if ptype == "normal" else 10
        self.active = True
        self.life = 120

    def update(self, walls):
        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed
        self.life -= 1
        if self.life <= 0 or self.x < 0 or self.x > MAP_W or self.y < 0 or self.y > MAP_H:
            self.active = False

    def draw(self, surface, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        pygame.draw.circle(surface, self.color, (px, py), self.radius)


class Slash:
    def __init__(self, x, y, angle, color, radius, arc, life, kind):
        self.x, self.y = x, y
        self.angle = angle
        self.color = color
        self.radius = radius
        self.life = life
        self.kind = kind  # "swipe" vs "thrust"

    def update(self):
        self.life -= 1

    def draw(self, surface, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        if self.kind == 'swipe':
            # Drawing melee sweeping visual context mapping arcs
            pygame.draw.circle(surface, self.color, (px, py), self.radius, 2)
        else:
            ex = px + int(math.cos(self.angle) * self.radius)
            ey = py + int(math.sin(self.angle) * self.radius)
            pygame.draw.line(surface, self.color, (px, py), (ex, ey), 6)


class Powerup:
    def __init__(self, x, y, kind):
        self.x, self.y = x, y
        self.kind = kind
        self.radius = 12
        self.color = (255, 50, 50) if kind == 'hp' else ((0, 255, 255) if kind == 'shield' else (255, 255, 0))

    def draw(self, surface, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        pygame.draw.circle(surface, self.color, (px, py), self.radius)
        draw_text(surface, self.kind[0].upper(), 14, px, py, (0, 0, 0))


class Particle:
    def __init__(self, x, y, color, dx=0, dy=0, life=20, radius=4):
        self.x, self.y = x, y
        self.color = color
        self.dx = dx if dx != 0 else random.uniform(-2, 2)
        self.dy = dy if dy != 0 else random.uniform(-2, 2)
        self.life = life
        self.radius = radius

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.life -= 1

    def draw(self, surface, cx, cy):
        px, py = int(self.x - cx), int(self.y - cy)
        if 0 <= px < WIDTH and 0 <= py < HEIGHT:
            pygame.draw.circle(surface, self.color, (px, py), max(1, int(self.radius * (self.life / 20.0))))


# ==========================================
# MAIN APPLICATION MANAGEMENT OBJECT
# ==========================================
class Game:
    def __init__(self):
        pygame.init()
        global screen, clock
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("DESPAIR")
        clock = pygame.time.Clock()
        
        # Generation fallback for Missing Engine Assets textures
        global LOGO_SURF, FRAMES_MANTIS, FRAMES_SPIDER, FRAMES_SCORPION
        LOGO_SURF = pygame.Surface((120, 120), pygame.SRCALPHA)
        pygame.draw.polygon(LOGO_SURF, (255, 50, 50), [(60, 10), (110, 110), (10, 110)])
        
        def make_dummy_frames(color):
            f1 = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.circle(f1, color, (20, 20), 16)
            f2 = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.circle(f2, color, (20, 20), 18)
            return [f1, f2]

        FRAMES_MANTIS = make_dummy_frames(C_MANTIS)
        FRAMES_SPIDER = make_dummy_frames(C_SPIDER)
        FRAMES_SCORPION = make_dummy_frames(C_SCORPION)

        self.state = 'MENU'
        self.walls = []  # Added fallback list references
        self.reset_game()

    def reset_game(self):
        self.wave = 1
        self.kills = 0
        self.shake = 0.0
        self.camera_x = 0.0
        self.camera_y = 0.0
        
        # Init base simulation arrays
        self.enemies = []
        self.projectiles = []
        self.slashes = []
        self.particles = []
        self.powerups = []
        
        # Dynamic Blood Floor Render Layer Context
        self.blood_surf = pygame.Surface((MAP_W, MAP_H))
        self.blood_surf.fill(C_BG)
        
        # Instantiate Active Player Container
        p_choice = getattr(self, 'player_class', 'mantis')
        self.player = Player(p_choice)
        self.spawn_wave()

    def spawn_wave(self):
        # Scale difficulty count relative to state depth wave counter
        spawn_count = 5 + (self.wave * 3)
        is_boss_wave = (self.wave % 5 == 0)
        
        if is_boss_wave:
            self.enemies.append(Enemy(random.randint(100, MAP_W-100), random.randint(100, MAP_H-100), 'boss'))
            spawn_count //= 2

        for _ in range(spawn_count):
            rx, ry = random.randint(50, MAP_W-50), random.randint(50, MAP_H-50)
            # Ensure enemy doesn't spawn directly on top of the player
            while math.hypot(rx - self.player.x, ry - self.player.y) < 250:
                rx, ry = random.randint(50, MAP_W-50), random.randint(50, MAP_H-50)
            
            etype = 'spitter' if random.random() > 0.7 else 'grunt'
            self.enemies.append(Enemy(rx, ry, etype))

    def spawn_powerup(self):
        rx = random.randint(100, MAP_W - 100)
        ry = random.randint(100, MAP_H - 100)
        kind = random.choice(['hp', 'shield', 'cd'])
        self.powerups.append(Powerup(rx, ry, kind))

    def add_blood(self, x, y, color):
        for _ in range(5):
            bx = int(x + random.randint(-15, 15))
            by = int(y + random.randint(-15, 15))
            brad = random.randint(4, 12)
            pygame.draw.circle(self.blood_surf, color, (bx, by), brad)

    def spawn_particles(self, x, y, color, count, speed=5):
        for _ in range(count):
            dx = random.uniform(-speed, speed)
            dy = random.uniform(-speed, speed)
            self.particles.append(Particle(x, y, color, dx, dy, random.randint(10, 25)))

    # ========================================================
    # INJECTED USER METHODS OR DEPENDENCY BLOCKS FOR HOOKING
    # ========================================================
    def apply_upgrade(self, upg_id):
        p = self.player
        if upg_id == 'dmg':
            p.dmg_mult = getattr(p, 'dmg_mult', 1.0) * 1.25
        elif upg_id == 'speed':
            p.speed *= 1.15
        elif upg_id == 'hp':
            p.max_hp += 40
            p.hp = min(p.max_hp, p.hp + 40)
        elif upg_id == 'cdmax':
            p.ability_cd_max = max(20, int(p.ability_cd_max * 0.8))
        elif upg_id == 'atk_cd':
            p.attack_cd_max = max(8, int(p.attack_cd_max * 0.8))
        elif upg_id == 'shield':
            p.shield_timer = 300

    def enter_upgrade_screen(self):
        pool = ALL_UPGRADES[:]
        random.shuffle(pool)
        self.upgrade_choices = pool[:3]
        self.state = 'UPGRADE'

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if self.state == 'MENU':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mx, my = event.pos
                        if hasattr(self, 'rect_m') and self.rect_m.collidepoint(mx, my):
                            self.player_class = 'mantis'
                            self.state = 'PLAY'
                            self.reset_game()
                        elif hasattr(self, 'rect_sp') and self.rect_sp.collidepoint(mx, my):
                            self.player_class = 'spider'
                            self.state = 'PLAY'
                            self.reset_game()
                        elif hasattr(self, 'rect_sc') and self.rect_sc.collidepoint(mx, my):
                            self.player_class = 'scorpion'
                            self.state = 'PLAY'
                            self.reset_game()

                elif self.state == 'PLAY':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.player_attack()
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                        self.player_ability()

                elif self.state == 'UPGRADE':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mx, my = event.pos
                        for i, rect in enumerate(self.upgrade_rects):
                            if rect.collidepoint(mx, my) and i < len(self.upgrade_choices):
                                self.apply_upgrade(self.upgrade_choices[i]['id'])
                                self.state = 'PLAY'
                                self.spawn_wave()
                                for _ in range(2): self.spawn_powerup()
                                break

                elif self.state == 'GAMEOVER':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mx, my = event.pos
                        if self.btn_restart.collidepoint(mx, my):
                            self.state = 'MENU'

            if self.state == 'MENU':
                self.draw_menu()
            elif self.state == 'PLAY':
                self.update_play()
                self.draw_play()
            elif self.state == 'UPGRADE':
                self.draw_upgrade()
            elif self.state == 'GAMEOVER':
                self.draw_gameover()

            pygame.display.flip()
            clock.tick(FPS)

    def player_attack(self):
        p = self.player
        if p.attack_cd > 0: return
        p.attack_cd = p.attack_cd_max
        self.shake = max(self.shake, 4)

        dmg_mult = getattr(p, 'dmg_mult', 1.0)

        if p.pclass == 'mantis':
            self.slashes.append(Slash(p.x, p.y, p.angle, (255, 255, 255), 65, math.pi/1.8, 8, 'swipe'))
            for e in self.enemies:
                if math.hypot(e.x - p.x, e.y - p.y) < 65:
                    diff = (math.atan2(e.y - p.y, e.x - p.x) - p.angle + math.pi) % (2*math.pi) - math.pi
                    if abs(diff) < math.pi / 2.5:
                        e.hp -= 45 * dmg_mult
                        self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                        self.spawn_particles(e.x, e.y, C_BLOOD_GREEN, 5)

        elif p.pclass == 'spider':
            self.projectiles.append(Projectile(p.x, p.y, p.angle, 14, p.color, 20))

        elif p.pclass == 'scorpion':
            self.slashes.append(Slash(p.x, p.y, p.angle, p.color, 85, 0, 8, 'thrust'))
            for e in self.enemies:
                if math.hypot(e.x - p.x, e.y - p.y) < 70:
                    diff = (math.atan2(e.y - p.y, e.x - p.x) - p.angle + math.pi) % (2*math.pi) - math.pi
                    if abs(diff) < math.pi / 5:
                        e.hp -= 50 * dmg_mult
                        self.add_blood(e.x, e.y, C_BLOOD_GREEN)

    def player_ability(self):
        p = self.player
        if p.ability_cd > 0: return
        p.ability_cd = p.ability_cd_max
        self.shake = max(self.shake, 8)

        if p.pclass == 'mantis':
            p.dash_timer = 12
            p.invulnerable = 15
            p.dx, p.dy = math.cos(p.angle), math.sin(p.angle)
        elif p.pclass == 'spider':
            self.projectiles.append(Projectile(p.x, p.y, p.angle, 10, (255, 255, 255), 15, "web"))
        elif p.pclass == 'scorpion':
            self.projectiles.append(Projectile(p.x, p.y, p.angle, 12, (50, 255, 50), 20, "poison"))

    def update_play(self):
        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        if self.player.dash_timer <= 0:
            if keys[pygame.K_w]: dy -= 1
            if keys[pygame.K_s]: dy += 1
            if keys[pygame.K_a]: dx -= 1
            if keys[pygame.K_d]: dx += 1
        self.player.move(dx, dy, self.walls)
        
        mx, my = pygame.mouse.get_pos()
        self.player.angle = math.atan2(my + self.camera_y - self.player.y, mx + self.camera_x - self.player.x)
        self.player.update()

        if self.player.hp <= 0:
            self.state = 'GAMEOVER'
            self.add_blood(self.player.x, self.player.y, C_BLOOD_RED)

        if self.player.dash_timer > 0:
            self.particles.append(Particle(self.player.x, self.player.y, self.player.color, 0, 0, 15, self.player.radius))

        for e in self.enemies:
            e.update(self.player, self.walls)

        # Contact Collision damage loop (Enemies hitting player)
        p = self.player
        for e in self.enemies:
            if math.hypot(e.x - p.x, e.y - p.y) < p.radius + e.radius:
                if p.invulnerable <= 0:
                    dmg_to_take = 25 if e.etype == 'boss' else 10
                    if p.shield_timer > 0: 
                        p.shield_timer = 0  # Shield absorbs the dynamic single blow cleanly
                    else: 
                        p.hp -= dmg_to_take
                    p.invulnerable = 30
                    self.shake = max(self.shake, 5)

        # Player projectiles vs enemies
        dmg_mult = getattr(self.player, 'dmg_mult', 1.0)
        for proj in self.projectiles[:]:
            proj.update(self.walls)
            if not proj.active:
                if proj in self.projectiles: self.projectiles.remove(proj)
                continue
            for e in self.enemies:
                if math.hypot(proj.x - e.x, proj.y - e.y) < e.radius + proj.radius:
                    e.hp -= proj.dmg * dmg_mult
                    self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                    if proj.ptype == "web": e.stun_timer = 150
                    if proj.ptype == "poison": e.poison_timer = 300
                    proj.active = False
                    break

        # Enemy spitter projectiles vs player
        for e in self.enemies:
            for proj in e.projectiles_out[:]:
                if math.hypot(proj.x - p.x, proj.y - p.y) < p.radius + proj.radius:
                    if p.invulnerable <= 0:
                        if p.shield_timer > 0: p.shield_timer = 0
                        else: p.hp -= proj.dmg
                        p.invulnerable = 20
                        self.spawn_particles(p.x, p.y, (150,255,80), 8)
                    proj.active = False

        for pup in self.powerups[:]:
            if math.hypot(pup.x - self.player.x, pup.y - self.player.y) < self.player.radius + pup.radius:
                if pup.kind == 'hp': self.player.hp = min(self.player.max_hp, self.player.hp + 50)
                elif pup.kind == 'shield': self.player.shield_timer = 300
                elif pup.kind == 'cd': self.player.ability_cd = 0
                self.powerups.remove(pup)
                self.spawn_particles(pup.x, pup.y, (255, 255, 255), 20)
                self.spawn_powerup()

        alive = []
        for e in self.enemies:
            if e.hp <= 0:
                self.kills += 1
                self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                boom_color = (255, 80, 0) if e.etype == 'boss' else (100, 255, 100)
                cnt = 50 if e.etype == 'boss' else 20
                self.spawn_particles(e.x, e.y, boom_color, cnt, 10)
                self.shake = max(self.shake, 12 if e.etype == 'boss' else 6)
            else:
                alive.append(e)
        self.enemies = alive

        if len(self.enemies) == 0:
            self.wave += 1
            self.enter_upgrade_screen()

        for p_part in self.particles[:]:
            p_part.update()
            if p_part.life <= 0: self.particles.remove(p_part)

        for s in self.slashes[:]:
            s.update()
            if s.life <= 0: self.slashes.remove(s)

        self.camera_x += (self.player.x - WIDTH/2 - self.camera_x) * 0.1
        self.camera_y += (self.player.y - HEIGHT/2 - self.camera_y) * 0.1
        self.camera_x = max(0, min(self.camera_x, MAP_W - WIDTH))
        self.camera_y = max(0, min(self.camera_y, MAP_H - HEIGHT))

        if self.shake > 0:
            self.camera_x += random.randint(-int(self.shake), int(self.shake))
            self.camera_y += random.randint(-int(self.shake), int(self.shake))
            self.shake -= 0.5

    def draw_upgrade(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        draw_text(screen, f"WAVE {self.wave - 1} CLEARED!", 52, WIDTH/2, HEIGHT/2 - 200, (255, 220, 50))
        draw_text(screen, "CHOOSE AN UPGRADE", 28, WIDTH/2, HEIGHT/2 - 140, C_TEXT)

        mx, my = pygame.mouse.get_pos()
        self.upgrade_rects = []
        card_w, card_h = 240, 160
        total_w = len(self.upgrade_choices) * card_w + (len(self.upgrade_choices)-1) * 30
        start_x = WIDTH//2 - total_w//2

        for i, upg in enumerate(self.upgrade_choices):
            rx = start_x + i * (card_w + 30)
            ry = HEIGHT//2 - card_h//2 + 20
            rect = pygame.Rect(rx, ry, card_w, card_h)
            self.upgrade_rects.append(rect)

            hover = rect.collidepoint(mx, my)
            col = upg['color']
            bg_col = tuple(min(255, c//3 + (30 if hover else 10)) for c in col)
            pygame.draw.rect(screen, bg_col, rect, border_radius=12)
            pygame.draw.rect(screen, col, rect, 3, border_radius=12)

            if hover:
                glow = pygame.Surface((card_w+16, card_h+16), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*col, 60), (0,0,card_w+16,card_h+16), border_radius=14)
                screen.blit(glow, (rx-8, ry-8))

            draw_text(screen, upg['name'], 26, rect.centerx, rect.y + 40, col)
            draw_text(screen, upg['desc'], 18, rect.centerx, rect.y + 90, (220,220,220))
            draw_text(screen, "CLICK TO SELECT", 13, rect.centerx, rect.y + 130, col if hover else (100,100,100))

        if self.wave % 5 == 1 and self.wave > 1:
            draw_text(screen, "BOSS WAVE INCOMING!", 22, WIDTH/2, HEIGHT/2 + 130, (255, 60, 60))

    def draw_menu(self):
        screen.fill(C_BG)
        logo_rect = LOGO_SURF.get_rect(center=(WIDTH/2, 140))
        screen.blit(LOGO_SURF, logo_rect)
        
        draw_text(screen, "DESPAIR", 70, WIDTH/2, 270, C_MANTIS)
        draw_text(screen, "CHOOSE YOUR KILLER", 24, WIDTH/2, 330, C_TEXT)

        mx, my = pygame.mouse.get_pos()
        self.rect_m = pygame.Rect(WIDTH/2 - 280, 380, 160, 220)
        self.rect_sp = pygame.Rect(WIDTH/2 - 80, 380, 160, 220)
        self.rect_sc = pygame.Rect(WIDTH/2 + 120, 380, 160, 220)

        def draw_box(rect, frames, color, title, d1, d2):
            hover = rect.collidepoint(mx, my)
            pygame.draw.rect(screen, color if hover else (40,40,50), rect, 0)
            pygame.draw.rect(screen, color if hover else (100,100,120), rect, 3)
            
            f_idx = (pygame.time.get_ticks() // 150) % 2 if hover else 0
            spr = frames[f_idx]
            screen.blit(spr, spr.get_rect(center=(rect.centerx, rect.y + 70)))
            
            draw_text(screen, title, 22, rect.centerx, rect.y + 130, (255,255,255) if hover else color)
            draw_text(screen, d1, 14, rect.centerx, rect.y + 170, (220,220,220))
            draw_text(screen, d2, 14, rect.centerx, rect.y + 190, (220,220,220))

        draw_box(self.rect_m, FRAMES_MANTIS, C_MANTIS, "MANTIS", "Melee Sweep", "Dash i-frames")
        draw_box(self.rect_sp, FRAMES_SPIDER, C_SPIDER, "SPIDER", "Ranged Web", "Stun (2.5s)")
        draw_box(self.rect_sc, FRAMES_SCORPION, C_SCORPION, "SCORPION", "Melee Thrust", "Poison DOT")

        draw_text(screen, "WASD: Move | MOUSE: Aim & Left Click (Attack) | SPACE: Ability", 16, WIDTH/2, 650, (100, 100, 100))

    def draw_play(self):
        screen.fill(C_BG)
        cx, cy = self.camera_x, self.camera_y
        screen.blit(self.blood_surf, (-cx, -cy))

        for w in self.walls:
            rect = pygame.Rect(w.x - cx, w.y - cy, w.width, w.height)
            if rect.right > 0 and rect.left < WIDTH and rect.bottom > 0 and rect.top < HEIGHT:
                pygame.draw.rect(screen, C_WALL, rect)
                pygame.draw.rect(screen, C_WALL_NEON, rect, 2)

        for p in self.powerups: p.draw(screen, cx, cy)
        for p in self.particles: p.draw(screen, cx, cy)
        for s in self.slashes: s.draw(screen, cx, cy)
        for e in self.enemies: e.draw(screen, cx, cy)
        for proj in self.projectiles: proj.draw(screen, cx, cy)
        
        self.player.draw(screen, cx, cy)

        # HUD Layer Draw
        pygame.draw.rect(screen, (80, 20, 20), (20, 20, 250, 25))
        hp_w = max(0, int((self.player.hp / self.player.max_hp) * 250))
        pygame.draw.rect(screen, (255, 50, 50), (20, 20, hp_w, 25))
        pygame.draw.rect(screen, (255, 255, 255), (20, 20, 250, 25), 2)
        draw_text(screen, f"HP: {int(self.player.hp)}", 18, 30, 23, align="topleft")

        pygame.draw.rect(screen, (40, 40, 40), (20, 60, 200, 15))
        if self.player.ability_cd == 0:
            cd_w, cd_c = 200, self.player.color
        else:
            cd_w = int((1 - (self.player.ability_cd / self.player.ability_cd_max)) * 200)
            cd_c = (150, 150, 150)
        pygame.draw.rect(screen, cd_c, (20, 60, cd_w, 15))
        pygame.draw.rect(screen, (255, 255, 255), (20, 60, 200, 15), 1)
        draw_text(screen, "ABILITY", 12, 25, 62, (0,0,0), align="topleft")

        draw_text(screen, f"CLASS: {self.player.pclass.upper()}", 24, WIDTH - 30, 20, self.player.color, align="topright")
        draw_text(screen, f"WAVE: {self.wave}", 24, WIDTH - 30, 50, (255, 200, 50), align="topright")
        draw_text(screen, f"KILLS: {self.kills}", 20, WIDTH - 30, 80, align="topright")

    def draw_gameover(self):
        screen.fill((30, 10, 10))
        draw_text(screen, "YOU DIED", 120, WIDTH/2, HEIGHT/2 - 80, (255, 50, 50))
        draw_text(screen, f"WAVE REACHED: {self.wave}   |   KILLS: {self.kills}", 32, WIDTH/2, HEIGHT/2)
        
        mx, my = pygame.mouse.get_pos()
        self.btn_restart = pygame.Rect(WIDTH/2 - 125, HEIGHT/2 + 80, 250, 60)
        hover = self.btn_restart.collidepoint(mx, my)
        color = (255, 100, 100) if hover else (150, 50, 50)
        
        pygame.draw.rect(screen, color, self.btn_restart, border_radius=10)
        pygame.draw.rect(screen, (255, 255, 255), self.btn_restart, 3, border_radius=10)
        draw_text(screen, "RESPAWN", 26, WIDTH/2, HEIGHT/2 + 110, (255, 255, 255))


if __name__ == "__main__":
    Game().run()