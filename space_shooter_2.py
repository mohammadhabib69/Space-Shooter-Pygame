import os
import random
import sys
import warnings

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame


WIDTH = 600
HEIGHT = 800
FPS = 60

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (220, 40, 40)
FLASH_RED = (150, 0, 0)

SPAWN_ENEMY_EVENT = pygame.USEREVENT + 1

BITMAP_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
}


class BitmapFont:
    """Small fallback text renderer for Pygame installs without pygame.font."""

    def __init__(self, size):
        self.scale = max(1, size // 8)
        self.spacing = self.scale

    def render(self, text, color):
        text = text.upper()
        char_width = 5 * self.scale
        char_height = 7 * self.scale
        space_width = 3 * self.scale
        width = 0

        for char in text:
            width += space_width if char == " " else char_width
            width += self.spacing

        width = max(1, width - self.spacing)
        surface = pygame.Surface((width, char_height), pygame.SRCALPHA)
        x = 0

        for char in text:
            if char == " ":
                x += space_width + self.spacing
                continue

            pattern = BITMAP_FONT.get(char, BITMAP_FONT["?"])
            for row, line in enumerate(pattern):
                for column, pixel in enumerate(line):
                    if pixel == "1":
                        rect = (
                            x + column * self.scale,
                            row * self.scale,
                            self.scale,
                            self.scale,
                        )
                        pygame.draw.rect(surface, color, rect)
            x += char_width + self.spacing

        return surface


class TextFont:
    """Wrapper around pygame.font with a drawing-only fallback."""

    _pygame_font_works = None

    def __init__(self, size):
        self.font = self._load_font(size)

    @classmethod
    def _load_font(cls, size):
        if cls._pygame_font_works is False:
            return BitmapFont(size)

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                if not pygame.font.get_init():
                    pygame.font.init()
                font = pygame.font.Font(None, size)
            cls._pygame_font_works = True
            return font
        except Exception:
            cls._pygame_font_works = False
            return BitmapFont(size)

    def render(self, text, color):
        if isinstance(self.font, BitmapFont):
            return self.font.render(text, color)
        return self.font.render(text, True, color)


class Player:
    """Player ship controlled with left and right arrow keys."""

    def __init__(self):
        self.width = 42
        self.height = 52
        self.speed = 7
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.rect.centerx = WIDTH // 2
        self.rect.bottom = HEIGHT - 30
        self.lives = 3
        self.last_shot_time = -300
        self.shoot_cooldown = 300

    def reset(self):
        self.rect.centerx = WIDTH // 2
        self.rect.bottom = HEIGHT - 30
        self.lives = 3
        self.last_shot_time = -300

    def update(self, keys):
        if keys[pygame.K_LEFT]:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT]:
            self.rect.x += self.speed

        # Keep the ship fully inside the game window.
        self.rect.left = max(self.rect.left, 0)
        self.rect.right = min(self.rect.right, WIDTH)

    def can_shoot(self, current_time):
        return current_time - self.last_shot_time >= self.shoot_cooldown

    def shoot(self, current_time):
        if not self.can_shoot(current_time):
            return None

        self.last_shot_time = current_time
        return Bullet(self.rect.centerx, self.rect.top)

    def draw(self, screen):
        points = [
            (self.rect.centerx, self.rect.top),
            (self.rect.left, self.rect.bottom),
            (self.rect.right, self.rect.bottom),
        ]
        pygame.draw.polygon(screen, WHITE, points)


class Bullet:
    """Fast projectile fired upward from the player ship."""

    def __init__(self, x, y):
        self.speed = 12
        self.rect = pygame.Rect(0, 0, 5, 14)
        self.rect.centerx = x
        self.rect.bottom = y

    def update(self):
        self.rect.y -= self.speed

    def is_off_screen(self):
        return self.rect.bottom < 0

    def draw(self, screen):
        pygame.draw.rect(screen, WHITE, self.rect)


class Enemy:
    """Enemy UFO that falls straight down from the top of the screen."""

    def __init__(self, speed):
        self.width = 48
        self.height = 30
        x = random.randint(0, WIDTH - self.width)
        self.y_position = float(-self.height)
        self.rect = pygame.Rect(x, int(self.y_position), self.width, self.height)
        self.speed = speed

    def update(self):
        self.y_position += self.speed
        self.rect.y = int(self.y_position)

    def has_reached_bottom(self):
        return self.rect.bottom >= HEIGHT

    def draw(self, screen):
        cx = self.rect.centerx
        y = self.rect.y
        points = [
            (self.rect.left + 8, y + 20),
            (self.rect.left + 18, y + 7),
            (cx, y + 2),
            (self.rect.right - 18, y + 7),
            (self.rect.right - 8, y + 20),
            (self.rect.right - 16, y + 28),
            (self.rect.left + 16, y + 28),
        ]
        pygame.draw.polygon(screen, RED, points)


