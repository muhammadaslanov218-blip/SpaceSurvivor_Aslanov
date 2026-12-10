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
background = pygame.image.load(os.path.join(photos_dir, "background.png")).convert()

shoot_sound = pygame.mixer.Sound(os.path.join(sounds_dir, "shoot.wav"))
hit_sound = pygame.mixer.Sound(os.path.join(sounds_dir, "hit.wav"))

font = pygame.font.Font(None, 36)
big_font = pygame.font.Font(None, 64)

BOSS_MAX_HEALTH = 12
UPGRADE_KILLS = 10
MINI_SHOT_DELAY = 650
mini_player_image = pygame.transform.scale(player_image, (28, 28))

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


def reset_game():
    global player, bullets, mini_bullets, enemies, score, lives
    global last_enemy, last_shot, last_mini_shot
    global boss, boss_health, boss_direction
    global kills_since_boss, pending_bosses

    player = player_image.get_rect()
    player.centerx = WIDTH // 2
    player.bottom = HEIGHT - 20

    bullets = []
    mini_bullets = []
    enemies = []
    score = 0
    lives = 3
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


def get_mini_ship_positions():
    mini_y = max(0, min(HEIGHT - 28, player.centery - 14))
    left_x = max(0, player.left - 30)
    right_x = min(WIDTH - 28, player.right + 2)
    return ((left_x, mini_y), (right_x, mini_y))


state = "menu"
player_speed = 5
reset_game()
running = True

while running:
    clock.tick(60)
    now = pygame.time.get_ticks()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if state == "playing":
                    state = "paused"
                elif state == "paused":
                    state = "playing"
                else:
                    running = False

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

    keys = pygame.key.get_pressed()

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

        if keys[pygame.K_SPACE] and now - last_shot > 300:
            bullets.append(pygame.Rect(player.centerx - 3, player.top, 6, 16))
            shoot_sound.play()
            last_shot = now

        if score >= UPGRADE_KILLS and now - last_mini_shot > MINI_SHOT_DELAY:
            for mini_x, mini_y in get_mini_ship_positions():
                mini_bullets.append(
                    pygame.Rect(mini_x + 12, mini_y, 3, 8)
                )
            last_mini_shot = now

        spawn_delay = max(350, 1000 - score * 15)
        enemy_speed = min(7, 3 + score // 8)

        if now - last_enemy > spawn_delay:
            x = random.randint(20, WIDTH - 50)
            enemies.append(enemy_image.get_rect(topleft=(x, -40)))
            last_enemy = now

        for bullet in bullets[:]:
            bullet.y -= 8
            if bullet.bottom < 0:
                bullets.remove(bullet)

        for bullet in mini_bullets[:]:
            bullet.y -= 8
            if bullet.bottom < 0:
                mini_bullets.remove(bullet)

        for enemy in enemies[:]:
            enemy.y += enemy_speed
            if enemy.top > HEIGHT:
                enemies.remove(enemy)
                lives -= 1
                if lives <= 0:
                    state = "game_over"

        for bullet_group in (bullets, mini_bullets):
            for bullet in bullet_group[:]:
                for enemy in enemies[:]:
                    if bullet.colliderect(enemy):
                        bullet_group.remove(bullet)
                        enemies.remove(enemy)
                        score += 1
                        kills_since_boss += 1
                        if kills_since_boss == 20:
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
            boss.x += boss_direction * 3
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
            if player.colliderect(enemy):
                enemies.remove(enemy)
                lives -= 1
                hit_sound.play()
                if lives <= 0:
                    state = "game_over"
                break

    screen.blit(background, (0, 0))

    if state == "menu":
        draw_text("SPACE SURVIVOR", big_font, (255, 255, 255), (WIDTH // 2, 180))
        draw_text("Best score: " + str(high_score), font, (255, 220, 100),
                  (WIDTH // 2, 250))

        play_button = pygame.Rect(WIDTH // 2 - 100, 310, 200, 50)
        exit_button = pygame.Rect(WIDTH // 2 - 100, 380, 200, 50)

        pygame.draw.rect(screen, (45, 95, 145), play_button, border_radius=8)
        pygame.draw.rect(screen, (90, 90, 90), exit_button, border_radius=8)
        draw_text("PLAY", font, (255, 255, 255), play_button.center)
        draw_text("EXIT", font, (255, 255, 255), exit_button.center)
        draw_text("Press ENTER to play", font, (200, 200, 200),
                  (WIDTH // 2, 480))

    elif state in ("playing", "paused", "game_over"):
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
            screen.blit(enemy_image, enemy)

        if boss is not None:
            pygame.draw.rect(screen, (155, 35, 75), boss, border_radius=12)
            pygame.draw.ellipse(screen, (255, 115, 65), boss.inflate(-36, -18))
            pygame.draw.rect(screen, (70, 20, 30), (WIDTH // 2 - 80, 125, 160, 12))
            health_width = int(160 * boss_health / BOSS_MAX_HEALTH)
            pygame.draw.rect(screen, (255, 55, 75),
                             (WIDTH // 2 - 80, 125, health_width, 12))
            draw_text("BOSS", font, (255, 220, 100), (WIDTH // 2, 25))

        score_text = font.render("Score: " + str(score), True, (255, 255, 255))
        lives_text = font.render("Lives: " + str(lives), True, (255, 255, 255))
        best_text = font.render("Best: " + str(high_score), True, (255, 220, 100))
        screen.blit(score_text, (15, 15))
        screen.blit(lives_text, (WIDTH - 125, 15))
        screen.blit(best_text, (15, 50))

        draw_text("UPGRADE", font, (255, 255, 255), (70, 95))
        pygame.draw.rect(screen, (70, 70, 70), (15, 110, 110, 12))
        upgrade_width = int(110 * min(score, UPGRADE_KILLS) / UPGRADE_KILLS)
        pygame.draw.rect(screen, (70, 220, 130),
                         (15, 110, upgrade_width, 12))

        if state == "paused":
            draw_text("PAUSED", big_font, (255, 255, 255),
                      (WIDTH // 2, HEIGHT // 2 - 50))
            draw_text("ENTER or ESC - continue", font, (255, 255, 255),
                      (WIDTH // 2, HEIGHT // 2 + 10))
            draw_text("Click to return to menu", font, (200, 200, 200),
                      (WIDTH // 2, HEIGHT // 2 + 50))
            resume_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 - 5, 300, 45)
            menu_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 45, 300, 45)

        if state == "game_over":
            draw_text("GAME OVER", big_font, (255, 220, 100),
                      (WIDTH // 2, HEIGHT // 2 - 40))
            draw_text("Score: " + str(score), font, (255, 255, 255),
                      (WIDTH // 2, HEIGHT // 2 + 10))
            draw_text("Press R to play again", font, (255, 255, 255),
                      (WIDTH // 2, HEIGHT // 2 + 55))
            draw_text("Best score: " + str(high_score), font, (255, 220, 100),
                      (WIDTH // 2, HEIGHT // 2 + 95))

    pygame.display.flip()

pygame.quit()
