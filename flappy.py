import pygame
import random
import sys
from pathlib import Path

pygame.init()
pygame.mixer.init()

# ----------- CONFIGURATION -----------
class Config:
    FULLSCREEN = False
    FPS = 60

    SCREEN_W = 480
    SCREEN_H = 640

    PIPE_WIDTH = 80
    PIPE_GAP = 180
    PIPE_SPEED = 3.5

    GROUND_HEIGHT = 100
    BIRD_RADIUS = 24

    ASSET_DIR = Path('.')  # Assets folder

    BG_FILENAME = "background.jpg"
    GROUND_FILENAME = "ground.jpg"
    CLOUDS_FILENAME = "clouds.png"
    BIRD_FILENAME = "1.png"  
    PIPE_FILENAME = "pipe.jpg"

    MUSIC_FILENAME = "music.mp3"

    SFX_FLAP = "flap.wav"
    SFX_POINT = "point.wav"
    SFX_GAMEOVER = "gameover.wav"

    GRAVITY = 0.5
    JUMP_VELOCITY = -10

    FONT_NAME = "comicsansms"
    HIGHSCORE_FILE = "highscore.txt"


def load_image(filename, scale=None):
    """Load image with optional scaling."""
    path = Config.ASSET_DIR / filename
    if path.exists():
        img = pygame.image.load(str(path)).convert_alpha()
        if scale:
            img = pygame.transform.smoothscale(img, scale)
        return img
    print(f"Warning: Could not load image '{filename}'")
    return None


def load_sound(filename):
    """Load sound effect."""
    path = Config.ASSET_DIR / filename
    if path.exists():
        try:
            return pygame.mixer.Sound(str(path))
        except Exception as e:
            print(f"Error loading sound '{filename}': {e}")
    return None


def load_highscore():
    """Read highscore from file."""
    path = Config.ASSET_DIR / Config.HIGHSCORE_FILE
    if path.exists():
        try:
            with open(path, "r") as f:
                return int(f.read())
        except Exception:
            pass
    return 0


def save_highscore(score):
    """Save highscore to file."""
    path = Config.ASSET_DIR / Config.HIGHSCORE_FILE
    try:
        with open(path, "w") as f:
            f.write(str(score))
    except Exception as e:
        print(f"Failed to save highscore: {e}")


