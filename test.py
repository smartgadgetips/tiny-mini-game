import pygame as pg
import random as rnd
import sys
import math

pg.init()
pg.mixer.init()

# =========================
# CONFIG
# =========================
WIDTH, HEIGHT, FPS = 480, 800, 60
PLAYER_Y, SLIDE_FORCE, FRICTION = 80, 14, 0.9
BRANCH_SPEED, BRANCH_SPAWN_RATE, COIN_SPAWN_RATE = 4, 90, 220
BULLET_SPEED, FONT_SIZE = 12, 32

# =========================
# COLORS
# =========================
WHITE = (200, 200, 200)
BLACK = (0, 0, 0)
RED = (200, 50, 50)
GREEN = (50, 200, 50)
GOLD = (200, 215, 0)
BLUE = (100, 150, 200)

# =========================
# SCREEN
# =========================
screen = pg.display.set_mode((WIDTH, HEIGHT))
pg.display.set_caption("Star Away")
clock = pg.time.Clock()

# =========================
# ASSETS
# =========================
bg = pg.transform.scale(pg.image.load("bg.png"), (WIDTH, HEIGHT + 800))
player_img = pg.transform.scale(pg.image.load("star.png"), (75, 75))

branch_base = pg.transform.scale(pg.image.load("christmas-tree.png"), (300, 200))
branch_left = branch_base
branch_right = pg.transform.rotate(branch_base, 180)

coin_img = pg.transform.scale(pg.image.load("coin.png"), (40, 40))
bullet_img = pg.transform.scale(pg.image.load("laser.png"), (40, 40))
laser_logo = pg.transform.scale(bullet_img, (30, 30))

sounds = {
    "laser": pg.mixer.Sound("laser.ogg"),
    "coin": pg.mixer.Sound("coin.ogg"),
    "branch": pg.mixer.Sound("branch.mp3"),
    "over": pg.mixer.Sound("over.mp3"),
}

font = pg.font.Font(None, FONT_SIZE)
big_font = pg.font.Font(None, 64)
score_font = pg.font.Font(None, 48)

# =========================
# GAME STATE
# =========================
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.player_x = WIDTH // 2 - 37
        self.player_vel = 0
        self.branches = []
        self.coins = []
        self.bullets = []
        self.laser_ready = False
        self.score = 0
        self.spawn_timer = 0
        self.coin_timer = 0
        self.scroll_y = 0
        self.alive = True
        self.rotation = 0

game = Game()
high_score = 0

# =========================
# SPAWNERS
# =========================
def spawn_branch():
    side = rnd.choice(["left", "right"])
    y = HEIGHT + 220

    if side == "left":
        x = -100
        img = branch_left
        collision = pg.Rect(x + 200, y + 60, 80, 80)
    else:
        x = WIDTH - 200
        img = branch_right
        collision = pg.Rect(x + 20, y + 60, 80, 80)

    game.branches.append({
        "rect": pg.Rect(x, y, 300, 200),
        "collision": collision,
        "img": img
    })

def spawn_coin():
    game.coins.append(
        pg.Rect(rnd.randint(80, WIDTH - 120), HEIGHT + 100, 40, 40)
    )

# =========================
# MAIN LOOP
# =========================
while True:
    clock.tick(FPS)

    for e in pg.event.get():
        if e.type == pg.QUIT:
            pg.quit()
            sys.exit()

        if game.alive and e.type == pg.KEYDOWN:
            if e.key == pg.K_LEFT:
                game.player_vel = -SLIDE_FORCE
            elif e.key == pg.K_RIGHT:
                game.player_vel = SLIDE_FORCE
            elif e.key == pg.K_SPACE and game.laser_ready:
                game.bullets.append(
                    pg.Rect(game.player_x + 27, PLAYER_Y + 60, 20, 40)
                )
                sounds["laser"].play()
                game.laser_ready = False

    # Background
    game.scroll_y = (game.scroll_y + 2) % 800
    screen.blit(bg, (0, -game.scroll_y))

    if game.alive:
        # Player
        game.player_x += game.player_vel
        game.player_vel *= FRICTION
        game.player_x = max(0, min(WIDTH - 75, game.player_x))
        player_rect = pg.Rect(game.player_x + 15, PLAYER_Y + 15, 45, 45)

        screen.blit(player_img, (game.player_x, PLAYER_Y))

        # Spawning
        game.spawn_timer += 1
        game.coin_timer += 1
        if game.spawn_timer >= BRANCH_SPAWN_RATE:
            spawn_branch()
            game.spawn_timer = 0
        if game.coin_timer >= COIN_SPAWN_RATE:
            spawn_coin()
            game.coin_timer = 0

        # Branches
        for b in game.branches[:]:
            b["rect"].y -= BRANCH_SPEED
            b["collision"].y -= BRANCH_SPEED
            screen.blit(b["img"], b["rect"])

            if b["collision"].colliderect(player_rect):
                sounds["over"].play()
                game.alive = False
                high_score = max(high_score, game.score)

            if b["rect"].bottom < 0:
                game.branches.remove(b)
                game.score += 1

        # Coins
        for c in game.coins[:]:
            c.y -= BRANCH_SPEED
            screen.blit(coin_img, c)
            if c.colliderect(player_rect):
                sounds["coin"].play()
                game.laser_ready = True
                game.coins.remove(c)

        # Bullets (UPWARD!)
        for bullet in game.bullets[:]:
            bullet.y -= BULLET_SPEED
            screen.blit(bullet_img, bullet)

            for b in game.branches[:]:
                if bullet.colliderect(b["collision"]):
                    sounds["branch"].play()
                    game.branches.remove(b)
                    game.bullets.remove(bullet)
                    game.score += 2
                    break

            if bullet.bottom < 0:
                game.bullets.remove(bullet)

    # UI
    screen.blit(score_font.render(str(game.score), True, WHITE), (20, 20))
    screen.blit(font.render(f"HIGH {high_score}", True, GOLD), (20, 70))

    if game.laser_ready:
        screen.blit(laser_logo, (WIDTH - 50, 20))

    pg.display.update()
