import pygame
import math
import random
import sys
from config import *
from utils import draw_text, check_los, bfs_path, draw_sprite, init_sprites, build_nav_grid, SPRITE_FRAMES
from sound import init_sound
from entities import Particle, Slash, Projectile, PowerUp, Player, Enemy

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Despair")
        self.clock = pygame.time.Clock()
        
        # Pre-render sprite graphics and pathfinding grid
        init_sprites()
        build_nav_grid()
        init_sound()
        
        self.state = 'MENU'
        self.player_class = 'mantis'
        self.walls = []
        
        # UI Rectangles for selection
        self.rect_m = pygame.Rect(WIDTH//2 - 280, 380, 160, 220)
        self.rect_sp = pygame.Rect(WIDTH//2 - 80, 380, 160, 220)
        self.rect_sc = pygame.Rect(WIDTH//2 + 120, 380, 160, 220)
        
        self.btn_restart = pygame.Rect(WIDTH//2 - 125, HEIGHT//2 + 80, 250, 60)
        self.upgrade_rects = []
        self.upgrade_choices = []
        
        # Pause menu UI
        self.music_volume = 0.25
        self.btn_continue = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 40, 300, 50)
        self.btn_to_menu = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 + 30, 300, 50)
        self.btn_quit = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 + 100, 300, 50)
        self.volume_bar = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 110, 300, 20)
        self.dragging_volume = False
        
        # Pre-allocated transparent canvas for subtraction-based blood fading
        self.fade_surf = pygame.Surface((MAP_W, MAP_H), pygame.SRCALPHA)
        self.fade_surf.fill((0, 0, 0, 1))
        
        self.reset_game()

    def reset_game(self):
        self.wave = 1
        self.kills = 0
        self.shake = 0.0
        self.camera_x = 0.0
        self.camera_y = 0.0
        
        self.enemies = []
        self.projectiles = []
        self.slashes = []
        self.particles = []
        self.powerups = []
        
        # Parse map file from config to build physics rectangles
        self.walls = []
        for r_idx, row in enumerate(MAP):
            for c_idx, char in enumerate(row):
                if char == 'W':
                    self.walls.append(pygame.Rect(c_idx * TILE, r_idx * TILE, TILE, TILE))

        # Dynamic blood splatter floor canvas (transparent overlay)
        self.blood_surf = pygame.Surface((MAP_W, MAP_H), pygame.SRCALPHA)
        self.blood_surf.fill((0, 0, 0, 0))
        
        self.player = Player(150, 150, self.player_class)
        self.spawn_wave()
        
        # Initial powerups
        for _ in range(6):
            self.spawn_powerup()

    def spawn_wave(self):
        self.enemies.clear()
        is_boss_wave = (self.wave % 5 == 0)
        
        # Wave contains 30 to 40 bugs
        spawn_count = random.randint(30, 40)
        
        if is_boss_wave:
            # Boss counts as part of the wave
            self.spawn_enemy('boss')
            spawn_count -= 1
            
        for _ in range(spawn_count):
            etype = 'spitter' if random.random() > 0.8 else 'grunt'
            self.spawn_enemy(etype)

    def spawn_enemy(self, etype='grunt'):
        valid_tiles = []
        for r_idx, row in enumerate(MAP):
            for c_idx, char in enumerate(row):
                if char != 'W':
                    valid_tiles.append((c_idx, r_idx))
        
        if not valid_tiles:
            return

        while True:
            c_idx, r_idx = random.choice(valid_tiles)
            x = c_idx * TILE + TILE // 2
            y = r_idx * TILE + TILE // 2
            
            # Ensure it's not spawned right on the player
            if math.hypot(x - self.player.x, y - self.player.y) > 400:
                self.enemies.append(Enemy(x, y, etype))
                break

    def spawn_powerup(self):
        valid_tiles = []
        for r_idx, row in enumerate(MAP):
            for c_idx, char in enumerate(row):
                if char != 'W':
                    valid_tiles.append((c_idx, r_idx))
        
        if not valid_tiles:
            return

        c_idx, r_idx = random.choice(valid_tiles)
        x = c_idx * TILE + TILE // 2
        y = r_idx * TILE + TILE // 2
        self.powerups.append(PowerUp(x, y, random.choice(['hp', 'shield', 'cd'])))

    def add_blood(self, x, y, color):
        for _ in range(random.randint(6, 15)):
            bx = x + random.randint(-25, 25)
            by = y + random.randint(-25, 25)
            size = random.randint(4, 12)
            # Draw with solid alpha of 255
            pygame.draw.circle(self.blood_surf, (*color, 255), (int(bx), int(by)), size)

    def spawn_particles(self, x, y, color, count=10, speed=5):
        for _ in range(count):
            self.particles.append(Particle(
                x, y, color, 
                random.uniform(speed/2, speed), 
                random.uniform(0, math.pi*2), 
                random.randint(15, 30)
            ))

    def apply_upgrade(self, upg_id):
        p = self.player
        if upg_id == 'dmg':
            p.dmg_mult *= 1.25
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

    def player_attack(self):
        p = self.player
        if p.attack_cd > 0:
            return
        p.attack_cd = p.attack_cd_max
        self.shake = max(self.shake, 4)

        if p.pclass == 'mantis':
            # Wide sword slice swipe arc
            self.slashes.append(Slash(p.x, p.y, p.angle, (255, 255, 255), 80, math.pi/1.5, 10, 'swipe'))
            for e in self.enemies:
                if math.hypot(e.x - p.x, e.y - p.y) < 80:
                    diff = (math.atan2(e.y - p.y, e.x - p.x) - p.angle + math.pi) % (2*math.pi) - math.pi
                    if abs(diff) < math.pi / 2.0:
                        e.hp -= 60 * p.dmg_mult
                        self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                        self.spawn_particles(e.x, e.y, C_BLOOD_GREEN, 8)
        elif p.pclass == 'spider':
            # Shoots 1 green projectile
            self.projectiles.append(Projectile(p.x, p.y, p.angle, 16, p.color, 30 * p.dmg_mult))
        elif p.pclass == 'scorpion':
            # Piercing spear thrust attack
            self.slashes.append(Slash(p.x, p.y, p.angle, p.color, 100, 0, 10, 'thrust'))
            for e in self.enemies:
                if math.hypot(e.x - p.x, e.y - p.y) < 100:
                    diff = (math.atan2(e.y - p.y, e.x - p.x) - p.angle + math.pi) % (2*math.pi) - math.pi
                    if abs(diff) < math.pi / 4:
                        e.hp -= 70 * p.dmg_mult
                        self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                        self.spawn_particles(e.x, e.y, C_BLOOD_GREEN, 5)

    def player_ability(self):
        p = self.player
        if p.ability_cd > 0:
            return
        p.ability_cd = p.ability_cd_max
        self.shake = max(self.shake, 10)

        if p.pclass == 'mantis':
            # LETHAL DASH
            p.dash_timer = 15
            p.invulnerable = 20
            p.dx, p.dy = math.cos(p.angle), math.sin(p.angle)
        elif p.pclass == 'spider':
            # Shoots 1 web projectile
            self.projectiles.append(Projectile(p.x, p.y, p.angle, 12, (255, 255, 255), 20 * p.dmg_mult, "web"))
        elif p.pclass == 'scorpion':
            # Shoots 1 poison projectile
            self.projectiles.append(Projectile(p.x, p.y, p.angle, 14, (50, 255, 50), 30 * p.dmg_mult, "poison"))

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
            return

        # Dash trailing particles
        if self.player.dash_timer > 0:
            self.particles.append(Particle(self.player.x, self.player.y, self.player.color, 0, 0, 15, self.player.radius))

        # === MANTIS LETHAL DASH — insta-kill enemies on contact during dash ===
        if self.player.dash_timer > 0 and self.player.pclass == 'mantis':
            p = self.player
            for e in self.enemies:
                dist = math.hypot(e.x - p.x, e.y - p.y)
                dash_kill_range = p.radius + e.radius + 15  # Generous kill zone
                if dist < dash_kill_range:
                    # Instant kill — set hp to 0 regardless of enemy type
                    e.hp = 0
                    self.add_blood(e.x, e.y, (255, 100, 0))
                    self.spawn_particles(e.x, e.y, (255, 200, 50), 25, 12)
                    self.shake = max(self.shake, 8)

        # Update enemies
        for e in self.enemies:
            e.update(self.player, self.walls)

        # Contact damage (enemies touch player)
        p = self.player
        for e in self.enemies:
            if math.hypot(e.x - p.x, e.y - p.y) < p.radius + e.radius:
                if p.invulnerable <= 0:
                    dmg_to_take = 25 if e.etype == 'boss' else 10
                    if p.shield_timer > 0:
                        p.shield_timer = 0  # Shield absorbs the hit completely
                    else:
                        p.hp -= dmg_to_take
                    p.invulnerable = 30
                    self.shake = max(self.shake, 5)

        # Player projectiles vs enemies
        for proj in self.projectiles[:]:
            proj.update(self.walls)
            if not proj.active:
                if proj in self.projectiles:
                    self.projectiles.remove(proj)
                continue
            for e in self.enemies:
                if math.hypot(proj.x - e.x, proj.y - e.y) < e.radius + proj.radius:
                    e.hp -= proj.dmg
                    self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                    if proj.ptype == "web":
                        e.stun_timer = 180  # Longer stun (3 seconds)
                    elif proj.ptype == "poison":
                        e.poison_timer = 360  # Longer poison (6 seconds)
                    proj.active = False
                    break

        # Enemy spitter projectiles vs player
        for e in self.enemies:
            for proj in e.projectiles_out[:]:
                if math.hypot(proj.x - p.x, proj.y - p.y) < p.radius + proj.radius:
                    if p.invulnerable <= 0:
                        if p.shield_timer > 0:
                            p.shield_timer = 0
                        else:
                            p.hp -= proj.dmg
                        p.invulnerable = 20
                        self.spawn_particles(p.x, p.y, (150, 255, 80), 8)
                    proj.active = False

        # Powerups collection
        for pup in self.powerups[:]:
            if math.hypot(pup.x - self.player.x, pup.y - self.player.y) < self.player.radius + pup.radius:
                if pup.kind == 'hp':
                    self.player.hp = min(self.player.max_hp, self.player.hp + 50)
                elif pup.kind == 'shield':
                    self.player.shield_timer = 300
                elif pup.kind == 'cd':
                    self.player.ability_cd = 0
                self.powerups.remove(pup)
                self.spawn_particles(pup.x, pup.y, (255, 255, 255), 20)
                self.spawn_powerup()

        # Handle Enemy deaths
        alive_enemies = []
        for e in self.enemies:
            if e.hp <= 0:
                self.kills += 1
                self.add_blood(e.x, e.y, C_BLOOD_GREEN)
                boom_color = (255, 80, 0) if e.etype == 'boss' else (100, 255, 100)
                cnt = 50 if e.etype == 'boss' else 20
                self.spawn_particles(e.x, e.y, boom_color, cnt, 10)
                self.shake = max(self.shake, 12 if e.etype == 'boss' else 6)
            else:
                alive_enemies.append(e)
        self.enemies = alive_enemies

        # Wave complete check
        if len(self.enemies) == 0:
            self.wave += 1
            self.enter_upgrade_screen()

        # Update particles & slashes
        for p_part in self.particles[:]:
            p_part.update()
            if p_part.life <= 0:
                self.particles.remove(p_part)

        for s in self.slashes[:]:
            s.update()
            if s.life <= 0:
                self.slashes.remove(s)

        # Smooth camera tracking
        self.camera_x += (self.player.x - WIDTH/2 - self.camera_x) * 0.1
        self.camera_y += (self.player.y - HEIGHT/2 - self.camera_y) * 0.1
        self.camera_x = max(0, min(self.camera_x, MAP_W - WIDTH))
        self.camera_y = max(0, min(self.camera_y, MAP_H - HEIGHT))

        # Camera Shake offsets
        if self.shake > 0:
            self.camera_x += random.randint(-int(self.shake), int(self.shake))
            self.camera_y += random.randint(-int(self.shake), int(self.shake))
            self.shake -= 0.5

        # Slowly fade blood surface over time (subtracts 1 alpha every 4 frames)
        if pygame.time.get_ticks() % 4 == 0:
            self.blood_surf.blit(self.fade_surf, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)

    def draw_menu(self):
        self.screen.fill(C_BG)
        
        # Render pre-rendered logo
        logo_surf = SPRITE_FRAMES.get('logo')
        if logo_surf:
            logo_rect = logo_surf.get_rect(center=(WIDTH/2, 140))
            self.screen.blit(logo_surf, logo_rect)
            
        draw_text(self.screen, "DESPAIR", 70, WIDTH/2, 270, C_MANTIS)
        draw_text(self.screen, "CHOOSE YOUR KILLER", 24, WIDTH/2, 330, C_TEXT)

        mx, my = pygame.mouse.get_pos()

        def draw_box(rect, name, color, title, d1, d2):
            hover = rect.collidepoint(mx, my)
            # Hover fill and borders
            pygame.draw.rect(self.screen, color if hover else (40, 40, 50), rect, 0)
            pygame.draw.rect(self.screen, color if hover else (100, 100, 120), rect, 3)
            
            f_idx = (pygame.time.get_ticks() // 150) % 2 if hover else 0
            # Draw player sprite centered in box
            draw_sprite(self.screen, name, f_idx, rect.centerx, rect.y + 70, -math.pi/2)
            
            draw_text(self.screen, title, 22, rect.centerx, rect.y + 130, (255, 255, 255) if hover else color)
            draw_text(self.screen, d1, 14, rect.centerx, rect.y + 170, (220, 220, 220))
            draw_text(self.screen, d2, 14, rect.centerx, rect.y + 190, (220, 220, 220))

        draw_box(self.rect_m, 'mantis', C_MANTIS, "MANTIS", "Melee Sweep", "LETHAL Dash")
        draw_box(self.rect_sp, 'spider', C_SPIDER, "SPIDER", "Multishot x3", "Web Barrage x5")
        draw_box(self.rect_sc, 'scorpion', C_SCORPION, "SCORPION", "Melee Thrust", "Poison Storm x3")

        draw_text(self.screen, "WASD: Move | MOUSE: Aim & Left Click (Attack) | SPACE: Ability", 16, WIDTH/2, 650, (100, 100, 100))

    def draw_play(self):
        self.screen.fill(C_BG)
        cx, cy = self.camera_x, self.camera_y
        
        # Blood floor layer
        self.screen.blit(self.blood_surf, (-cx, -cy))

        # Walls drawing with neon cyberpunk outlines
        for w in self.walls:
            rect = pygame.Rect(w.x - cx, w.y - cy, w.width, w.height)
            if rect.right > 0 and rect.left < WIDTH and rect.bottom > 0 and rect.top < HEIGHT:
                pygame.draw.rect(self.screen, C_WALL, rect)
                pygame.draw.rect(self.screen, C_WALL_NEON, rect, 2)

        for p in self.powerups: p.draw(self.screen, cx, cy)
        for p in self.particles: p.draw(self.screen, cx, cy)
        for s in self.slashes: s.draw(self.screen, cx, cy)
        for e in self.enemies: e.draw(self.screen, cx, cy)
        for proj in self.projectiles: proj.draw(self.screen, cx, cy)
        
        self.player.draw(self.screen, cx, cy)

        # --- HUD ---
        # Health Bar
        pygame.draw.rect(self.screen, (80, 20, 20), (20, 20, 250, 25))
        hp_w = max(0, int((self.player.hp / self.player.max_hp) * 250))
        pygame.draw.rect(self.screen, (255, 50, 50), (20, 20, hp_w, 25))
        pygame.draw.rect(self.screen, (255, 255, 255), (20, 20, 250, 25), 2)
        draw_text(self.screen, f"HP: {int(self.player.hp)}", 18, 30, 23, align="topleft")

        # Ability Cooldown Bar
        pygame.draw.rect(self.screen, (40, 40, 40), (20, 60, 200, 15))
        if self.player.ability_cd == 0:
            cd_w, cd_c = 200, self.player.color
        else:
            cd_w = int((1 - (self.player.ability_cd / self.player.ability_cd_max)) * 200)
            cd_c = (150, 150, 150)
        pygame.draw.rect(self.screen, cd_c, (20, 60, cd_w, 15))
        pygame.draw.rect(self.screen, (255, 255, 255), (20, 60, 200, 15), 1)
        draw_text(self.screen, "ABILITY", 12, 25, 62, (0, 0, 0), align="topleft")

        # Game statistics text
        draw_text(self.screen, f"CLASS: {self.player.pclass.upper()}", 24, WIDTH - 30, 20, self.player.color, align="topright")
        draw_text(self.screen, f"WAVE: {self.wave}", 24, WIDTH - 30, 50, (255, 200, 50), align="topright")
        draw_text(self.screen, f"KILLS: {self.kills}", 20, WIDTH - 30, 80, align="topright")

    def draw_upgrade(self):
        # Dark overlay
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        draw_text(self.screen, f"WAVE {self.wave - 1} CLEARED!", 52, WIDTH/2, HEIGHT/2 - 200, (255, 220, 50))
        draw_text(self.screen, "CHOOSE AN UPGRADE", 28, WIDTH/2, HEIGHT/2 - 140, C_TEXT)

        mx, my = pygame.mouse.get_pos()
        self.upgrade_rects.clear()
        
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
            
            # Draw choice card background and borders
            bg_col = tuple(min(255, c//3 + (30 if hover else 10)) for c in col)
            pygame.draw.rect(self.screen, bg_col, rect, border_radius=12)
            pygame.draw.rect(self.screen, col, rect, 3, border_radius=12)

            if hover:
                glow = pygame.Surface((card_w+16, card_h+16), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*col, 60), (0, 0, card_w+16, card_h+16), border_radius=14)
                self.screen.blit(glow, (rx-8, ry-8))

            draw_text(self.screen, upg['name'], 26, rect.centerx, rect.y + 40, col)
            draw_text(self.screen, upg['desc'], 18, rect.centerx, rect.y + 90, (220, 220, 220))
            draw_text(self.screen, "CLICK TO SELECT", 13, rect.centerx, rect.y + 130, col if hover else (100, 100, 100))

        if self.wave % 5 == 0:
            draw_text(self.screen, "BOSS WAVE INCOMING!", 22, WIDTH/2, HEIGHT/2 + 130, (255, 60, 60))

    def draw_gameover(self):
        self.screen.fill((30, 10, 10))
        draw_text(self.screen, "YOU DIED", 120, WIDTH/2, HEIGHT/2 - 80, (255, 50, 50))
        draw_text(self.screen, f"WAVE REACHED: {self.wave}   |   KILLS: {self.kills}", 32, WIDTH/2, HEIGHT/2)
        
        mx, my = pygame.mouse.get_pos()
        hover = self.btn_restart.collidepoint(mx, my)
        color = (255, 100, 100) if hover else (150, 50, 50)
        
        pygame.draw.rect(self.screen, color, self.btn_restart, border_radius=10)
        pygame.draw.rect(self.screen, (255, 255, 255), self.btn_restart, 3, border_radius=10)
        draw_text(self.screen, "RESPAWN", 26, WIDTH/2, HEIGHT/2 + 110, (255, 255, 255))

    def draw_pause(self):
        """Draw pause menu overlay with volume control and navigation buttons."""
        # Dark overlay
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        draw_text(self.screen, "PAUSED", 72, WIDTH/2, HEIGHT/2 - 200, C_MANTIS)

        mx, my = pygame.mouse.get_pos()

        # Volume control
        draw_text(self.screen, "MUSIC VOLUME", 20, WIDTH/2, HEIGHT/2 - 140, C_TEXT)
        vb = self.volume_bar
        # Background bar
        pygame.draw.rect(self.screen, (50, 50, 60), vb, border_radius=10)
        # Filled portion
        fill_w = int(vb.width * self.music_volume)
        if fill_w > 0:
            fill_rect = pygame.Rect(vb.x, vb.y, fill_w, vb.height)
            pygame.draw.rect(self.screen, C_MANTIS, fill_rect, border_radius=10)
        # Border
        pygame.draw.rect(self.screen, (200, 200, 200), vb, 2, border_radius=10)
        # Knob
        knob_x = vb.x + fill_w
        pygame.draw.circle(self.screen, (255, 255, 255), (knob_x, vb.centery), 12)
        pygame.draw.circle(self.screen, C_MANTIS, (knob_x, vb.centery), 10)
        # Volume percentage
        draw_text(self.screen, f"{int(self.music_volume * 100)}%", 16, WIDTH/2 + 180, HEIGHT/2 - 110, (200, 200, 200))

        # Buttons
        def draw_pause_btn(rect, text, color):
            hover = rect.collidepoint(mx, my)
            bg = tuple(min(255, c // 2 + (40 if hover else 15)) for c in color)
            pygame.draw.rect(self.screen, bg, rect, border_radius=12)
            pygame.draw.rect(self.screen, color if hover else (100, 100, 120), rect, 3, border_radius=12)
            draw_text(self.screen, text, 24, rect.centerx, rect.centery, (255, 255, 255) if hover else (200, 200, 200))

        draw_pause_btn(self.btn_continue, "CONTINUE", C_MANTIS)
        draw_pause_btn(self.btn_to_menu, "EXIT TO MENU", (255, 200, 50))
        draw_pause_btn(self.btn_quit, "QUIT GAME", (255, 60, 60))

        draw_text(self.screen, "ESC - Resume", 14, WIDTH/2, HEIGHT/2 + 180, (100, 100, 100))

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if self.state == 'MENU':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mx, my = event.pos
                        if self.rect_m.collidepoint(mx, my):
                            self.player_class = 'mantis'
                            self.state = 'PLAY'
                            self.reset_game()
                        elif self.rect_sp.collidepoint(mx, my):
                            self.player_class = 'spider'
                            self.state = 'PLAY'
                            self.reset_game()
                        elif self.rect_sc.collidepoint(mx, my):
                            self.player_class = 'scorpion'
                            self.state = 'PLAY'
                            self.reset_game()

                elif self.state == 'PLAY':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.player_attack()
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                        self.player_ability()
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.state = 'PAUSE'

                elif self.state == 'PAUSE':
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.state = 'PLAY'
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mx, my = event.pos
                        # Volume bar click
                        vb = self.volume_bar
                        expanded_vb = pygame.Rect(vb.x - 15, vb.y - 15, vb.width + 30, vb.height + 30)
                        if expanded_vb.collidepoint(mx, my):
                            self.dragging_volume = True
                            rel_x = max(0, min(mx - vb.x, vb.width))
                            self.music_volume = rel_x / vb.width
                            try:
                                pygame.mixer.music.set_volume(self.music_volume)
                            except Exception:
                                pass
                        elif self.btn_continue.collidepoint(mx, my):
                            self.state = 'PLAY'
                        elif self.btn_to_menu.collidepoint(mx, my):
                            self.state = 'MENU'
                        elif self.btn_quit.collidepoint(mx, my):
                            pygame.quit()
                            sys.exit()
                    if event.type == pygame.MOUSEBUTTONUP:
                        self.dragging_volume = False
                    if event.type == pygame.MOUSEMOTION and self.dragging_volume:
                        mx, my = event.pos
                        vb = self.volume_bar
                        rel_x = max(0, min(mx - vb.x, vb.width))
                        self.music_volume = rel_x / vb.width
                        try:
                            pygame.mixer.music.set_volume(self.music_volume)
                        except Exception:
                            pass

                elif self.state == 'UPGRADE':
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mx, my = event.pos
                        for idx, rect in enumerate(self.upgrade_rects):
                            if rect.collidepoint(mx, my) and idx < len(self.upgrade_choices):
                                self.apply_upgrade(self.upgrade_choices[idx]['id'])
                                self.state = 'PLAY'
                                self.spawn_wave()
                                for _ in range(2): 
                                    self.spawn_powerup()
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
            elif self.state == 'PAUSE':
                self.draw_play()  # Draw frozen game underneath
                self.draw_pause()
            elif self.state == 'UPGRADE':
                self.draw_upgrade()
            elif self.state == 'GAMEOVER':
                self.draw_gameover()

            pygame.display.flip()
            self.clock.tick(FPS)