def main():
    # Setup display
    if Config.FULLSCREEN:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        Config.SCREEN_W, Config.SCREEN_H = screen.get_size()
    else:
        screen = pygame.display.set_mode((Config.SCREEN_W, Config.SCREEN_H))

    clock = pygame.time.Clock()

    # Fonts
    font_large = pygame.font.SysFont(Config.FONT_NAME, 72, bold=True)
    font_medium = pygame.font.SysFont(Config.FONT_NAME, 40, bold=True)
    font_small = pygame.font.SysFont(Config.FONT_NAME, 24)

    # Colors
    COLOR_BG_FALLBACK = (135, 206, 250)  # Sky blue
    COLOR_GROUND_FALLBACK = (194, 178, 128)  # Earth tone
    COLOR_MENU_BG = (30, 30, 30)
    COLOR_MENU_TEXT = (230, 230, 230)
    COLOR_MENU_HIGHLIGHT = (255, 215, 0)
    COLOR_SCORE = (255, 255, 255)
    COLOR_SCORE_SHADOW = (0, 0, 0)
    COLOR_GAMEOVER = (255, 60, 60)
    COLOR_HIGHSCORE = (255, 215, 0)

    # Load assets
    background = load_image(Config.BG_FILENAME, (Config.SCREEN_W, Config.SCREEN_H))
    ground_img = load_image(Config.GROUND_FILENAME)
    clouds_img = load_image(Config.CLOUDS_FILENAME, (Config.SCREEN_W, 150))
    pipe_img = load_image(Config.PIPE_FILENAME)
    bird_img = load_image(Config.BIRD_FILENAME, (Config.BIRD_RADIUS * 2, Config.BIRD_RADIUS * 2))

    if ground_img:
        ground_img = pygame.transform.smoothscale(ground_img, (Config.SCREEN_W, Config.GROUND_HEIGHT))
    else:
        print("Warning: Ground image missing, fallback rectangle will be used.")

    flap_sfx = load_sound(Config.SFX_FLAP)
    point_sfx = load_sound(Config.SFX_POINT)
    gameover_sfx = load_sound(Config.SFX_GAMEOVER)

    # Music setup
    music_on = True
    try:
        music_path = Config.ASSET_DIR / Config.MUSIC_FILENAME
        if music_path.exists():
            pygame.mixer.music.load(str(music_path))
            pygame.mixer.music.set_volume(0.3)
            pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"Could not load music: {e}")
        music_on = False

    # Game variables
    bird_x = Config.SCREEN_W // 4
    bird_y = Config.SCREEN_H // 2
    bird_vy = 0
    pipe_list = []
    score = 0
    highscore = load_highscore()
    state = "menu"
    menu_options = ["Start Game", "Settings", "Quit"]
    menu_selected = 0
    last_spawn_time = 0
    ground_scroll = 0
    clouds_scroll = 0

    # Score animation variables
    score_scale = 1.0
    score_scale_target = 1.0
    score_scale_speed = 0.15

    def draw_text_with_shadow(text, font, pos, text_color, shadow_color=(0, 0, 0), shadow_offset=(2, 2)):
        shadow_pos = (pos[0] + shadow_offset[0], pos[1] + shadow_offset[1])
        shadow_surf = font.render(text, True, shadow_color)
        text_surf = font.render(text, True, text_color)
        screen.blit(shadow_surf, shadow_pos)
        screen.blit(text_surf, pos)

    def draw_centered_text(text, font, center_pos, color, shadow=True):
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=center_pos)
        if shadow:
            shadow_surf = font.render(text, True, (0, 0, 0))
            screen.blit(shadow_surf, (rect.x + 2, rect.y + 2))
        screen.blit(surf, rect.topleft)

    def draw_background():
        nonlocal clouds_scroll
        if background:
            screen.blit(background, (0, 0))
        else:
            screen.fill(COLOR_BG_FALLBACK)

        if clouds_img:
            clouds_scroll -= Config.PIPE_SPEED / 2
            if clouds_scroll <= -Config.SCREEN_W:
                clouds_scroll = 0
            screen.blit(clouds_img, (clouds_scroll, 50))
            screen.blit(clouds_img, (clouds_scroll + Config.SCREEN_W, 50))

    def draw_ground():
        nonlocal ground_scroll
        if ground_img:
            ground_scroll -= Config.PIPE_SPEED
            if ground_scroll <= -Config.SCREEN_W:
                ground_scroll = 0
            screen.blit(ground_img, (ground_scroll, Config.SCREEN_H - Config.GROUND_HEIGHT))
            screen.blit(ground_img, (ground_scroll + Config.SCREEN_W, Config.SCREEN_H - Config.GROUND_HEIGHT))
        else:
            pygame.draw.rect(screen, COLOR_GROUND_FALLBACK,
                             (0, Config.SCREEN_H - Config.GROUND_HEIGHT, Config.SCREEN_W, Config.GROUND_HEIGHT))

    def draw_bird():
        angle = max(min(bird_vy * 3, 45), -30)
        if bird_img:
            rotated_img = pygame.transform.rotate(bird_img, -angle)
            rect = rotated_img.get_rect(center=(bird_x, int(bird_y)))
            screen.blit(rotated_img, rect.topleft)
        else:
            pygame.draw.circle(screen, (255, 255, 0), (bird_x, int(bird_y)), Config.BIRD_RADIUS)
            pygame.draw.circle(screen, (0, 0, 0), (bird_x, int(bird_y)), Config.BIRD_RADIUS, 3)

    def draw_pipe(pipe):
        top_rect = pipe["top"]
        bottom_rect = pipe["bottom"]
        if pipe_img:
            top_img_scaled = pygame.transform.smoothscale(pipe_img, (Config.PIPE_WIDTH, top_rect.height))
            top_img_flipped = pygame.transform.flip(top_img_scaled, False, True)
            screen.blit(top_img_flipped, top_rect.topleft)

            bottom_img_scaled = pygame.transform.smoothscale(pipe_img, (Config.PIPE_WIDTH, bottom_rect.height))
            screen.blit(bottom_img_scaled, bottom_rect.topleft)
        else:
            green = (34, 177, 76)
            dark_green = (20, 120, 50)
            pygame.draw.rect(screen, green, top_rect)
            pygame.draw.rect(screen, green, bottom_rect)
            pygame.draw.rect(screen, dark_green, top_rect, 3)
            pygame.draw.rect(screen, dark_green, bottom_rect, 3)

    def draw_pipes():
        for pipe in pipe_list:
            draw_pipe(pipe)

    def bird_rect():
        return pygame.Rect(bird_x - Config.BIRD_RADIUS, bird_y - Config.BIRD_RADIUS,
                           Config.BIRD_RADIUS * 2, Config.BIRD_RADIUS * 2)

    def check_collision():
        r = bird_rect()
        if r.top <= 0 or r.bottom >= Config.SCREEN_H - Config.GROUND_HEIGHT:
            return True
        for p in pipe_list:
            if r.colliderect(p["top"]) or r.colliderect(p["bottom"]):
                return True
        return False

    def create_pipe():
        margin = Config.BIRD_RADIUS + 20  # Safe margin so bird can fit through gap
        min_top = margin
        max_top = Config.SCREEN_H - Config.GROUND_HEIGHT - Config.PIPE_GAP - margin
        top_height = random.randint(min_top, max_top)
        top_rect = pygame.Rect(Config.SCREEN_W, 0, Config.PIPE_WIDTH, top_height)
        bottom_rect = pygame.Rect(Config.SCREEN_W, top_height + Config.PIPE_GAP, Config.PIPE_WIDTH,
                                  Config.SCREEN_H - Config.GROUND_HEIGHT - (top_height + Config.PIPE_GAP))
        return {"top": top_rect, "bottom": bottom_rect, "passed": False}

    def draw_score(score, scale=1.0, pos=None):
        if pos is None:
            pos = (Config.SCREEN_W // 2, 80)
        score_surf = font_large.render(str(score), True, COLOR_SCORE)
        shadow_surf = font_large.render(str(score), True, COLOR_SCORE_SHADOW)
        score_surf = pygame.transform.rotozoom(score_surf, 0, scale)
        shadow_surf = pygame.transform.rotozoom(shadow_surf, 0, scale)
        x, y = score_surf.get_rect(center=pos).topleft
        screen.blit(shadow_surf, (x + 4, y + 4))
        screen.blit(score_surf, (x, y))

    def draw_highscore(score, pos):
        text = f"Highscore: {score}"
        draw_text_with_shadow(text, font_small, pos, COLOR_HIGHSCORE)

    def draw_menu():
        nonlocal clouds_scroll
        screen.fill(COLOR_MENU_BG)
        if clouds_img:
            clouds_scroll -= 0.3
            if clouds_scroll <= -Config.SCREEN_W:
                clouds_scroll = 0
            screen.blit(clouds_img, (clouds_scroll, 100))
            screen.blit(clouds_img, (clouds_scroll + Config.SCREEN_W, 100))

        title_font = pygame.font.SysFont(Config.FONT_NAME, 90, bold=True)
        title_text = "Islington hopper"

        shadow_surf = title_font.render(title_text, True, (10, 10, 10))
        shadow_rect = shadow_surf.get_rect(center=(Config.SCREEN_W // 2 + 4, Config.SCREEN_H // 4 + 4))
        screen.blit(shadow_surf, shadow_rect)

        title_surf = title_font.render(title_text, True, COLOR_MENU_HIGHLIGHT)
        title_rect = title_surf.get_rect(center=(Config.SCREEN_W // 2, Config.SCREEN_H // 4))
        screen.blit(title_surf, title_rect)

        if bird_img:
            bird_scaled = pygame.transform.smoothscale(bird_img, (Config.BIRD_RADIUS * 4, Config.BIRD_RADIUS * 4))
            bird_pos_x = title_rect.right + 15
            bird_pos_y = title_rect.centery
            bird_rect_img = bird_scaled.get_rect(midleft=(bird_pos_x, bird_pos_y))
            screen.blit(bird_scaled, bird_rect_img)

        spacing = 60
        start_y = Config.SCREEN_H // 2 - spacing
        for i, option in enumerate(menu_options):
            color = COLOR_MENU_HIGHLIGHT if i == menu_selected else COLOR_MENU_TEXT
            pos = (Config.SCREEN_W // 2, start_y + i * spacing)
            draw_centered_text(option, font_medium, pos, color)

    def draw_settings():
        screen.fill(COLOR_MENU_BG)
        draw_centered_text("SETTINGS", font_large, (Config.SCREEN_W // 2, Config.SCREEN_H // 5), COLOR_MENU_HIGHLIGHT)
        music_status = "ON" if music_on else "OFF"
        draw_centered_text(f"Music: {music_status} (Press M to toggle)", font_medium, (Config.SCREEN_W // 2, Config.SCREEN_H // 3),
                           COLOR_MENU_TEXT)
        draw_centered_text("Press ESC to go back", font_small, (Config.SCREEN_W // 2, Config.SCREEN_H // 3 + 60), COLOR_MENU_TEXT)

    def toggle_music():
        nonlocal music_on
        if music_on:
            pygame.mixer.music.pause()
            music_on = False
        else:
            pygame.mixer.music.unpause()
            music_on = True

    def reset_game(to_state=None):
        nonlocal bird_x, bird_y, bird_vy, pipe_list, score, last_spawn_time, score_scale, score_scale_target, state
        bird_x = Config.SCREEN_W // 4
        bird_y = Config.SCREEN_H // 2
        bird_vy = 0
        pipe_list.clear()
        score = 0
        score_scale = 1.0
        score_scale_target = 1.0
        last_spawn_time = pygame.time.get_ticks()
        if to_state is not None:
            state = to_state

    def play_sfx(sfx):
        if sfx:
            sfx.play()

    reset_game()

    running = True
    while running:
        dt = clock.tick(Config.FPS)
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if state == "menu":
                    if event.key == pygame.K_DOWN:
                        menu_selected = (menu_selected + 1) % len(menu_options)
                    elif event.key == pygame.K_UP:
                        menu_selected = (menu_selected - 1) % len(menu_options)
                    elif event.key in [pygame.K_RETURN, pygame.K_SPACE]:
                        selected = menu_options[menu_selected]
                        if selected == "Start Game":
                            state = "playing"
                            pipe_list.append(create_pipe())
                            last_spawn_time = now
                        elif selected == "Settings":
                            state = "settings"
                        elif selected == "Quit":
                            running = False

                elif state == "settings":
                    if event.key == pygame.K_m:
                        toggle_music()
                    elif event.key == pygame.K_ESCAPE:
                        state = "menu"

                elif state == "playing":
                    if event.key == pygame.K_SPACE:
                        bird_vy = Config.JUMP_VELOCITY
                        play_sfx(flap_sfx)
                    elif event.key == pygame.K_ESCAPE:
                        reset_game(to_state="menu")

                elif state == "gameover":
                    if event.key == pygame.K_SPACE:
                        reset_game(to_state="playing")
                        pipe_list.append(create_pipe())
                        last_spawn_time = now
                    elif event.key == pygame.K_ESCAPE:
                        state = "menu"

            elif event.type == pygame.MOUSEBUTTONDOWN:
                x, y = event.pos
                if state == "menu":
                    spacing = 60
                    start_y = Config.SCREEN_H // 2 - spacing
                    for i, option in enumerate(menu_options):
                        text_rect = font_medium.render(option, True, (255, 255, 255)).get_rect(
                            center=(Config.SCREEN_W // 2, start_y + i * spacing))
                        if text_rect.collidepoint(x, y):
                            if option == "Start Game":
                                state = "playing"
                                pipe_list.append(create_pipe())
                                last_spawn_time = now
                            elif option == "Settings":
                                state = "settings"
                            elif option == "Quit":
                                running = False

                elif state == "playing":
                    bird_vy = Config.JUMP_VELOCITY
                    play_sfx(flap_sfx)

                elif state == "gameover":
                    reset_game(to_state="playing")
                    pipe_list.append(create_pipe())
                    last_spawn_time = now

        # Game logic update
        if state == "playing":
            bird_vy += Config.GRAVITY
            bird_y += bird_vy

            # Spawn pipes periodically
            if now - last_spawn_time > 1500:
                pipe_list.append(create_pipe())
                last_spawn_time = now

            # Move pipes and update score
            for pipe in pipe_list:
                pipe["top"].x -= Config.PIPE_SPEED
                pipe["bottom"].x -= Config.PIPE_SPEED

                if not pipe["passed"] and pipe["top"].right < bird_x:
                    pipe["passed"] = True
                    score += 1
                    score_scale = 1.6
                    score_scale_target = 1.0
                    play_sfx(point_sfx)

            # Remove offscreen pipes
            pipe_list = [p for p in pipe_list if p["top"].right > -Config.PIPE_WIDTH]

            # Collision check
            if check_collision():
                play_sfx(gameover_sfx)
                if score > highscore:
                    highscore = score
                    save_highscore(highscore)
                state = "gameover"

        # Animate score scaling smoothly
        if score_scale > score_scale_target:
            score_scale -= score_scale_speed * dt / 16
            if score_scale < score_scale_target:
                score_scale = score_scale_target

        # Draw current screen
        if state == "menu":
            draw_menu()
            draw_highscore(highscore, (10, 10))
        elif state == "settings":
            draw_settings()
        else:
            draw_background()
            draw_pipes()
            draw_bird()
            draw_ground()
            draw_score(score, score_scale)

            if state == "gameover":
                draw_centered_text("GAME OVER", font_large, (Config.SCREEN_W // 2, Config.SCREEN_H // 3), COLOR_GAMEOVER)
                draw_centered_text(f"Score: {score}", font_medium, (Config.SCREEN_W // 2, Config.SCREEN_H // 3 + 80), COLOR_SCORE)
                draw_centered_text(f"Highscore: {highscore}", font_small, (Config.SCREEN_W // 2, Config.SCREEN_H // 3 + 120), COLOR_HIGHSCORE)
                draw_centered_text("Press SPACE to Restart", font_small, (Config.SCREEN_W // 2, Config.SCREEN_H - 80), COLOR_SCORE)
                draw_centered_text("Press ESC to Menu", font_small, (Config.SCREEN_W // 2, Config.SCREEN_H - 50), COLOR_SCORE)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
