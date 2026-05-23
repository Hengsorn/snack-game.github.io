import pygame
import random
import os

# --- GLOBAL CONSTANTS ---
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE

# UI Space Buffer (leaves room at the top for stats)
UI_HEIGHT = 40
GAME_TOP_BOUNDARY = UI_HEIGHT // GRID_SIZE

# Color Palette (Cozy Modern Theme)
COLOR_BG = (22, 21, 32)         # Deep slate/dark background
COLOR_GRID = (32, 31, 45)       # Subtle grid lines
COLOR_SNAKE_HEAD = (52, 211, 153) # Fresh emerald green
COLOR_SNAKE_BODY = (16, 185, 129) # Muted emerald green
COLOR_FOOD = (244, 114, 182)    # Pastel Pink
COLOR_OBSTACLE = (239, 68, 68)   # Crimson Red
COLOR_TEXT = (241, 245, 249)     # Soft white

# Power-up Colors & Properties
POWERUP_PROPERTIES = {
    "SLOW": {"color": (56, 189, 248), "name": "Time Slow"},     # Sky Blue
    "DOUBLE": {"color": (251, 191, 36), "name": "Double Score"}, # Amber Gold
    "SHIELD": {"color": (168, 85, 247), "name": "Shield"}        # Amethyst Purple
}

