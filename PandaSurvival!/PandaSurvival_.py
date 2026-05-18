import pygame
import sys
import random
import json
import os
import settings 
from settings import *
from Src.player import Panda, DropItem  
from Src.enemies import Zombie, Boss 

# --- 1. KHỞI TẠO PYGAME, MIXER & CỬA SỔ ---
# [FIX] Thêm pre_init để tránh lag âm thanh và khớp tần số file mp3/wav
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
pygame.mixer.init() 
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Panda Survival - Version 2026")
clock = pygame.time.Clock()

# --- 2. HỆ THỐNG LƯU TRỮ ĐIỂM CAO ---
HIGHSCORE_FILE = "highscores.json"

def load_highscores():
    if not os.path.exists(HIGHSCORE_FILE):
        return []
    try:
        with open(HIGHSCORE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_new_score(name, score):
    scores = load_highscores()
    scores.append({"name": name, "score": score})
    scores = sorted(scores, key=lambda x: x['score'], reverse=True)[:5]
    with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
        json.dump(scores, f, ensure_ascii=False, indent=4)

# --- 3. HỆ THỐNG FONT CHỮ ---
def get_font(size):
    return pygame.font.SysFont("Segoe UI", size, bold=True)

font_large = get_font(70)
font_medium = get_font(35)
font_small = get_font(22)

# --- 4. TẢI TÀI NGUYÊN (HÌNH ẢNH & ÂM THANH) ---
menu_bg = None
floor_surf = None
obstacle_imgs = []

# [FIX LỖI ẢNH 3] Khai báo sidebar_overlay ở đây để tránh lỗi "not defined"
sidebar_overlay = pygame.Surface((450, SCREEN_HEIGHT), pygame.SRCALPHA)
sidebar_overlay.fill((0, 0, 0, 160))
TOTAL_MAP_WIDTH = SCREEN_WIDTH * 4

# Khởi tạo các biến chứa âm thanh
sfx_panda_attack = None
sfx_panda_hit = None    # [MỚI] Âm thanh Panda mất máu
sfx_zombie_spawn = None
sfx_zombie_hit = None

try:
    # --- Load Hình Ảnh (Giữ nguyên logic của bro) ---
    path_floor = "Assets/Images/floor/" 
    f1 = pygame.image.load(path_floor + "floor1.png").convert_alpha()
    f2 = pygame.image.load(path_floor + "floor2.png").convert_alpha()
    f3 = pygame.image.load(path_floor + "floor3.png").convert_alpha()
    f4 = pygame.image.load(path_floor + "floor4.png").convert_alpha()

    floor_surf = pygame.Surface((TOTAL_MAP_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    floor_surf.blit(pygame.transform.scale(f1, (SCREEN_WIDTH, SCREEN_HEIGHT)), (0, 0))
    floor_surf.blit(pygame.transform.scale(f2, (SCREEN_WIDTH, SCREEN_HEIGHT)), (SCREEN_WIDTH, 0))
    floor_surf.blit(pygame.transform.scale(f3, (SCREEN_WIDTH, SCREEN_HEIGHT)), (SCREEN_WIDTH * 2, 0))
    floor_surf.blit(pygame.transform.scale(f4, (SCREEN_WIDTH, SCREEN_HEIGHT)), (SCREEN_WIDTH * 3, 0))

    menu_bg_path = "Assets/background/menu_bg.png"
    if os.path.exists(menu_bg_path):
        menu_bg = pygame.image.load(menu_bg_path).convert()
        menu_bg = pygame.transform.scale(menu_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
    
    path_obs = "Assets/Images/obstacles/"
    for i in range(1, 6): 
        obs_file = f"{path_obs}{i}.png"
        if os.path.exists(obs_file):
            img = pygame.image.load(obs_file).convert_alpha()
            obstacle_imgs.append(img)

    # --- [FIX ÂM THANH] Đổi .mp4 thành .mp3 cho đúng với thư mục của bro ---
    # Load Nhạc nền
    bgm_path = "Assets/Sounds/background/bgm.mp3"
    if os.path.exists(bgm_path):
        pygame.mixer.music.load(bgm_path) 
        pygame.mixer.music.set_volume(0.3)

    # Load SFX (Hiệu ứng) - Sửa đuôi file và đường dẫn theo ảnh thư mục
    sfx_panda_attack = pygame.mixer.Sound("Assets/Sounds/panda/panda_attack.mp3")
    sfx_panda_hit = pygame.mixer.Sound("Assets/Sounds/panda/panda_hit.mp3") # [MỚI]
    sfx_zombie_spawn = pygame.mixer.Sound("Assets/Sounds/zombie/zombie_spawn.mp3")
    sfx_zombie_hit = pygame.mixer.Sound("Assets/Sounds/zombie/zombie_hit.mp3")
    
except Exception as e:
    print(f"Lỗi load tài nguyên: {e}")

# --- 5. BIẾN TOÀN CỤC ---
panda = None
zombies = []
particles = []
obstacles = []            
active_obstacle_data = [] 
drops = []
current_wave = 1
zombies_killed_in_wave = 0
total_zombies_in_wave = START_ZOMBIE_COUNT 
is_boss_wave = False
boss_spawned = False
game_state = "MENU" 
score = 0
high_score = 0
camera_x = 0 
intro_timer = 0
boss_warning_timer = 0
user_name = "" 

scores_data = load_highscores()
high_score = scores_data[0]['score'] if scores_data else 0

# --- 6. HÀM HỖ TRỢ ---
def get_safe_spawn_pos(camera_x, obstacles_list):
    for _ in range(15):
        spawn_x = camera_x + SCREEN_WIDTH + random.randint(100, 500)
        spawn_y = random.randint(100, SCREEN_HEIGHT - 100)
        temp_rect = pygame.Rect(spawn_x, spawn_y, 40, 40)
        collision = any(temp_rect.colliderect(obs) for obs in obstacles_list)
        if not collision: return spawn_x, spawn_y
    return camera_x + SCREEN_WIDTH + 300, SCREEN_HEIGHT // 2

def draw_text(text, font, color, x, y, center=False):
    img = font.render(str(text), True, color)
    rect = img.get_rect(center=(x, y)) if center else img.get_rect(topleft=(x, y))
    screen.blit(img, rect)

def reset_game():
    global panda, zombies, particles, score, camera_x, intro_timer, obstacles, drops, active_obstacle_data
    global current_wave, zombies_killed_in_wave, total_zombies_in_wave, is_boss_wave, boss_spawned, boss_warning_timer, user_name
    
    panda = Panda()
    drops, particles, zombies = [], [], []
    user_name = ""
    active_obstacle_data = list(settings.MANUAL_OBSTACLES) 
    obstacles = [item[0] for item in active_obstacle_data] 
    current_wave, zombies_killed_in_wave = 1, 0
    total_zombies_in_wave = START_ZOMBIE_COUNT
    is_boss_wave, boss_spawned, boss_warning_timer, score, camera_x = False, False, 0, 0, 0
    intro_timer = 240 
    
    # Phát nhạc nền khi bắt đầu
    pygame.mixer.music.play(-1)

# Căn chỉnh nút
btn_start = pygame.Rect(80, 350, 280, 55)
btn_info = pygame.Rect(80, 430, 280, 55)
btn_back = pygame.Rect(80, 620, 160, 45)

reset_game()

# --- 7. VÒNG LẶP CHÍNH ---
running = True
while running:
    mouse_pos = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state == "MENU":
                if btn_start.collidepoint(mouse_pos):
                    reset_game()
                    game_state = "INTRO"
                elif btn_info.collidepoint(mouse_pos):
                    game_state = "INFO"
            elif game_state == "INFO":
                if btn_back.collidepoint(mouse_pos):
                    game_state = "MENU"

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and game_state == "MENU":
                running = False
            if game_state == "PLAYING":
                # Phát âm thanh khi nhấn phím tấn công
                if event.key in [pygame.K_j, pygame.K_k, pygame.K_l]:
                    if sfx_panda_attack: sfx_panda_attack.play()
                panda.use_skill(event.key, zombies, particles)
            elif game_state == "GAME_OVER":
                if event.key == pygame.K_RETURN:
                    final_name = user_name if user_name.strip() != "" else "Panda"
                    save_new_score(final_name, score)
                    scores_data = load_highscores()
                    high_score = scores_data[0]['score'] if scores_data else 0
                    game_state = "LEADERBOARD"
                elif event.key == pygame.K_BACKSPACE:
                    user_name = user_name[:-1]
                elif len(user_name) < 12 and event.unicode.isprintable():
                    user_name += event.unicode
            elif game_state == "LEADERBOARD":
                if event.key in [pygame.K_ESCAPE, pygame.K_RETURN]:
                    game_state = "MENU"

    # --- 8. RENDER ---
    if game_state == "MENU":
        if menu_bg: screen.blit(menu_bg, (0, 0))
        else: screen.fill((30, 30, 30))
        screen.blit(sidebar_overlay, (0, 0)) 
        
        draw_text("PANDA", font_large, (255, 255, 255), 80, 100)
        draw_text("SURVIVAL", font_large, (255, 215, 0), 80, 180)
        draw_text(f"KỶ LỤC: {high_score}", font_small, (150, 150, 150), 80, 270)
        
        color_s = (255, 215, 0) if btn_start.collidepoint(mouse_pos) else (255, 255, 255)
        draw_text("BẮT ĐẦU CHƠI", font_medium, color_s, 80, 350)
        color_i = (255, 215, 0) if btn_info.collidepoint(mouse_pos) else (255, 255, 255)
        draw_text("HƯỚNG DẪN", font_medium, color_i, 80, 430)
        draw_text("[Nhấn ESC để thoát]", font_small, (80, 80, 80), 80, 680)

    elif game_state == "INFO":
        if menu_bg: screen.blit(menu_bg, (0, 0))
        screen.blit(sidebar_overlay, (0, 0))
        draw_text("PHÍM ĐIỀU KHIỂN", font_medium, (255, 215, 0), 80, 100)
        instructions = ["- W, A, S, D: Di chuyển", "- Phím J: Đánh thường", "- Phím K: Kỹ năng", "- Phím L: Tuyệt kỹ", "- Enter: Lưu điểm"]
        for i, text in enumerate(instructions):
            draw_text(text, font_small, (255, 255, 255), 80, 200 + i * 50)
        color_b = (255, 215, 0) if btn_back.collidepoint(mouse_pos) else (255, 255, 255)
        draw_text("< QUAY LẠI", font_small, color_b, 80, 620)

    elif game_state == "GAME_OVER":
        screen.fill((10, 10, 15))
        draw_text("BẠN ĐÃ HY SINH!", font_large, (231, 76, 60), SCREEN_WIDTH//2, 150, center=True)
        draw_text(f"ĐIỂM SỐ: {score}", font_medium, (255, 255, 255), SCREEN_WIDTH//2, 240, center=True)
        draw_text("NHẬP TÊN CAO THỦ:", font_small, (150, 150, 150), SCREEN_WIDTH//2, 330, center=True)
        input_rect = pygame.Rect(SCREEN_WIDTH//2 - 150, 370, 300, 50)
        pygame.draw.rect(screen, (30, 30, 40), input_rect, border_radius=10)
        pygame.draw.rect(screen, (255, 215, 0), input_rect, 2, border_radius=10)
        cursor = "_" if (pygame.time.get_ticks() // 500) % 2 == 0 else " "
        draw_text(user_name + cursor, font_medium, (255, 255, 255), SCREEN_WIDTH//2, 395, center=True)
        draw_text("ẤN ENTER ĐỂ LƯU KỶ LỤC", font_small, (100, 100, 100), SCREEN_WIDTH//2, 450, center=True)

    elif game_state == "PLAYING":
        camera_x = max(0, min(panda.rect.centerx - SCREEN_WIDTH // 2, TOTAL_MAP_WIDTH - SCREEN_WIDTH))
        if floor_surf: screen.blit(floor_surf, (-camera_x, 0))
        else: screen.fill((45, 45, 45))

        for rect, img_idx in active_obstacle_data:
            if 0 <= img_idx < len(obstacle_imgs):
                img_scaled = pygame.transform.scale(obstacle_imgs[img_idx], (rect.width, rect.height))
                screen.blit(img_scaled, (rect.x - camera_x, rect.y))

        keys = pygame.key.get_pressed()
        panda.move(keys, obstacles, camera_x)
        panda.update_logic(zombies, particles, drops) 

        # --- LOGIC ZOMBIE & XỬ LÝ ÂM THANH VA CHẠM ---
        new_zombies = []
        for z in zombies:
            old_z_hp = z.hp 
            z.update(panda, obstacles)
            
            # Zombie trúng đòn
            if z.hp < old_z_hp and z.hp > 0:
                if sfx_zombie_hit: sfx_zombie_hit.play()

            if z.hp <= 0:
                score += 10 * current_wave
                zombies_killed_in_wave += 1
                if random.random() < DROP_RATE:
                    drops.append(DropItem(z.rect.centerx, z.rect.centery, random.choice(["hp", "mana"])))
            else:
                if z.hitbox.colliderect(panda.hitbox):
                    damage = BOSS_DAMAGE if isinstance(z, Boss) else ZOMBIE_DAMAGE
                    
                    # [MỚI] Kiểm tra máu Panda trước khi nhận sát thương
                    old_panda_hp = panda.hp
                    panda.take_damage(damage)
                    
                    # Nếu máu giảm thực sự (không phải đang bất tử) -> Phát tiếng kêu đau
                    if panda.hp < old_panda_hp:
                        if sfx_panda_hit: sfx_panda_hit.play()
                        
                new_zombies.append(z)
        zombies = new_zombies

        # Spawning Zombie
        if not is_boss_wave and len(zombies) < 6 and (zombies_killed_in_wave + len(zombies)) < total_zombies_in_wave:
            sx, sy = get_safe_spawn_pos(camera_x, obstacles)
            zombies.append(Zombie(sx, sy, current_wave))
            if sfx_zombie_spawn: sfx_zombie_spawn.play()

        elif is_boss_wave and not boss_spawned:
            if boss_warning_timer == 0: boss_warning_timer = 180
            if boss_warning_timer > 1:
                warn_color = (255, 0, 0) if (boss_warning_timer // 15) % 2 == 0 else (255, 255, 255)
                draw_text("!!! CẢNH BÁO: BOSS XUẤT HIỆN !!!", font_large, warn_color, SCREEN_WIDTH//2, SCREEN_HEIGHT//2, center=True)
                boss_warning_timer -= 1
            else:
                sx, sy = get_safe_spawn_pos(camera_x, obstacles)
                zombies.append(Boss(sx, sy, current_wave, current_wave // BOSS_WAVE_INTERVAL))
                if sfx_zombie_spawn: sfx_zombie_spawn.play()
                boss_spawned = True

        # Wave control
        if zombies_killed_in_wave >= total_zombies_in_wave and len(zombies) == 0:
            current_wave += 1
            if current_wave > MAX_WAVES: 
                pygame.mixer.music.stop() 
                game_state = "GAME_OVER"
            else:
                zombies_killed_in_wave, boss_spawned, boss_warning_timer = 0, False, 0
                is_boss_wave = (current_wave % BOSS_WAVE_INTERVAL == 0)
                total_zombies_in_wave = 1 if is_boss_wave else START_ZOMBIE_COUNT + current_wave * WAVE_INCREMENT
                game_state, intro_timer = "INTRO", 240 

        for d in drops: d.draw(screen, camera_x)
        for z in zombies: z.draw(screen, camera_x)
        for p in particles[:]:
            p.update(); p.draw(screen, camera_x)
            if p.life <= 0: particles.remove(p)
        panda.draw(screen, camera_x)
        
        # UI
        ui_right_x = SCREEN_WIDTH - 220
        draw_text(f"MÀN {current_wave}", font_small, (255, 255, 255), ui_right_x, 10)
        pygame.draw.rect(screen, (60, 60, 60), (ui_right_x, 35, 200, 10), border_radius=5)
        progress = (zombies_killed_in_wave / total_zombies_in_wave) if total_zombies_in_wave > 0 else 0
        pygame.draw.rect(screen, (46, 204, 113), (ui_right_x, 35, 200 * progress, 10), border_radius=5)
        draw_text(f"SCORE: {score}", font_small, (255, 215, 0), SCREEN_WIDTH // 2, 10, center=True)
        
        if panda.hp <= 0: 
            pygame.mixer.music.stop() 
            game_state = "GAME_OVER"

    elif game_state == "INTRO":
        screen.fill((0, 0, 0))
        msg = f"BẮT ĐẦU MÀN {current_wave}!"
        if intro_timer > 160: msg = "THẾ GIỚI SỤP ĐỔ..."
        elif intro_timer > 80: msg = "PANDA CỐ GẮNG SỐNG SÓT"
        draw_text(msg, font_medium, (255, 255, 255), SCREEN_WIDTH//2, SCREEN_HEIGHT//2, center=True)
        intro_timer -= 1
        if intro_timer <= 0: game_state = "PLAYING"

    elif game_state == "LEADERBOARD":
        if menu_bg: screen.blit(menu_bg, (0, 0))
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        draw_text("TOP 5 CHIẾN BINH", font_medium, (255, 215, 0), SCREEN_WIDTH//2, 100, center=True)
        lb_data = load_highscores()
        for i, entry in enumerate(lb_data):
            y_pos = 200 + i * 60
            color = (255, 215, 0) if i == 0 else (255, 255, 255)
            draw_text(f"{i+1}. {entry['name']}", font_small, color, SCREEN_WIDTH//2 - 100, y_pos)
            draw_text(str(entry['score']), font_small, color, SCREEN_WIDTH//2 + 100, y_pos)
        draw_text("ẤN ENTER ĐỂ VỀ MENU", font_small, (100, 100, 100), SCREEN_WIDTH//2, 600, center=True)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()