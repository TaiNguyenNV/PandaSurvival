import pygame
import math
import random
from settings import *

# --- CLASS HIỆU ỨNG HẠT (GIỮ NGUYÊN) ---
class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.life = 15

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self, screen, camera_x):
        if self.life > 0:
            pygame.draw.circle(screen, self.color, (int(self.x - camera_x), int(self.y)), 2)

# --- CLASS VẬT PHẨM RƠI RA (GIỮ NGUYÊN) ---
class DropItem:
    def __init__(self, x, y, type):
        self.rect = pygame.Rect(x, y, 20, 20)
        self.type = type  
        self.color = (255, 50, 50) if type == "hp" else (50, 50, 255)

    def draw(self, screen, camera_x):
        # Hiệu ứng bay bổng nhịp nhàng
        offset = math.sin(pygame.time.get_ticks() * 0.01) * 5
        pygame.draw.rect(screen, self.color, (self.rect.x - camera_x, self.rect.y + offset, 15, 15), border_radius=3)
        pygame.draw.rect(screen, (255, 255, 255), (self.rect.x - camera_x, self.rect.y + offset, 15, 15), 1, border_radius=3)

class Panda:
    def __init__(self):
        # --- KÍCH THƯỚC & HITBOX ---
        self.width = 36
        self.height = 50
        self.rect = pygame.Rect(SCREEN_WIDTH//2 - self.width//2, SCREEN_HEIGHT//2 - self.height//2, self.width, self.height)
        
        # Hitbox chân dùng để va chạm vật cản và quái (chính xác hơn rect hình ảnh)
        self.hitbox = pygame.Rect(0, 0, 30, 20)
        self.hitbox.midbottom = self.rect.midbottom

        # --- CHỈ SỐ SINH TỒN ---
        self.max_hp = PANDA_HP
        self.hp = self.max_hp
        self.max_mana = 200 
        self.mana = self.max_mana
        
        # --- TRẠNG THÁI ---
        self.speed = PANDA_SPEED
        self.facing_right = True
        self.is_attacking = False
        self.is_moving = False 
        self.attack_timer = 0
        self.attack_range = 0
        self.attack_damage = 0
        self.current_skill_name = ""
        self.anim_frame = 0 # Frame đếm nhịp cho animation
        self.has_dealt_damage = False 

        # --- HỆ THỐNG COMBO PHÍM J ---
        self.combo_step = 0             # Bước combo (0, 1, 2)
        self.last_j_time = 0            # Thời điểm nhấn J cuối
        self.combo_timeout = 800        # Thời gian chờ combo
        self.current_j_idx = 0          # Index ảnh J thực tế

        # --- HỆ THỐNG HỒI CHIÊU ---
        self.cooldowns = {"muda": 0, "muda muda": 0, "Hasaki": 0}
        self.max_cooldowns = {"muda": 0, "muda muda": 80, "Hasaki": 200}

        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 18, bold=True)
        # Font nhỏ hơn để hiện số trên thanh máu/mana
        self.font_status = pygame.font.SysFont("Arial", 14, bold=True)

        # --- 1. LOAD ẢNH DI CHUYỂN ---
        self.walk_imgs_right = []
        self.walk_imgs_left = []
        for i in range(1, 3):
            try:
                img_r = pygame.image.load(f"Assets/Images/moving effect/panda/right_{i}.png").convert_alpha()
                self.walk_imgs_right.append(pygame.transform.scale(img_r, (64, 64)))
                img_l = pygame.image.load(f"Assets/Images/moving effect/panda/left_{i}.png").convert_alpha()
                self.walk_imgs_left.append(pygame.transform.scale(img_l, (64, 64)))
            except:
                surf = pygame.Surface((64, 64)); surf.fill((0, 200, 0))
                self.walk_imgs_right.append(surf); self.walk_imgs_left.append(surf)

        # --- 2. LOAD ẢNH KỸ NĂNG ---
        self.skill_anims = {"J": [], "K": [], "L": []}
        skill_paths = {
            "J": "Assets/Images/attack/panda/J",
            "K": "Assets/Images/skill/K",
            "L": "Assets/Images/ulti/L"
        }
        
        for key, path_prefix in skill_paths.items():
            for i in range(1, 4):
                try:
                    img = pygame.image.load(f"{path_prefix},{i}.png").convert_alpha()
                    size = (80, 80) if key == "J" else (120, 120)
                    self.skill_anims[key].append(pygame.transform.scale(img, size))
                except:
                    self.skill_anims[key].append(self.walk_imgs_right[0])

        self.image = self.walk_imgs_right[0]
        
        # --- AVATAR UI ---
        try:
            raw_img = pygame.image.load("Assets/panda.png").convert_alpha()
            self.avatar_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
            pygame.draw.circle(self.avatar_surf, (255, 255, 255), (30, 30), 30)
            small_p = pygame.transform.scale(raw_img, (50, 50))
            self.avatar_surf.blit(small_p, (5, 5))
        except:
            self.avatar_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
            pygame.draw.circle(self.avatar_surf, (100, 100, 100), (30, 30), 30)

    def take_damage(self, amount):
        """Nhận sát thương từ quái."""
        self.hp -= amount / 5 

    def move(self, keys, obstacles, camera_x):
        """Xử lý di chuyển và va chạm vật cản."""
        current_speed = self.speed * 0.4 if self.is_attacking else self.speed
        self.is_moving = False
        
        # --- DI CHUYỂN THEO TRỤC X ---
        move_x = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_x -= current_speed; self.facing_right = False; self.is_moving = True
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_x += current_speed; self.facing_right = True; self.is_moving = True
            
        self.hitbox.x += move_x
        for obs in obstacles:
            if self.hitbox.colliderect(obs):
                if move_x > 0: self.hitbox.right = obs.left
                if move_x < 0: self.hitbox.left = obs.right

        # --- DI CHUYỂN THEO TRỤC Y ---
        move_y = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_y -= current_speed; self.is_moving = True
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_y += current_speed; self.is_moving = True
            
        self.hitbox.y += move_y
        for obs in obstacles:
            if self.hitbox.colliderect(obs):
                if move_y > 0: self.hitbox.bottom = obs.top
                if move_y < 0: self.hitbox.top = obs.bottom

        # --- KIỂM TRA BIÊN MÀN HÌNH (BOUNDARY CHECK) ---
        # Chặn trên và dưới
        if self.hitbox.top < 0: self.hitbox.top = 0
        if self.hitbox.bottom > SCREEN_HEIGHT: self.hitbox.bottom = SCREEN_HEIGHT
        
        # Chặn bên trái (theo camera_x để không đi ngược ra sau camera quá xa)
        if self.hitbox.left < camera_x: self.hitbox.left = camera_x
        
        # [MỚI] CHẶN BÊN PHẢI (Không cho đi quá 4 tầng sàn)
        # Giới hạn là SCREEN_WIDTH nhân 4
        max_width = SCREEN_WIDTH * 4
        if self.hitbox.right > max_width:
            self.hitbox.right = max_width

        # Cập nhật vị trí hiển thị hình ảnh theo hitbox
        self.rect.midbottom = self.hitbox.midbottom

    def use_skill(self, key, zombies, particles):
        """Kích hoạt các kỹ năng J, K, L."""
        current_time = pygame.time.get_ticks()

        if current_time - self.last_j_time > 3000:
            self.combo_step = 0

        if self.is_attacking: return None 

        skill_name = ""
        mana_cost = 0

        # J - Muda
        if key == pygame.K_j:
            skill_name = "muda"; self.attack_range = 70; self.attack_timer = 12; self.attack_damage = 10
            self.current_j_idx = self.combo_step
            self.combo_step = (self.combo_step + 1) % 3
            self.last_j_time = current_time

        # K - Muda Muda
        elif key == pygame.K_k and self.cooldowns["muda muda"] <= 0:
            if self.mana >= 15:
                skill_name = "muda muda"; self.attack_range = 90; self.attack_timer = 70; self.attack_damage = 4; mana_cost = 15
        
        # L - Hasaki
        elif key == pygame.K_l and self.cooldowns["Hasaki"] <= 0:
            if self.mana >= 40:
                skill_name = "Hasaki"; self.attack_range = 180; self.attack_timer = 40; self.attack_damage = 60; mana_cost = 40
        
        if skill_name != "":
            self.mana -= mana_cost
            self.is_attacking = True
            self.current_skill_name = skill_name
            self.cooldowns[skill_name] = self.max_cooldowns[skill_name]
            self.anim_frame = 0 
            self.has_dealt_damage = False 
            return self.current_skill_name
        return None

    def update_logic(self, zombies, particles, drops):
        """Cập nhật logic cooldown, hút vật phẩm và gây sát thương."""
        for skill in self.cooldowns:
            if self.cooldowns[skill] > 0: self.cooldowns[skill] -= 1

        for d in drops[:]:
            if self.hitbox.colliderect(d.rect):
                if d.type == "hp": self.hp = min(self.max_hp, self.hp + 10)
                elif d.type == "mana": self.mana = min(self.max_mana, self.mana + 15)
                drops.remove(d)

        if self.is_attacking:
            should_hit = False
            if self.current_skill_name == "muda":
                if not self.has_dealt_damage: should_hit = True
            elif self.current_skill_name == "muda muda":
                should_hit = True 
            elif self.current_skill_name == "Hasaki":
                idx_l = (self.anim_frame // 14) % 3
                if idx_l == 2 and not self.has_dealt_damage: should_hit = True

            if should_hit:
                for z in zombies:
                    # [MỚI] CHẶN ZOMBIE KHÔNG ĐI QUÁ 4 TẦNG (BOUNDARY CHECK CHO ZOMBIE)
                    if z.hitbox.right > SCREEN_WIDTH * 4:
                        z.hitbox.right = SCREEN_WIDTH * 4
                        z.rect.midbottom = z.hitbox.midbottom

                    dx = z.rect.centerx - self.rect.centerx
                    dy = z.rect.centery - self.rect.centery
                    dist = math.hypot(dx, dy)

                    if dist < self.attack_range:
                        can_hit = True
                        if self.current_skill_name != "Hasaki":
                            if self.facing_right and dx < -10: can_hit = False 
                            if not self.facing_right and dx > 10: can_hit = False 
                        
                        if can_hit:
                            z.hp -= self.attack_damage
                            if hasattr(z, 'kb_x'):
                                force = 15 if self.current_skill_name == "Hasaki" else 5
                                z.kb_x = force if dx > 0 else -force
                                
                if self.current_skill_name != "muda muda":
                    self.has_dealt_damage = True

            if random.random() < 0.3:
                offset_x = 35 if self.facing_right else -35
                particles.append(Particle(self.rect.centerx + offset_x, self.rect.centery, (255, 255, 100)))
            
            self.attack_timer -= 1
            if self.attack_timer <= 0:
                self.is_attacking = False
                self.current_skill_name = ""

    def draw(self, screen, camera_x):
        """Vẽ nhân vật, Animation và Giao diện UI."""
        self.anim_frame += 1
        current_img = None

        # --- CHỌN HÌNH ẢNH ---
        if self.is_attacking:
            if self.current_skill_name == "muda":
                current_img = self.skill_anims["J"][self.current_j_idx]
            elif self.current_skill_name == "muda muda":
                current_img = self.skill_anims["K"][(self.anim_frame // 7) % 3]
            else: # Hasaki
                current_img = self.skill_anims["L"][(self.anim_frame // 14) % 3]
            if not self.facing_right:
                current_img = pygame.transform.flip(current_img, True, False)
        elif self.is_moving:
            idx = (self.anim_frame // 10) % 2
            current_img = self.walk_imgs_right[idx] if self.facing_right else self.walk_imgs_left[idx]
        else:
            current_img = self.walk_imgs_right[0] if self.facing_right else self.walk_imgs_left[0]

        # Vẽ nhân vật lên màn hình
        img_w, img_h = current_img.get_size()
        draw_x = self.rect.centerx - camera_x - img_w // 2
        draw_y = self.rect.bottom - img_h 
        screen.blit(current_img, (draw_x, draw_y))

        # --- GIAO DIỆN (UI) TÀNG HÌNH (CHỈ HIỆN AVATAR & BAR) ---
        ui_x, ui_y = 20, 20
        
        # 1. Vẽ Avatar (Lơ lửng)
        pygame.draw.circle(screen, (0, 0, 0, 100), (ui_x + 35, ui_y + 35), 33) 
        screen.blit(self.avatar_surf, (ui_x + 5, ui_y + 5))
        pygame.draw.circle(screen, (255, 255, 255), (ui_x + 35, ui_y + 35), 32, 1)
        
        # --- THANH HP CÓ SỐ ---
        bar_x, bar_w = ui_x + 75, 160
        pygame.draw.rect(screen, (20, 20, 20, 180), (bar_x, ui_y + 15, bar_w, 18), border_radius=9)
        hp_fill = (max(0, self.hp) / self.max_hp) * bar_w
        if hp_fill > 0:
            pygame.draw.rect(screen, (46, 204, 113), (bar_x, ui_y + 15, hp_fill, 18), border_radius=9)
        
        hp_txt = self.font_status.render(f"{int(self.hp)} / {int(self.max_hp)}", True, (255, 255, 255))
        screen.blit(hp_txt, hp_txt.get_rect(center=(bar_x + bar_w//2, ui_y + 15 + 9)))
        
        # --- THANH MANA CÓ SỐ ---
        pygame.draw.rect(screen, (20, 20, 20, 180), (bar_x, ui_y + 40, bar_w, 14), border_radius=7)
        mana_fill = (self.mana / self.max_mana) * bar_w
        if mana_fill > 0:
            pygame.draw.rect(screen, (52, 152, 219), (bar_x, ui_y + 40, mana_fill, 14), border_radius=7)
        
        mana_txt = self.font_status.render(f"{int(self.mana)} / {int(self.max_mana)}", True, (255, 255, 255))
        screen.blit(mana_txt, mana_txt.get_rect(center=(bar_x + bar_w//2, ui_y + 40 + 7)))

        # --- GIAO DIỆN SKILLS (Dưới màn hình) ---
        ui_skills = [("muda", "J"), ("muda muda", "K"), ("Hasaki", "L")]
        for i, (skill, label) in enumerate(ui_skills):
            bx, by = 20 + i * 55, SCREEN_HEIGHT - 60
            max_cd = self.max_cooldowns[skill]
            cd_ratio = self.cooldowns[skill] / max_cd if max_cd > 0 else 0
            
            pygame.draw.rect(screen, (40, 40, 40), (bx, by, 45, 45), border_radius=8)
            if cd_ratio > 0:
                pygame.draw.rect(screen, (180, 50, 50), (bx, by + 45 - int(45*cd_ratio), 45, int(45*cd_ratio)), border_radius=8)
            pygame.draw.rect(screen, (255, 255, 255), (bx, by, 45, 45), 2, border_radius=8)
            
            txt_color = (255, 255, 255) if cd_ratio <= 0 else (150, 150, 150)
            txt = self.font.render(label, True, txt_color)
            screen.blit(txt, txt.get_rect(center=(bx+22, by+22)))