class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        # Start in the middle of the screen moving right
        self.body = [
            [GRID_WIDTH // 2, GRID_HEIGHT // 2],
            [GRID_WIDTH // 2 - 1, GRID_HEIGHT // 2],
            [GRID_WIDTH // 2 - 2, GRID_HEIGHT // 2]
        ]
        self.direction = [1, 0] # Moving Right
        self.next_direction = [1, 0]
        self.grow_pending = False

    def handle_input(self, event):
        """Processes movement inputs via WASD or Arrow Keys, preventing 180-degree self-collisions."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w) and self.direction != [0, 1]:
                self.next_direction = [0, -1]
            elif event.key in (pygame.K_DOWN, pygame.K_s) and self.direction != [0, -1]:
                self.next_direction = [0, 1]
            elif event.key in (pygame.K_LEFT, pygame.K_a) and self.direction != [1, 0]:
                self.next_direction = [-1, 0]
            elif event.key in (pygame.K_RIGHT, pygame.K_d) and self.direction != [-1, 0]:
                self.next_direction = [1, 0]

    def update(self):
        """Updates snake positioning coordinates along the grid layout matrix."""
        self.direction = self.next_direction
        
        # Calculate new head position
        new_head = [
            self.body[0][0] + self.direction[0],
            self.body[0][1] + self.direction[1]
        ]
        
        self.body.insert(0, new_head)
        
        if not self.grow_pending:
            self.body.pop() # Remove tail unless growing
        else:
            self.grow_pending = False

    def grow(self):
        self.grow_pending = True

    def check_collision(self, obstacles):
        """Returns True if the snake encounters self-harm, walls, or architectural obstacles."""
        head = self.body[0]
        
        # Wall Collisions ( accounting for top UI offset panel )
        if head[0] < 0 or head[0] >= GRID_WIDTH or head[1] < GAME_TOP_BOUNDARY or head[1] >= GRID_HEIGHT:
            return True
            
        # Self Collisions
        if head in self.body[1:]:
            return True
            
        # Obstacle Collisions
        if head in obstacles:
            return True
            
        return False

    def draw(self, surface, has_shield):
        """Renders the snake segments. Color shifts to shield theme if active."""
        for index, segment in enumerate(self.body):
            rect = pygame.Rect(segment[0] * GRID_SIZE, segment[1] * GRID_SIZE, GRID_SIZE - 1, GRID_SIZE - 1)
            
            if index == 0:
                color = POWERUP_PROPERTIES["SHIELD"]["color"] if has_shield else COLOR_SNAKE_HEAD
                pygame.draw.rect(surface, color, rect, border_radius=4)
            else:
                pygame.draw.rect(surface, COLOR_SNAKE_BODY, rect, border_radius=2)


class Food:
    def __init__(self):
        self.position = [0, 0]
        
    def randomize_position(self, forbidden_positions):
        """Spawns food outside of walls, snake body, and active static obstacles."""
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(GAME_TOP_BOUNDARY, GRID_HEIGHT - 1)
            if [x, y] not in forbidden_positions:
                self.position = [x, y]
                break

    def draw(self, surface):
        rect = pygame.Rect(self.position[0] * GRID_SIZE, self.position[1] * GRID_SIZE, GRID_SIZE - 1, GRID_SIZE - 1)
        pygame.draw.rect(surface, COLOR_FOOD, rect, border_radius=8) # Circular presentation


class Obstacle:
    def __init__(self):
        self.positions = []

    def clear(self):
        self.positions.clear()

    def add_obstacle(self, forbidden_positions):
        """Spawns a new static danger block across the arena workspace grid."""
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(GAME_TOP_BOUNDARY, GRID_HEIGHT - 1)
            if [x, y] not in forbidden_positions:
                self.positions.append([x, y])
                break

    def draw(self, surface):
        for pos in self.positions:
            rect = pygame.Rect(pos[0] * GRID_SIZE, pos[1] * GRID_SIZE, GRID_SIZE - 1, GRID_SIZE - 1)
            pygame.draw.rect(surface, COLOR_OBSTACLE, rect, border_radius=3)


class PowerUp:
    def __init__(self):
        self.position = None
        self.type = None # "SLOW", "DOUBLE", or "SHIELD"
        self.spawn_time = 0
        self.lifetime = 8000 # Despawn item if not gathered within 8 seconds

    def try_spawn(self, forbidden_positions):
        """Randomly triggers power-up generation frames (20% conversion chance)."""
        if self.position is not None:
            return # One active drop max

        if random.random() < 0.2:
            self.type = random.choice(list(POWERUP_PROPERTIES.keys()))
            while True:
                x = random.randint(0, GRID_WIDTH - 1)
                y = random.randint(GAME_TOP_BOUNDARY, GRID_HEIGHT - 1)
                if [x, y] not in forbidden_positions:
                    self.position = [x, y]
                    self.spawn_time = pygame.time.get_ticks()
                    break

    def update(self):
        """Despawn check tracker module logic rules."""
        if self.position and pygame.time.get_ticks() - self.spawn_time > self.lifetime:
            self.clear()

    def clear(self):
        self.position = None
        self.type = None

    def draw(self, surface):
        if self.position:
            rect = pygame.Rect(self.position[0] * GRID_SIZE, self.position[1] * GRID_SIZE, GRID_SIZE - 1, GRID_SIZE - 1)
            color = POWERUP_PROPERTIES[self.type]["color"]
            pygame.draw.rect(surface, color, rect, border_radius=4)


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake Evolution")
        self.clock = pygame.time.get_ticks()
        self.system_clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("quicksand", 24, bold=True)
        self.large_font = pygame.font.SysFont("comfortaa", 48, bold=True)
        
        # Instantiate System Entities
        self.snake = Snake()
        self.food = Food()
        self.obstacles = Obstacle()
        self.powerup = PowerUp()
        
        self.highscore_file = "highscore.txt"
        self.high_score = self.load_high_score()
        
        self.reset_game()

    def reset_game(self):
        self.snake.reset()
        self.obstacles.clear()
        self.powerup.clear()
        
        # Initial compilation trackers
        forbidden = list(self.snake.body)
        self.food.randomize_position(forbidden)
        
        self.score = 0
        self.base_speed = 7
        self.max_speed = 22
        self.game_over = False

        # Active Power-up State Matrices
        self.active_effects = {
            "SLOW": {"end_time": 0, "active": False},
            "DOUBLE": {"uses_left": 0, "active": False},
            "SHIELD": {"active": False}
        }

    def load_high_score(self):
        if os.path.exists(self.highscore_file):
            try:
                with open(self.highscore_file, "r") as f:
                    return int(f.read().strip())
            except ValueError:
                return 0
        return 0

    def save_high_score(self):
        if self.score > self.high_score:
            self.high_score = self.score
            with open(self.highscore_file, "w") as f:
                f.write(str(self.high_score))

    def process_game_logic(self):
        """Core frame runtime orchestration rules."""
        current_time = pygame.time.get_ticks()

        # Update active timing modifiers (Time Slow expiration tracker)
        if self.active_effects["SLOW"]["active"] and current_time > self.active_effects["SLOW"]["end_time"]:
            self.active_effects["SLOW"]["active"] = False

        # Periodic check for clearing uncollected items
        self.powerup.update()

        # Update position coordinates
        self.snake.update()

        # Evaluate Collisions Matrix
        if self.snake.check_collision(self.obstacles.positions):
            if self.active_effects["SHIELD"]["active"]:
                self.active_effects["SHIELD"]["active"] = False # Shield absorbs the hit
                # Reposition head back slightly to avoid instant re-trigger
                self.snake.body[0] = [
                    self.snake.body[0][0] - self.snake.direction[0],
                    self.snake.body[0][1] - self.snake.direction[1]
                ]
            else:
                self.game_over = True
                self.save_high_score()
                return

        # Check Food Consumption Mechanics
        if self.snake.body[0] == self.food.position:
            # Score allocation logic tracking double score multipliers
            points_gained = 1
            if self.active_effects["DOUBLE"]["active"]:
                points_gained = 2
                self.active_effects["DOUBLE"]["uses_left"] -= 1
                if self.active_effects["DOUBLE"]["uses_left"] <= 0:
                    self.active_effects["DOUBLE"]["active"] = False
            
            self.score += points_gained
            self.snake.grow()
            
            # Recalculate game speed mechanics thresholds
            self.base_speed = 7 + (self.score // 5)
            
            # Procedural Danger Hazard Spawn Gates
            if self.score >= 10:
                forbidden = list(self.snake.body) + [self.food.position] + self.obstacles.positions
                if self.powerup.position: forbidden.append(self.powerup.position)
                self.obstacles.add_obstacle(forbidden)

            # Relocate target food source position assets safely
            forbidden = list(self.snake.body) + self.obstacles.positions
            if self.powerup.position: forbidden.append(self.powerup.position)
            self.food.randomize_position(forbidden)
            
            # Evaluate random roll generation for map powerups drops
            self.powerup.try_spawn(forbidden + [self.food.position])

        # Check Powerup Consumption Mechanics
        if self.powerup.position and self.snake.body[0] == self.powerup.position:
            ptype = self.powerup.type
            if ptype == "SLOW":
                self.active_effects["SLOW"]["active"] = True
                self.active_effects["SLOW"]["end_time"] = current_time + 5000 # 5 Second Window
            elif ptype == "DOUBLE":
                self.active_effects["DOUBLE"]["active"] = True
                self.active_effects["DOUBLE"]["uses_left"] = 5
            elif ptype == "SHIELD":
                self.active_effects["SHIELD"]["active"] = True
                
            self.powerup.clear()

    def get_calculated_speed(self):
        """Returns adaptive ticker updates accounting for active speed modifiers."""
        if self.active_effects["SLOW"]["active"]:
            return max(3, self.base_speed // 2)
        return min(self.base_speed, self.max_speed)

    def draw_grid_background(self):
        """Renders custom grid matrix backdrop overlay templates."""
        self.screen.fill(COLOR_BG)
        for x in range(0, WINDOW_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, COLOR_GRID, (x, UI_HEIGHT), (x, WINDOW_HEIGHT))
        for y in range(UI_HEIGHT, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, COLOR_GRID, (0, y), (WINDOW_WIDTH, y))

    def draw_heads_up_display(self):
        """Renders operational dashboard metadata across top panel zones."""
        # Top Header Strip Backdrop
        pygame.draw.rect(self.screen, (15, 14, 23), pygame.Rect(0, 0, WINDOW_WIDTH, UI_HEIGHT))
        pygame.draw.line(self.screen, COLOR_GRID, (0, UI_HEIGHT), (WINDOW_WIDTH, UI_HEIGHT), 2)

        # Draw Scoring Values Text Elements
        score_txt = self.font.render(f"Score: {self.score}", True, COLOR_TEXT)
        high_txt = self.font.render(f"High Score: {max(self.high_score, self.score)}", True, COLOR_TEXT)
        self.screen.blit(score_txt, (20, 8))
        self.screen.blit(high_txt, (200, 8))

        # Dynamic Powerup Notifications Rendering
        status_x = 440
        for ptype, data in self.active_effects.items():
            if data["active"]:
                info = POWERUP_PROPERTIES[ptype]
                label_text = info["name"]
                if ptype == "DOUBLE":
                    label_text += f" ({data['uses_left']})"
                elif ptype == "SLOW":
                    rem = max(0, (data["end_time"] - pygame.time.get_ticks()) // 1000)
                    label_text += f" ({rem}s)"
                
                badge_txt = self.font.render(label_text, True, info["color"])
                self.screen.blit(badge_txt, (status_x, 8))
                status_x += 160

    def draw_game_over_panel(self):
        """Blits an aesthetic overlay card framework detailing reset configurations."""
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 15, 220)) # Translucent dark overlay matrix
        self.screen.blit(overlay, (0, 0))

        go_txt = self.large_font.render("GAME OVER", True, COLOR_OBSTACLE)
        sub_txt = self.font.render("Press  [ R ]  to Evolve Again   or   [ ESC ]  to Fleet", True, COLOR_TEXT)
        final_score_txt = self.font.render(f"Final Score: {self.score}", True, POWERUP_PROPERTIES["DOUBLE"]["color"])

        self.screen.blit(go_txt, (WINDOW_WIDTH // 2 - go_txt.get_width() // 2, WINDOW_HEIGHT // 2 - 80))
        self.screen.blit(final_score_txt, (WINDOW_WIDTH // 2 - final_score_txt.get_width() // 2, WINDOW_HEIGHT // 2 - 10))
        self.screen.blit(sub_txt, (WINDOW_WIDTH // 2 - sub_txt.get_width() // 2, WINDOW_HEIGHT // 2 + 50))

    def run(self):
        """Main operational runtime application tracking pipeline sequence loops."""
        running = True
        while running:
            # 1. Event Input Processing
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r and self.game_over:
                        self.reset_game()
                
                if not self.game_over:
                    self.snake.handle_input(event)

            # 2. Physics / Logic Iteration Passes
            if not self.game_over:
                self.process_game_logic()

            # 3. Graphic Frame Buffering Pipeline
            self.draw_grid_background()
            self.food.draw(self.screen)
            self.powerup.draw(self.screen)
            self.obstacles.draw(self.screen)
            self.snake.draw(self.screen, self.active_effects["SHIELD"]["active"])
            self.draw_heads_up_display()

            if self.game_over:
                self.draw_game_over_panel()

            pygame.display.flip()
            
            # Enforce variable frame pacing locks
            self.system_clock.tick(self.get_calculated_speed())

        pygame.quit()

if __name__ == "__main__":
    game_instance = Game()
    game_instance.run()