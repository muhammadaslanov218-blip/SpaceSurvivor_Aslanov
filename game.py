import pygame
import random
import json
import os

pygame.init()
pygame.mixer.init()

WIDTH = 800
HEIGHT = 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Survivor")
clock = pygame.time.Clock()

project_dir = os.path.dirname(os.path.abspath(__file__))
photos_dir = os.path.join(project_dir, "assets", "imgs")
sounds_dir = os.path.join(project_dir, "assets", "sounds")

player_image = pygame.image.load(os.path.join(photos_dir, "player.png")).convert_alpha()
enemy_image = pygame.image.load(os.path.join(photos_dir, "enemy.png")).convert_alpha()
enemy_image = pygame.transform.scale(enemy_image, (30, 30))
small_enemy_image = pygame.transform.scale(enemy_image, (18, 18))
background = pygame.image.load(os.path.join(photos_dir, "background.png")).convert()

shoot_sound = pygame.mixer.Sound(os.path.join(sounds_dir, "shoot.wav"))
hit_sound = pygame.mixer.Sound(os.path.join(sounds_dir, "hit.wav"))

font = pygame.font.Font(None, 36)
big_font = pygame.font.Font(None, 64)

BOSS_MAX_HEALTH = 8
KILLS_PER_WAVE = 10
ENEMY_START_SPEED = 2
ENEMY_MAX_SPEED = 4
ENEMY_SPEED_SCORE_STEP = 20
ENEMY_START_SPAWN_DELAY = 1400
ENEMY_MIN_SPAWN_DELAY = 800
ENEMY_SPAWN_SCORE_REDUCTION = 8
BOSS_SPEED = 2
UPGRADE_KILLS = 10
MINI_SHOT_DELAY = 650
RAPID_FIRE_TIME = 5000
METEOR_SHOT_DELAY = 1800
mini_player_image = pygame.transform.scale(player_image, (28, 28))
small_font = pygame.font.Font(None, 24)

if os.path.exists("highscore.json"):
    with open("highscore.json", "r") as file:
        high_score = json.load(file).get("high_score", 0)
else:
    high_score = 0


def save_high_score():
    with open("highscore.json", "w") as file:
        json.dump({"high_score": high_score}, file)