class Game:
    """Main Space Shooter game state and loop."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Space Shooter")
        self.clock = pygame.time.Clock()
        self.font = TextFont(36)
        self.small_font = TextFont(28)
        self.big_font = TextFont(72)
        self.running = True
        self.player = Player()
        self.reset()

    def reset(self):
        # Reset all gameplay state for a new run.
        self.player.reset()
        self.bullets = []
        self.enemies = []
        self.score = 0
        self.enemy_speed = 3.0
        self.spawn_interval = 1000
        self.difficulty_level = 1
        self.game_over = False
        self.flash_until = 0
        self.start_time = pygame.time.get_ticks()
        self.next_difficulty_time = self.start_time + 30000
        self.stars = [
            (random.randint(0, WIDTH - 1), random.randint(0, HEIGHT - 1))
            for _ in range(100)
        ]
        pygame.time.set_timer(SPAWN_ENEMY_EVENT, self.spawn_interval)

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.handle_events()

            if not self.game_over:
                self.update()

            self.draw()

        pygame.quit()
        sys.exit()

    def handle_events(self):
        current_time = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == SPAWN_ENEMY_EVENT and not self.game_over:
                self.enemies.append(Enemy(self.enemy_speed))
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and not self.game_over:
                    bullet = self.player.shoot(current_time)
                    if bullet:
                        self.bullets.append(bullet)
                elif event.key == pygame.K_r and self.game_over:
                    self.reset()

    def update(self):
        keys = pygame.key.get_pressed()
        self.player.update(keys)

        # Move projectiles and remove those that leave the top of the screen.
        for bullet in self.bullets[:]:
            bullet.update()
            if bullet.is_off_screen():
                self.bullets.remove(bullet)

        # Move enemies, punish missed enemies, and remove those that pass by.
        for enemy in self.enemies[:]:
            enemy.update()
            if enemy.has_reached_bottom():
                self.enemies.remove(enemy)
                self.lose_life()

        self.check_collisions()
        self.update_difficulty()

    def check_collisions(self):
        # Bullet-enemy collisions add score and destroy both objects.
        for bullet in self.bullets[:]:
            hit_enemy = None
            for enemy in self.enemies:
                if bullet.rect.colliderect(enemy.rect):
                    hit_enemy = enemy
                    break

            if hit_enemy:
                self.bullets.remove(bullet)
                self.enemies.remove(hit_enemy)
                self.score += 10

        # Direct enemy-player collisions cost a life and trigger a red flash.
        for enemy in self.enemies[:]:
            if enemy.rect.colliderect(self.player.rect):
                self.enemies.remove(enemy)
                self.lose_life()

    def lose_life(self):
        if self.game_over:
            return

        self.player.lives -= 1
        self.flash_until = pygame.time.get_ticks() + 200
        if self.player.lives <= 0:
            self.player.lives = 0
            self.game_over = True
            pygame.time.set_timer(SPAWN_ENEMY_EVENT, 0)

    def update_difficulty(self):
        current_time = pygame.time.get_ticks()

        if current_time >= self.next_difficulty_time:
            self.difficulty_level += 1
            self.enemy_speed *= 1.1
            self.spawn_interval = max(400, self.spawn_interval - 100)
            self.next_difficulty_time += 30000
            pygame.time.set_timer(SPAWN_ENEMY_EVENT, self.spawn_interval)

    def draw_starfield(self):
        for x, y in self.stars:
            pygame.draw.circle(self.screen, WHITE, (x, y), 1)

    def draw_lives(self):
        # Small ship icons in the top-left corner represent remaining lives.
        for i in range(self.player.lives):
            x = 18 + i * 26
            y = 20
            points = [(x, y), (x - 8, y + 18), (x + 8, y + 18)]
            pygame.draw.polygon(self.screen, WHITE, points)

    def draw_text(self, text, font, color, center=None, topright=None, topleft=None):
        surface = font.render(text, color)
        rect = surface.get_rect()

        if center:
            rect.center = center
        elif topright:
            rect.topright = topright
        elif topleft:
            rect.topleft = topleft

        self.screen.blit(surface, rect)

    def draw_game_over(self):
        self.draw_text("GAME OVER", self.big_font, WHITE, center=(WIDTH // 2, HEIGHT // 2 - 50))
        self.draw_text(
            f"FINAL SCORE: {self.score}",
            self.font,
            WHITE,
            center=(WIDTH // 2, HEIGHT // 2 + 10),
        )
        self.draw_text(
            "PRESS R TO RESTART",
            self.small_font,
            WHITE,
            center=(WIDTH // 2, HEIGHT // 2 + 55),
        )

    def draw(self):
        self.screen.fill(BLACK)
        self.draw_starfield()

        for bullet in self.bullets:
            bullet.draw(self.screen)
        for enemy in self.enemies:
            enemy.draw(self.screen)

        self.player.draw(self.screen)
        self.draw_lives()
        self.draw_text(f"SCORE: {self.score}", self.font, WHITE, topright=(WIDTH - 15, 12))
        self.draw_text(
            f"LEVEL: {self.difficulty_level}",
            self.small_font,
            WHITE,
            topleft=(15, 48),
        )

        if pygame.time.get_ticks() < self.flash_until:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((*FLASH_RED, 95))
            self.screen.blit(flash, (0, 0))

        if self.game_over:
            self.draw_game_over()

        pygame.display.flip()


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
