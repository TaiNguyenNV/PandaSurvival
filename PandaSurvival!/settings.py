import pygame

# --- CẤU HÌNH MÀN HÌNH ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TOTAL_MAP_WIDTH = SCREEN_WIDTH * 4 

# --- MÀU SẮC ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)      
BLUE = (0, 0, 255)     
YELLOW = (255, 255, 0) 
GREEN = (0, 255, 0)    
PURPLE = (155, 89, 182) 
MANA_BLUE = (52, 152, 219) 

# --- CHỈ SỐ NHÂN VẬT ---
PANDA_SPEED = 6        
PANDA_HP = 100         
PANDA_MAX_MANA = 200    
PANDA_ANIM_SPEED = 0.1  
PANDA_ATTACK_SPEED = 0.2

# --- KẺ THÙ ---
ZOMBIE_SPEED = 2       
ZOMBIE_DAMAGE = 0.15   
ZOMBIE_HP = 100
MAX_WAVES = 15          
START_ZOMBIE_COUNT = 5  
WAVE_INCREMENT = 3      
BOSS_WAVE_INTERVAL = 5  

# --- BOSS ---
BOSS_HP = 500           
BOSS_SPEED = 1.5        
BOSS_SCALE = 2.5        
BOSS_DAMAGE = 0.5      

# --- DROPS & SKILLS ---
DROP_RATE = 0.3         
HP_RECOVER = 10         
MANA_RECOVER = 15       
SKILL_K_COST = 15       
SKILL_L_COST = 40       

# --- [QUAN TRỌNG] HỆ THỐNG VẬT CẢN MANUAL ---
# Chú ý: index cuối (0, 1, 2...) tương ứng với index trong danh sách ảnh nạp vào
MANUAL_OBSTACLES = [
    # Floor 1
    (pygame.Rect(500, 400, 120, 100), 0), # Sẽ dùng ảnh 1.png
    (pygame.Rect(900, 200, 150, 80), 1),  # Sẽ dùng ảnh 2.png
    # Floor 2
    (pygame.Rect(1280 + 400, 500, 100, 100), 2), # Sẽ dùng ảnh 3.png
    # Floor 3
    (pygame.Rect(2560 + 600, 300, 200, 100), 3), # Sẽ dùng ảnh 4.png
    # Floor 4
    (pygame.Rect(3840 + 800, 450, 120, 120), 4)  # Sẽ dùng ảnh 5.png
]

# Giữ biến này để tránh lỗi va chạm ở các file khác nếu có gọi
obstacles = [item[0] for item in MANUAL_OBSTACLES]