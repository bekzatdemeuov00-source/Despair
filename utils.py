import pygame
import math
from collections import deque
from config import *
from config import SPRITE_ANGLE_OFFSETS

# --- GLOBAL FRAMES DICTIONARY ---
SPRITE_FRAMES = {}

# --- TEXT RENDER HELPER ---
def draw_text(surf, text, size, x, y, color=C_TEXT, align="center"):
    font = pygame.font.SysFont("courier", size, bold=True)
    txt_surf = font.render(str(text), True, color)
    txt_rect = txt_surf.get_rect()
    if align == "center":
        txt_rect.center = (x, y)
    elif align == "topleft":
        txt_rect.topleft = (x, y)
    elif align == "topright":
        txt_rect.topright = (x, y)
    surf.blit(txt_surf, txt_rect)

# --- LINE OF SIGHT CHECK ---
def check_los(x1, y1, x2, y2, walls):
    line = (x1, y1, x2, y2)
    for w in walls:
        if w.clipline(line):
            return False
    return True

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
    """Returns the next (dx, dy) direction vector toward the goal using BFS."""
    if _NAV_GRID is None:
        build_nav_grid()
    
    sr, sc = int(sy // TILE), int(sx // TILE)
    gr, gc = int(gy // TILE), int(gx // TILE)
    
    if sr == gr and sc == gc:
        return None
        
    sr = max(0, min(sr, _NAV_ROWS-1))
    sc = max(0, min(sc, _NAV_COLS-1))
    gr = max(0, min(gr, _NAV_ROWS-1))
    gc = max(0, min(gc, _NAV_COLS-1))
    
    if not _NAV_GRID[gr][gc]:
        return None
    
    queue = deque([(sr, sc)])
    visited = {(sr, sc): None}
    dirs = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    
    found = False
    while queue:
        r, c = queue.popleft()
        if r == gr and c == gc:
            found = True
            break
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < _NAV_ROWS and 0 <= nc < _NAV_COLS:
                # Diagonal move check to prevent clipping corners
                if _NAV_GRID[nr][nc]:
                    if dr != 0 and dc != 0:
                        # Don't cut corners through diagonal walls
                        if not (_NAV_GRID[r + dr][c] and _NAV_GRID[r][c + dc]):
                            continue
                    if (nr, nc) not in visited:
                        visited[(nr, nc)] = (r, c)
                        queue.append((nr, nc))
                        
    if found:
        # Trace path back to the first step after starting node
        step = (gr, gc)
        cur = (gr, gc)
        while visited[cur] is not None:
            step = cur
            cur = visited[cur]
        dr = step[0] - sr
        dc = step[1] - sc
        length = math.hypot(dr, dc)
        return (dc/length, dr/length) if length > 0 else None
        
    return None

# --- PROCEDURAL PIXEL ART SPRITE RENDERERS ---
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

def init_sprites():
    """Initializes and pre-renders all pixel art sprite surfaces."""
    global SPRITE_FRAMES
    SPRITE_FRAMES['mantis'] = create_frames(SPRITE_MANTIS, 'mantis', 4)
    SPRITE_FRAMES['spider'] = create_frames(SPRITE_SPIDER, 'spider', 4)
    SPRITE_FRAMES['scorpion'] = create_frames(SPRITE_SCORPION, 'scorpion', 4)
    SPRITE_FRAMES['enemy'] = create_frames(SPRITE_ENEMY, 'enemy', 4)
    
    # Pre-render the game logo
    SPRITE_FRAMES['logo'] = create_sprite_surface(
        LOGO_MANTIS, 
        {'1': C_MANTIS, '2': (20, 80, 20), '3': (255, 0, 255), '4': (255, 255, 255)}, 
        12
    )

def draw_sprite(surf, name, frame_idx, x, y, angle):
    """Draws a pre-rendered, rotated sprite center-aligned on target surface."""
    frames = SPRITE_FRAMES.get(name)
    if not frames:
        return
    frame = frames[frame_idx % len(frames)]
    # Rotate by negative angle (pygame uses counter-clockwise, math uses clockwise)
    # We offset by -90 since the base sprites face upwards
    # Per-sprite offset fixes facing direction (e.g. spider needs 180°)
    offset = SPRITE_ANGLE_OFFSETS.get(name, 0)
    rotated = pygame.transform.rotate(frame, -math.degrees(angle) - 90 + offset)
    rect = rotated.get_rect(center=(int(x), int(y)))
    surf.blit(rotated, rect.topleft)
