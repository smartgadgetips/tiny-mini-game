import pygame, random, sys, math

pygame.init()
pygame.mixer.init()

# =========================
# CONFIG
# =========================
WIDTH, HEIGHT = 480, 800
FPS = 60

PLAYER_Y = 80
SLIDE_FORCE = 14
FRICTION = 0.9

BRANCH_SPEED = 4
BRANCH_SPAWN_RATE = 90
COIN_SPAWN_RATE = 220

BULLET_SPEED = 12
FONT_SIZE = 24

# =========================
# SCREEN
# =========================
screen = pygame.display.set_mode((WIDTH, HEIGHT))

pygame.display.set_caption("Star Away - Christmas Edition")
clock = pygame.time.Clock()

# =========================
# COLORS
# =========================
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
GOLD = (255, 215, 0)
BLUE = (100, 150, 255)
YELLOW = (255, 255, 100)
PURPLE = (180, 70, 255)

# =========================
# ASSETS
# =========================
bg = pygame.transform.scale(
    pygame.image.load("bg.png"),
    (WIDTH, HEIGHT + 800)
)

player_img = pygame.transform.scale(
    pygame.image.load("star.png"),
    (75, 75)
)

branch_img = pygame.transform.scale(
    pygame.image.load("christmas-tree.png"),
    (300, 200)   # ✅ BIG BRANCHES
)

branch_left = branch_img
branch_right = pygame.transform.rotate(branch_img, 180)

coin_img = pygame.transform.scale(
    pygame.image.load("coin.png"),
    (40, 40)
)

bullet_img = pygame.transform.scale(
    pygame.image.load("laser.png"),
    (40, 40)
)

# Mini laser logo for indicator
laser_logo = pygame.transform.scale(bullet_img, (30, 30))
pygame.display.set_icon(player_img)

# Sounds
fire_sound = pygame.mixer.Sound("laser.ogg")
coin_sound = pygame.mixer.Sound("coin.ogg")
branch_sound = pygame.mixer.Sound("branch.mp3")
over_sound = pygame.mixer.Sound("over.mp3")

# Set volume
fire_sound.set_volume(0.3)
coin_sound.set_volume(0.5)
branch_sound.set_volume(0.4)
over_sound.set_volume(0.6)

# Fonts
try:
    font = pygame.font.Font('freesansbold.ttf', FONT_SIZE)
    big_font = pygame.font.Font('freesansbold.ttf', 64)
    score_font = pygame.font.Font('freesansbold.ttf', 48)
except:
    font = pygame.font.SysFont('arial', FONT_SIZE)
    big_font = pygame.font.SysFont('arial', 64, bold=True)
    score_font = pygame.font.SysFont('arial', 48, bold=True)

# =========================
# PARTICLE SYSTEM
# =========================
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(2, 6)
        self.speed_x = random.uniform(-2, 2)
        self.speed_y = random.uniform(-2, 2)
        self.lifetime = random.randint(20, 40)
        
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.lifetime -= 1
        self.size = max(0, self.size - 0.1)
        return self.lifetime > 0
        
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), int(self.size))

def create_particles(x, y, count, color):
    for _ in range(count):
        particles.append(Particle(x, y, color))

particles = []

