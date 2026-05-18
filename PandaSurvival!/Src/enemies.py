import pygame
import math
import random
import heapq
from settings import *

class Zombie:
    def __init__(self, x, y, wave=1):
        # --- THÔNG SỐ CƠ BẢN ---
        self.width, self.height = 35, 45
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.hitbox = pygame.Rect(x, y, self.width, self.height)
        
        # --- CHỈ SỐ THEO WAVE (Tăng dần độ khó) ---
        base_hp = 50
        base_dmg = 5
        self.hp = base_hp + (wave * 10)
        self.max_hp = self.hp
        self.damage = base_dmg + (wave * 2)
        self.speed = ZOMBIE_SPEED
        self.is_boss = False
        
        # --- LOGIC GÂY SÁT THƯƠNG ---
        self.attack_cooldown = 0      # Đếm ngược hồi chiêu của zombie
        self.cooldown_time = 30       # Khoảng 0.5 giây (nếu chạy 60 FPS)
        
        # --- LOGIC AI (Pathfinding & Patrol) ---
        self.grid_size = 40           # Kích thước ô lưới để tính toán đường đi
        self.patrol_target = None     # Mục tiêu khi đi tuần tra
        self.ai_padding = 15          # Khoảng cách an toàn né vật cản
        self.path_timer = 0           # Bộ đếm thời gian cập nhật đường đi
        self.path_refresh_rate = 20   # Tần suất tính toán lại đường đi
        self.current_path = []        # Danh sách các nút trong đường đi hiện tại
        
        # --- LOGIC LỰC ĐẨY (KNOCKBACK) ---
        self.kb_x = 0 
        self.kb_y = 0 
        
        # Load hình ảnh zombie
        try:
            img = pygame.image.load("Assets/zombie.png").convert_alpha()
            self.image = pygame.transform.scale(img, (55, 55))
        except:
            self.image = pygame.Surface((55, 55), pygame.SRCALPHA)
            pygame.draw.circle(self.image, (75, 0, 130), (27, 27), 25)

    def heuristic(self, a, b):
        """Hàm ước lượng khoảng cách (Manhattan) cho thuật toán A* hoặc BFS."""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def get_inflated_obstacles(self, obstacles):
        """Mở rộng kích thước vật cản để zombie không bị kẹt vào mép tường."""
        return [obs.inflate(self.ai_padding, self.ai_padding) for obs in obstacles]

    def find_path_bfs(self, target_node, obstacles):
        """Tìm đường đi đến người chơi bằng thuật toán BFS."""
        start_node = (int(self.rect.centerx // self.grid_size), int(self.rect.centery // self.grid_size))
        if start_node == target_node: return []
        
        queue = [start_node]
        visited = {start_node: None}
        inflated_obs = self.get_inflated_obstacles(obstacles)
        
        search_limit = 400 
        iterations = 0
        while queue and iterations < search_limit:
            iterations += 1
            current = queue.pop(0)
            if current == target_node: break
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                next_node = (current[0] + dx, current[1] + dy)
                if next_node not in visited:
                    node_rect = pygame.Rect(next_node[0]*self.grid_size, next_node[1]*self.grid_size, self.grid_size, self.grid_size)
                    if not any(node_rect.colliderect(obs) for obs in inflated_obs):
                        visited[next_node] = current
                        queue.append(next_node)
        return self.reconstruct_path(visited, target_node)

    def find_patrol_dfs(self, obstacles):
        """Tìm một điểm ngẫu nhiên để đi tuần tra bằng DFS (duyệt sâu)."""
        start_node = (int(self.rect.centerx // self.grid_size), int(self.rect.centery // self.grid_size))
        stack = [start_node]
        visited = {start_node: None}
        inflated_obs = self.get_inflated_obstacles(obstacles)
        for _ in range(10):
            if not stack: break
            current = stack[-1]
            neighbors = [(current[0]+dx, current[1]+dy) for dx, dy in [(0,1),(0,-1),(1,0),(-1,0)]]
            random.shuffle(neighbors)
            found = False
            for next_node in neighbors:
                if next_node not in visited:
                    node_rect = pygame.Rect(next_node[0]*self.grid_size, next_node[1]*self.grid_size, self.grid_size, self.grid_size)
                    if not any(node_rect.colliderect(obs) for obs in inflated_obs):
                        visited[next_node] = current
                        stack.append(next_node)
                        found = True
                        break
            if not found: stack.pop()
        return stack[-1] if stack else start_node

    def reconstruct_path(self, visited, target):
        """Truy hồi lại danh sách các nút từ điểm đích về điểm bắt đầu."""
        path = []
        curr = target
        while curr in visited and visited[curr] is not None:
            path.append(curr)
            curr = visited[curr]
        return path[::-1]

    def update(self, player, obstacles):
        """Cập nhật trạng thái, di chuyển và AI của Zombie."""
        old_x, old_y = self.rect.x, self.rect.y
        dist_to_player = math.hypot(player.hitbox.centerx - self.rect.centerx, player.hitbox.centery - self.rect.centery)
        invisible_walls = self.get_inflated_obstacles(obstacles)

        # --- LOGIC GÂY SÁT THƯƠNG ---
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        
        # Kiểm tra va chạm với người chơi để trừ máu
        if self.hitbox.colliderect(player.hitbox) and self.attack_cooldown <= 0:
            player.take_damage(self.damage)
            self.attack_cooldown = self.cooldown_time

        # 1. Xử lý Knockback (Khi bị trúng đòn)
        if abs(self.kb_x) > 0.5 or abs(self.kb_y) > 0.5:
            self.rect.x += self.kb_x
            self.rect.y += self.kb_y
            self.kb_x *= 0.85
            self.kb_y *= 0.85
        else:
            # 2. Cập nhật mục tiêu AI
            self.path_timer += 1
            if self.path_timer >= self.path_refresh_rate:
                if dist_to_player < 600:
                    target_node = (int(player.hitbox.centerx // self.grid_size), int(player.hitbox.centery // self.grid_size))
                    self.current_path = self.find_path_bfs(target_node, obstacles)
                else:
                    if not self.patrol_target or random.random() < 0.02:
                        self.patrol_target = self.find_patrol_dfs(obstacles)
                    self.current_path = [self.patrol_target]
                self.path_timer = 0

            # 3. Di chuyển theo danh sách đường đi
            if self.current_path:
                tx = self.current_path[0][0] * self.grid_size + self.grid_size // 2
                ty = self.current_path[0][1] * self.grid_size + self.grid_size // 2
                dx, dy = tx - self.rect.centerx, ty - self.rect.centery
                dist = math.hypot(dx, dy)
                if dist < 8:
                    self.current_path.pop(0)
                elif dist > 0:
                    self.rect.x += (dx/dist) * self.speed
                    self.rect.y += (dy/dist) * self.speed

        # --- KIỂM TRA VA CHẠM VẬT CẢN (OBSTACLES) ---
        if any(self.rect.colliderect(w) for w in invisible_walls):
            self.rect.x, self.rect.y = old_x, old_y

        # --- GIỚI HẠN BIÊN MÀN HÌNH (4 TẦNG) ---
        if self.rect.left < 0: self.rect.left = 0                               # Chặn trái
        if self.rect.top < 0: self.rect.top = 0                                 # Chặn trên
        if self.rect.bottom > SCREEN_HEIGHT: self.rect.bottom = SCREEN_HEIGHT   # Chặn dưới
        
        # [MỚI] CHẶN BIÊN PHẢI (Không cho zombie thoát khỏi map hầm 4 tầng)
        max_map_width = SCREEN_WIDTH * 4
        if self.rect.right > max_map_width:
            self.rect.right = max_map_width

        self.hitbox.center = self.rect.center

    def draw(self, screen, camera_x):
        """Vẽ Zombie và thanh máu lên màn hình."""
        screen_x = self.rect.x - camera_x
        # Chỉ vẽ nếu zombie nằm trong phạm vi màn hình nhìn thấy
        if -100 < screen_x < SCREEN_WIDTH + 100:
            screen.blit(self.image, (screen_x - 10, self.rect.y - 5))
            if self.hp < self.max_hp:
                # Vẽ nền thanh máu (đỏ sẫm)
                pygame.draw.rect(screen, (100, 0, 0), (screen_x, self.rect.y - 10, 40, 4))
                # Vẽ lượng máu còn lại (xanh lá)
                pygame.draw.rect(screen, (0, 255, 0), (screen_x, self.rect.y - 10, (max(0, self.hp)/self.max_hp)*40, 4))

class Boss(Zombie):
    def __init__(self, x, y, wave, boss_level=1):
        super().__init__(x, y, wave)
        self.is_boss = True
        zombie_hp = 150 + (wave * 10)
        zombie_dmg = 15 + (wave * 2)
        
        # Thiết lập chỉ số khủng cho Boss theo cấp độ
        if boss_level == 1:
            self.hp = zombie_hp * 15
            self.damage = zombie_dmg * 5
        elif boss_level == 2:
            self.hp = zombie_hp * 30
            self.damage = zombie_dmg * 8
        else:
            self.hp = zombie_hp * 60
            self.damage = zombie_dmg * 12
            
        self.max_hp = self.hp
        self.speed = BOSS_SPEED * 1.2
        self.ai_padding = 40 
        self.path_refresh_rate = 10 
        self.cooldown_time = 30 # Boss 0.5s hồi chiêu
        
        try:
            img = pygame.image.load("Assets/zombie.png").convert_alpha()
            self.image = pygame.transform.scale(img, (160, 160))
        except:
            self.image = pygame.Surface((160, 160), pygame.SRCALPHA)
            pygame.draw.circle(self.image, (255, 0, 0), (80, 80), 75)
            
        self.rect = pygame.Rect(x, y, 120, 130)
        self.hitbox = self.rect.copy()

    def find_path_astar(self, target_rect, obstacles):
        """Tìm đường đi cho Boss bằng thuật toán A* (tối ưu hơn BFS)."""
        start = (int(self.rect.centerx // self.grid_size), int(self.rect.centery // self.grid_size))
        goal = (int(target_rect.centerx // self.grid_size), int(target_rect.centery // self.grid_size))
        pq = [(0, start)]; came_from = {start: None}; cost_so_far = {start: 0}
        inflated_obs = self.get_inflated_obstacles(obstacles)
        while pq:
            _, current = heapq.heappop(pq)
            if current == goal: break
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                next_node = (current[0] + dx, current[1] + dy)
                new_cost = cost_so_far[current] + 1
                node_rect = pygame.Rect(next_node[0]*self.grid_size, next_node[1]*self.grid_size, self.grid_size, self.grid_size)
                if not any(node_rect.colliderect(obs) for obs in inflated_obs):
                    if next_node not in cost_so_far or new_cost < cost_so_far[next_node]:
                        cost_so_far[next_node] = new_cost
                        priority = new_cost + self.heuristic(goal, next_node)
                        heapq.heappush(pq, (priority, next_node)); came_from[next_node] = current
        return self.reconstruct_path(came_from, goal)

    def update(self, player, obstacles):
        """Cập nhật logic thông minh cho Boss."""
        dist_to_player = math.hypot(player.hitbox.centerx - self.rect.centerx, player.hitbox.centery - self.rect.centery)
        
        # Sát thương Boss khi chạm
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        if self.hitbox.colliderect(player.hitbox) and self.attack_cooldown <= 0:
            player.take_damage(self.damage)
            self.attack_cooldown = self.cooldown_time

        old_x, old_y = self.rect.x, self.rect.y
        # Nếu ở gần, Boss sẽ lao thẳng vào người chơi
        if dist_to_player < 300:
            dx, dy = player.hitbox.centerx - self.rect.centerx, player.hitbox.centery - self.rect.centery
            dist = math.hypot(dx, dy)
            if dist > 2:
                self.rect.x += (dx/dist) * self.speed
                self.rect.y += (dy/dist) * self.speed
        else:
            # Nếu ở xa, Boss dùng thuật toán A* để tìm đường tối ưu nhất
            self.path_timer += 1
            if self.path_timer >= self.path_refresh_rate:
                self.current_path = self.find_path_astar(player.hitbox, obstacles)
                self.path_timer = 0
            super().update(player, obstacles)

        # Kiểm tra vật cản
        inv_walls = self.get_inflated_obstacles(obstacles)
        if any(self.rect.colliderect(w) for w in inv_walls):
            self.rect.x, self.rect.y = old_x, old_y

        # [MỚI] Chặn biên 4 tầng cho Boss đồng bộ với Zombie
        if self.rect.left < 0: self.rect.left = 0
        if self.rect.top < 0: self.rect.top = 0
        if self.rect.bottom > SCREEN_HEIGHT: self.rect.bottom = SCREEN_HEIGHT
        
        max_map_width = SCREEN_WIDTH * 4
        if self.rect.right > max_map_width:
            self.rect.right = max_map_width

        self.hitbox.center = self.rect.center

    def draw(self, screen, camera_x):
        # Vẽ Boss bằng phương thức của lớp cha (Zombie)
        super().draw(screen, camera_x)