def spawn_boss():
    global boss, boss_health, boss_direction
    boss = pygame.Rect(WIDTH // 2 - 60, 45, 120, 70)
    boss_health = BOSS_MAX_HEALTH
    boss_direction = 1


def spawn_meteor(x=None, y=-30, meteor_type=None, x_speed=0):
    if meteor_type is None:
        meteor_type = random.choice(("normal", "normal", "normal",
                                     "shooter", "splitter"))

    size = 18 if meteor_type == "small" else 30
    if x is None:
        x = random.randint(20, WIDTH - size - 20)

    meteor = {
        "rect": pygame.Rect(x, y, size, size),
        "type": meteor_type,
        "x_speed": x_speed,
        "last_shot": pygame.time.get_ticks()
    }
    enemies.append(meteor)


def reset_game():
    global player, bullets, mini_bullets, enemies, enemy_bullets, powerups
    global score, lives
    global last_enemy, last_shot, last_mini_shot
    global boss, boss_health, boss_direction
    global kills_since_boss, pending_bosses, rapid_fire_until

    player = player_image.get_rect()
    player.centerx = WIDTH // 2
    player.bottom = HEIGHT - 20

    bullets = []
    mini_bullets = []
    enemies = []
    enemy_bullets = []
    powerups = []
    score = 0
    lives = 3
    rapid_fire_until = 0
    boss = None
    boss_health = 0
    boss_direction = 1
    kills_since_boss = 0
    pending_bosses = 0
    last_enemy = pygame.time.get_ticks()
    last_shot = 0
    last_mini_shot = 0


def draw_text(text, text_font, color, center):
    image = text_font.render(text, True, color)
    screen.blit(image, image.get_rect(center=center))


def draw_button(rect, label, color):
    pygame.draw.rect(screen, color, rect, border_radius=8)
    draw_text(label, font, (255, 255, 255), rect.center)


def lose_life(play_sound=False):
    global lives, state
    lives -= 1
    if play_sound:
        hit_sound.play()
    if lives <= 0:
        state = "game_over"


def get_mini_ship_positions():
    mini_y = max(0, min(HEIGHT - 28, player.centery - 14))
    left_x = max(0, player.left - 30)
    right_x = min(WIDTH - 28, player.right + 2)
    return ((left_x, mini_y), (right_x, mini_y))


def handle_events():
    global running, state
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if state == "playing":
                    state = "paused"
                elif state == "paused":
                    state = "playing"
                elif state == "menu":
                    running = False
                elif state == "game_over":
                    state = "menu"

            if state == "menu" and event.key == pygame.K_RETURN:
                reset_game()
                state = "playing"

            if state == "paused" and event.key == pygame.K_RETURN:
                state = "playing"

            if state == "game_over" and event.key == pygame.K_r:
                reset_game()
                state = "playing"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = event.pos

            if state == "menu":
                if play_button.collidepoint(mouse_pos):
                    reset_game()
                    state = "playing"
                elif exit_button.collidepoint(mouse_pos):
                    running = False

            elif state == "paused":
                if resume_button.collidepoint(mouse_pos):
                    state = "playing"
                elif menu_button.collidepoint(mouse_pos):
                    state = "menu"

            elif state == "game_over":
                if restart_button.collidepoint(mouse_pos):
                    reset_game()
                    state = "playing"
                elif game_over_menu_button.collidepoint(mouse_pos):
                    state = "menu"


def update_game(now, keys):
    global state, lives, score, last_shot, last_mini_shot, last_enemy
    global rapid_fire_until, kills_since_boss, pending_bosses, high_score
    global boss, boss_direction, boss_health

    if state == "playing":
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player.x -= player_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player.x += player_speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            player.y -= player_speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            player.y += player_speed

        player.clamp_ip(screen.get_rect())

        shot_delay = 120 if now < rapid_fire_until else 300
        if keys[pygame.K_SPACE] and now - last_shot > shot_delay:
            bullets.append(pygame.Rect(player.centerx - 3, player.top, 6, 16))
            shoot_sound.play()
            last_shot = now

        if score >= UPGRADE_KILLS and now - last_mini_shot > MINI_SHOT_DELAY:
            for mini_x, mini_y in get_mini_ship_positions():
                mini_bullets.append(
                    pygame.Rect(mini_x + 12, mini_y, 3, 8)
                )
            last_mini_shot = now

        spawn_delay = max(
            ENEMY_MIN_SPAWN_DELAY,
            ENEMY_START_SPAWN_DELAY - score * ENEMY_SPAWN_SCORE_REDUCTION
        )
        enemy_speed = min(
            ENEMY_MAX_SPEED,
            ENEMY_START_SPEED + score // ENEMY_SPEED_SCORE_STEP
        )

        if now - last_enemy > spawn_delay:
            spawn_meteor()
            last_enemy = now

        for group in (bullets, mini_bullets):
            for bullet in group[:]:
                bullet.y -= 8
                if bullet.bottom < 0:
                    group.remove(bullet)

        for enemy in enemies[:]:
            enemy_rect = enemy["rect"]
            enemy_rect.y += enemy_speed
            enemy_rect.x += enemy["x_speed"]
            if enemy_rect.left < 0 or enemy_rect.right > WIDTH:
                enemy["x_speed"] *= -1

            if enemy["type"] == "shooter" and now - enemy["last_shot"] > METEOR_SHOT_DELAY:
                enemy_bullets.append(
                    pygame.Rect(enemy_rect.centerx - 3, enemy_rect.bottom, 6, 12)
                )
                enemy["last_shot"] = now

            if enemy_rect.top > HEIGHT:
                enemies.remove(enemy)
                lose_life()

        for bullet in enemy_bullets[:]:
            bullet.y += 5
            if bullet.top > HEIGHT:
                enemy_bullets.remove(bullet)
            elif player.colliderect(bullet):
                enemy_bullets.remove(bullet)
                lose_life(True)

        for powerup in powerups[:]:
            powerup[0].y += 3
            if powerup[0].top > HEIGHT:
                powerups.remove(powerup)
            elif player.colliderect(powerup[0]):
                if powerup[1] == "life":
                    lives = min(3, lives + 1)
                else:
                    rapid_fire_until = now + RAPID_FIRE_TIME
                powerups.remove(powerup)

        for bullet_group in (bullets, mini_bullets):
            for bullet in bullet_group[:]:
                for enemy in enemies[:]:
                    enemy_rect = enemy["rect"]
                    if bullet.colliderect(enemy_rect):
                        bullet_group.remove(bullet)
                        if enemy["type"] == "splitter":
                            spawn_meteor(enemy_rect.centerx - 9, enemy_rect.centery - 9,
                                         "small", -2)
                            spawn_meteor(enemy_rect.centerx - 9, enemy_rect.centery - 9,
                                         "small", 2)
                        if random.randint(1, 5) == 1:
                            powerup_type = random.choice(("life", "rapid"))
                            powerups.append([enemy_rect.copy(), powerup_type])
                        enemies.remove(enemy)
                        score += 1
                        kills_since_boss += 1
                        if kills_since_boss >= 20:
                            kills_since_boss = 0
                            if boss is None:
                                spawn_boss()
                            else:
                                pending_bosses += 1
                        if score > high_score:
                            high_score = score
                            save_high_score()
                        break

        if boss is not None:
            boss.x += boss_direction * BOSS_SPEED
            if boss.left <= 0 or boss.right >= WIDTH:
                boss_direction *= -1

            for bullet_group in (bullets, mini_bullets):
                if boss is None:
                    break
                for bullet in bullet_group[:]:
                    if bullet.colliderect(boss):
                        bullet_group.remove(bullet)
                        boss_health -= 1
                        if boss_health <= 0:
                            boss = None
                            if pending_bosses > 0:
                                pending_bosses -= 1
                                spawn_boss()
                        break

        for enemy in enemies[:]:
            if player.colliderect(enemy["rect"]):
                enemies.remove(enemy)
                lose_life(True)
                break


def draw_menu():
    draw_text("SPACE SURVIVOR", big_font, (255, 255, 255), (WIDTH // 2, 180))
    draw_text("Best score: " + str(high_score), font, (255, 220, 100),
              (WIDTH // 2, 250))
    draw_button(play_button, "PLAY", (45, 95, 145))
    draw_button(exit_button, "EXIT", (90, 90, 90))
    draw_text("Press ENTER to play", font, (200, 200, 200),
              (WIDTH // 2, 480))


def draw_game():
    if state != "game_over":
        screen.blit(player_image, player)
        if score >= UPGRADE_KILLS:
            for mini_position in get_mini_ship_positions():
                screen.blit(mini_player_image, mini_position)

    for bullet in bullets:
        pygame.draw.rect(screen, (100, 235, 255), bullet)

    for bullet in mini_bullets:
        pygame.draw.rect(screen, (255, 190, 80), bullet)

    for enemy in enemies:
        meteor_image = small_enemy_image if enemy["type"] == "small" else enemy_image
        screen.blit(meteor_image, enemy["rect"])
        if enemy["type"] == "shooter":
            pygame.draw.ellipse(screen, (255, 80, 80), enemy["rect"], 2)
        elif enemy["type"] == "splitter":
            pygame.draw.ellipse(screen, (190, 100, 255), enemy["rect"], 2)

    for bullet in enemy_bullets:
        pygame.draw.rect(screen, (255, 100, 100), bullet)

    powerup_colors = {"life": (70, 220, 100), "rapid": (255, 200, 60)}
    for rect, kind in powerups:
        pygame.draw.rect(screen, powerup_colors[kind], rect, border_radius=5)
        draw_text("+" if kind == "life" else "S", small_font,
                  (30, 30, 30), rect.center)

    if boss is not None:
        pygame.draw.rect(screen, (155, 35, 75), boss, border_radius=12)
        pygame.draw.ellipse(screen, (255, 115, 65), boss.inflate(-36, -18))
        pygame.draw.rect(screen, (70, 20, 30), (WIDTH // 2 - 80, 125, 160, 12))
        health_width = int(160 * boss_health / BOSS_MAX_HEALTH)
        pygame.draw.rect(screen, (255, 55, 75),
                         (WIDTH // 2 - 80, 125, health_width, 12))
        draw_text("BOSS", font, (255, 220, 100), (WIDTH // 2, 25))

    labels = (
        ("Score: " + str(score), font, (255, 255, 255), (15, 15)),
        ("Lives: " + str(lives), font, (255, 255, 255), (WIDTH - 125, 15)),
        ("Best: " + str(high_score), font, (255, 220, 100), (15, 50)),
        ("Wave: " + str(score // KILLS_PER_WAVE + 1), small_font,
         (255, 255, 255), (WIDTH - 125, 52)),
    )
    for text, text_font, color, position in labels:
        screen.blit(text_font.render(text, True, color), position)

    draw_text("UPGRADE", font, (255, 255, 255), (70, 95))
    pygame.draw.rect(screen, (70, 70, 70), (15, 110, 110, 12))
    upgrade_width = int(110 * min(score, UPGRADE_KILLS) / UPGRADE_KILLS)
    pygame.draw.rect(screen, (70, 220, 130),
                     (15, 110, upgrade_width, 12))
    if state == "paused":
        draw_text("PAUSED", big_font, (255, 255, 255),
                  (WIDTH // 2, HEIGHT // 2 - 85))
        draw_button(resume_button, "CONTINUE", (45, 95, 145))
        draw_button(menu_button, "MAIN MENU", (90, 90, 90))
        draw_text("ENTER or ESC - continue", small_font, (200, 200, 200),
                  (WIDTH // 2, HEIGHT // 2 + 105))

    if state == "game_over":
        for text, text_font, color, y in (
            ("GAME OVER", big_font, (255, 220, 100), HEIGHT // 2 - 40),
            ("Score: " + str(score), font, (255, 255, 255), HEIGHT // 2 + 10),
            ("Press R to play again", font, (255, 255, 255), HEIGHT // 2 + 55),
            ("Best score: " + str(high_score), font, (255, 220, 100), HEIGHT // 2 + 95),
        ):
            draw_text(text, text_font, color, (WIDTH // 2, y))
        draw_button(restart_button, "PLAY AGAIN", (45, 95, 145))
        draw_button(game_over_menu_button, "MAIN MENU", (90, 90, 90))


def draw_screen():
    screen.blit(background, (0, 0))
    if state == "menu":
        draw_menu()
    else:
        draw_game()
    pygame.display.flip()


state = "menu"
player_speed = 5
reset_game()
play_button = pygame.Rect(WIDTH // 2 - 100, 310, 200, 50)
exit_button = pygame.Rect(WIDTH // 2 - 100, 380, 200, 50)
resume_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 - 25, 300, 45)
menu_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 35, 300, 45)
restart_button = pygame.Rect(WIDTH // 2 - 120, HEIGHT // 2 + 125, 240, 45)
game_over_menu_button = pygame.Rect(WIDTH // 2 - 120, HEIGHT // 2 + 180, 240, 45)
running = True


def run_game():
    while running:
        clock.tick(60)
        now = pygame.time.get_ticks()
        handle_events()
        keys = pygame.key.get_pressed()
        update_game(now, keys)
        draw_screen()

    pygame.quit()