# =========================
# BUTTON CLASS
# =========================
class Button:
    def __init__(self, x, y, width, height, text, color, hover_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
    
    def draw(self, surface):
        pygame.draw.rect(surface, self.current_color, self.rect, border_radius=0)
        pygame.draw.rect(surface, RED, self.rect, 3, border_radius=0)
        
        text_surf = font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)
    
    def check_hover(self, pos):
        self.current_color = self.hover_color if self.rect.collidepoint(pos) else self.color
        return self.rect.collidepoint(pos)
    
    def is_clicked(self, pos, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            return self.rect.collidepoint(pos)
        return False

# =========================
# GAME STATE
# =========================
def reset_game():
    return {
        "player_x": WIDTH // 2 - 37,
        "player_vel": 0,
        "branches": [],
        "coins": [],
        "bullets": [],
        "laser_ready": False,
        "score": 0,
        "spawn_timer": 0,
        "coin_timer": 0,
        "scroll_y": 0,
        "alive": True,
        "rotation": 0
    }

game = reset_game()
high_score = 0

# =========================
# SPAWNERS
# =========================
def spawn_branch():
    side = random.choice(["left", "right"])
    y = HEIGHT + 220

    if side == "left":
        x = -100
        img = branch_left
    else:
        x = WIDTH - 200
        img = branch_right

    # Create rectangle for the ENTIRE branch (300x200 pixels)
    rect = pygame.Rect(x, y, 300, 200)
    
    # Use the EXACT SAME rectangle for collision
    collision_rect = pygame.Rect(x, y, 300, 200)

    game["branches"].append({
        "rect": rect,
        "collision_rect": collision_rect,  # Same as visual rect
        "img": img,
        "side": side
    })

def spawn_coin():
    x = random.randint(80, WIDTH - 140)
    y = HEIGHT + 100
    game["coins"].append({
        "rect": pygame.Rect(x, y, 40, 40),
        "rotation": 0,
        "rotation_speed": random.uniform(2, 4)
    })

# =========================
# DRAW LASER INDICATOR
# =========================
def draw_laser_indicator():
    if game["laser_ready"]:
        indicator_x = WIDTH - 50
        indicator_y = 20
        
        # Glow effect
        for i in range(3, 0, -1):
            glow_rect = pygame.Rect(indicator_x - i*2, indicator_y - i*2, 
                                   30 + i*4, 30 + i*4)
            pygame.draw.rect(screen, (*BLUE, 100 - i*30), glow_rect, border_radius=8)
        
        # Draw laser logo
        screen.blit(laser_logo, (indicator_x, indicator_y))
        
        # Draw pulsing "READY!" text
        pulse = (pygame.time.get_ticks() // 200) % 2
        ready_text = font.render("READY!", True, BLUE if pulse else WHITE)
        screen.blit(ready_text, (indicator_x - ready_text.get_width() - 10, indicator_y + 5))
        
        # Draw instruction
        inst_text = font.render("Press SPACE", True, WHITE)
        screen.blit(inst_text, (indicator_x - inst_text.get_width() - 10, indicator_y + 35))
    else:
        # Show empty indicator
        indicator_x = WIDTH - 50
        indicator_y = 20
        
        # Grayed out version
        gray_laser = laser_logo.copy()
        gray_laser.fill((100, 100, 100, 150), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(gray_laser, (indicator_x, indicator_y))
        
        # "GET COIN" text
        coin_text = font.render("GET COIN", True, GOLD)
        screen.blit(coin_text, (indicator_x - coin_text.get_width() - 10, indicator_y + 5))

# =========================
# DRAW SCORE BOARD
# =========================
def draw_score_board():
    # Current score with shadow effect
    score_text = score_font.render(str(game["score"]), True, WHITE)
    shadow_text = score_font.render(str(game["score"]), True, BLACK)
    
    # Draw shadow first
    screen.blit(shadow_text, (WIDTH//2 - score_text.get_width()//2 + 2, 52))
    screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, 50))
    
    # High score
    high_text = font.render(f"HIGH: {high_score}", True, GOLD)
    screen.blit(high_text, (WIDTH - high_text.get_width() - 10, 80))

# =========================
# DRAW GAME OVER SCREEN
# =========================
def draw_game_over():
    # Semi-transparent overlay
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    
    # Game Over text
    game_over_text = big_font.render("GAME OVER", True, RED)
    screen.blit(game_over_text, (WIDTH//2 - game_over_text.get_width()//2, 200))
    
    # Score display
    score_text = font.render(f"Score: {game['score']}", True, WHITE)
    screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, 280))
    
    # High score display
    high_text = font.render(f"High Score: {high_score}", True, WHITE)
    screen.blit(high_text, (WIDTH//2 - high_text.get_width()//2, 320))
    
    # Create buttons
    restart_btn = Button(WIDTH//2 - 100, 380, 200, 50, "PLAY AGAIN", RED, (100, 255, 100))
    quit_btn = Button(WIDTH//2 - 100, 450, 200, 50, "QUIT GAME", RED, (255, 100, 100))
    
    # Draw buttons
    restart_btn.draw(screen)
    quit_btn.draw(screen)
    
    # Instructions
    inst_text = font.render("Press R to restart or Q to quit", True, WHITE)
    screen.blit(inst_text, (WIDTH//2 - inst_text.get_width()//2, 520))
    
    return restart_btn, quit_btn

# =========================
# MAIN LOOP
# =========================
restart_btn = None
quit_btn = None

while True:
    clock.tick(FPS)
    
    # Update particles
    particles = [p for p in particles if p.update()]
    
    # Get mouse position
    mouse_pos = pygame.mouse.get_pos()
    
    # -----------------
    # EVENTS
    # -----------------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if game["alive"] and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                game["player_vel"] = -SLIDE_FORCE
            if event.key == pygame.K_RIGHT:
                game["player_vel"] = SLIDE_FORCE
            if event.key == pygame.K_SPACE and game["laser_ready"]:
                game["bullets"].append(
                    pygame.Rect(
                        game["player_x"] + 27,
                        PLAYER_Y + 75,
                        20, 40
                    )
                )
                fire_sound.play()
                game["laser_ready"] = False
                create_particles(game["player_x"] + 37, PLAYER_Y + 95, 10, BLUE)

        # Handle game over clicks and key presses
        if not game["alive"]:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if restart_btn and restart_btn.rect.collidepoint(mouse_pos):
                    # Update high score before resetting
                    if game["score"] > high_score:
                        high_score = game["score"]
                    game = reset_game()
                elif quit_btn and quit_btn.rect.collidepoint(mouse_pos):
                    pygame.quit()
                    sys.exit()
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    # Update high score before resetting
                    if game["score"] > high_score:
                        high_score = game["score"]
                    game = reset_game()
                elif event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

    # -----------------
    # BACKGROUND
    # -----------------
    game["scroll_y"] = (game["scroll_y"] + 2) % 800
    screen.blit(bg, (0, -game["scroll_y"]))
    
    # Draw particles
    for particle in particles:
        particle.draw(screen)

    # -----------------
    # GAMEPLAY
    # -----------------
    if game["alive"]:
        # Update player rotation
        game["rotation"] = (game["rotation"] + 1) % 360
        
        # PLAYER
        game["player_x"] += game["player_vel"]
        game["player_vel"] *= FRICTION
        game["player_x"] = max(0, min(WIDTH - 75, game["player_x"]))

        player_rect = pygame.Rect(
            game["player_x"] + 15,
            PLAYER_Y + 15,
            45, 45
        )

        # Draw player with rotation
        rotated_player = pygame.transform.rotate(player_img, math.sin(game["rotation"] * 0.03) * 10)
        screen.blit(rotated_player, (game["player_x"], PLAYER_Y))
        
        # Player glow effect
        glow_surface = pygame.Surface((85, 85), pygame.SRCALPHA)
        pygame.draw.circle(glow_surface, (255, 255, 200, 50), (42, 42), 35)
        screen.blit(glow_surface, (game["player_x"] - 5, PLAYER_Y - 5))

        # SPAWN
        game["spawn_timer"] += 1
        game["coin_timer"] += 1

        if game["spawn_timer"] >= BRANCH_SPAWN_RATE:
            spawn_branch()
            game["spawn_timer"] = 0

        if game["coin_timer"] >= COIN_SPAWN_RATE:
            spawn_coin()
            game["coin_timer"] = 0

        # -----------------
        # BRANCHES
        # -----------------
        for b in game["branches"][:]:
            b["rect"].y -= BRANCH_SPEED
            b["collision_rect"].y -= BRANCH_SPEED
            
            # Draw branch
            screen.blit(b["img"], b["rect"])
            
            # DEBUG: Uncomment to see collision boxes (they'll be the same as visual)
            # pygame.draw.rect(screen, (255, 0, 0), b["collision_rect"], 2)

            # Check collision with player
            if b["collision_rect"].colliderect(player_rect):
                over_sound.play()
                create_particles(game["player_x"] + 37, PLAYER_Y + 37, 20, RED)
                game["alive"] = False
                if game["score"] > high_score:
                    high_score = game["score"]

            # Remove if off screen
            if b["rect"].bottom < 0:
                game["branches"].remove(b)
                game["score"] += 1

        # -----------------
        # COINS
        # -----------------
        for coin in game["coins"][:]:
            coin["rect"].y -= BRANCH_SPEED
            coin["rotation"] += coin["rotation_speed"]
            
            # Draw rotating coin
            rotated_coin = pygame.transform.rotate(coin_img, coin["rotation"])
            new_rect = rotated_coin.get_rect(center=coin["rect"].center)
            screen.blit(rotated_coin, new_rect.topleft)

            if coin["rect"].colliderect(player_rect):
                coin_sound.play()
                game["laser_ready"] = True
                create_particles(coin["rect"].centerx, coin["rect"].centery, 15, GOLD)
                game["coins"].remove(coin)

            if coin["rect"].bottom < 0:
                game["coins"].remove(coin)

        # -----------------
        # BULLETS
        # -----------------
        for bullet in game["bullets"][:]:
            bullet.y += BULLET_SPEED
            screen.blit(bullet_img, bullet)

            hit_branch = None
            for b in game["branches"]:
                if bullet.colliderect(b["collision_rect"]):
                    hit_branch = b
                    break

            if hit_branch:
                branch_sound.play()
                create_particles(bullet.centerx, bullet.centery, 20, GREEN)
                game["branches"].remove(hit_branch)
                game["bullets"].remove(bullet)
                game["score"] += 2
                continue

            if bullet.top > HEIGHT:
                game["bullets"].remove(bullet)

    # -----------------
    # UI
    # -----------------
    draw_score_board()
    draw_laser_indicator()
    
    # Draw instruction during gameplay
    if game["alive"]:
        inst = font.render("← → to move | SPACE to fire when ready", True, WHITE)
        screen.blit(inst, (WIDTH//2 - inst.get_width()//2, HEIGHT - 30))

    # -----------------
    # GAME OVER SCREEN
    # -----------------
    if not game["alive"]:
        restart_btn, quit_btn = draw_game_over()
        
        # Keep drawing player behind overlay
        screen.blit(player_img, (game["player_x"], PLAYER_Y))

    pygame.display.update()