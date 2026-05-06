import random
import pygame


class Player:
    def __init__(self, x, y):
        self.width = 40
        self.height = 30
        self.speed = 6
        self.rect = pygame.Rect(x - self.width // 2, y - self.height // 2, self.width, self.height)
        self.lives = 3
        self.shoot_cooldown_ms = 300
        self.last_shot_time = -self.shoot_cooldown_ms

    def move(self, direction, screen_width):
        self.rect.x += direction * self.speed
        self.rect.x = max(0, min(self.rect.x, screen_width - self.rect.width))

    def draw(self, surface, color):
        tip = (self.rect.centerx, self.rect.top)
        left = (self.rect.left, self.rect.bottom)
        right = (self.rect.right, self.rect.bottom)
        pygame.draw.polygon(surface, color, [tip, left, right])

    def try_shoot(self, current_time):
        if current_time - self.last_shot_time >= self.shoot_cooldown_ms:
            self.last_shot_time = current_time
            return Bullet(self.rect.centerx, self.rect.top)
        return None


class Bullet:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x - 2, y - 10, 4, 10)
        self.speed = 10

    def update(self):
        self.rect.y -= self.speed

    def draw(self, surface, color):
        pygame.draw.rect(surface, color, self.rect)


class Enemy:
    def __init__(self, x, speed):
        self.rect = pygame.Rect(x, -30, 40, 25)
        self.speed = speed

    def update(self):
        self.rect.y += self.speed

    def draw(self, surface, color):
        pygame.draw.rect(surface, color, self.rect)


class Game:
    WIDTH = 600
    HEIGHT = 800
    FPS = 60

    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    RED = (255, 60, 60)

    ENEMY_SPAWN_EVENT = pygame.USEREVENT + 1

    # Minimal bitmap font so the game works even when pygame.font is unavailable.
    PIXEL_FONT = {
        " ": ["000", "000", "000", "000", "000"],
        "0": ["111", "101", "101", "101", "111"],
        "1": ["010", "110", "010", "010", "111"],
        "2": ["111", "001", "111", "100", "111"],
        "3": ["111", "001", "111", "001", "111"],
        "4": ["101", "101", "111", "001", "001"],
        "5": ["111", "100", "111", "001", "111"],
        "6": ["111", "100", "111", "101", "111"],
        "7": ["111", "001", "001", "001", "001"],
        "8": ["111", "101", "111", "101", "111"],
        "9": ["111", "101", "111", "001", "111"],
        "A": ["010", "101", "111", "101", "101"],
        "C": ["111", "100", "100", "100", "111"],
        "D": ["110", "101", "101", "101", "110"],
        "E": ["111", "100", "111", "100", "111"],
        "F": ["111", "100", "111", "100", "100"],
        "G": ["111", "100", "101", "101", "111"],
        "I": ["111", "010", "010", "010", "111"],
        "L": ["100", "100", "100", "100", "111"],
        "M": ["101", "111", "111", "101", "101"],
        "N": ["101", "111", "111", "111", "101"],
        "O": ["111", "101", "101", "101", "111"],
        "P": ["111", "101", "111", "100", "100"],
        "R": ["111", "101", "111", "110", "101"],
        "S": ["111", "100", "111", "001", "111"],
        "T": ["111", "010", "010", "010", "010"],
        "V": ["101", "101", "101", "101", "010"],
        "Y": ["101", "101", "010", "010", "010"],
    }

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Space Shooter")
        self.clock = pygame.time.Clock()

        # Static starfield background (100 white dots).
        self.stars = [
            (
                random.randint(0, self.WIDTH - 1),
                random.randint(0, self.HEIGHT - 1),
                random.randint(1, 2),
            )
            for _ in range(100)
        ]

        # Surface used for 200ms red flash when the player takes damage.
        self.flash_surface = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        self.flash_surface.fill((255, 0, 0, 90))

        self.running = True
        self.reset_game()

    def _measure_text_width(self, text, scale):
        width = 0
        for char in text.upper():
            pattern = self.PIXEL_FONT.get(char, self.PIXEL_FONT[" "])
            width += (len(pattern[0]) + 1) * scale
        return max(0, width - scale)

    def _draw_text(self, text, x, y, scale=3, color=None):
        color = self.WHITE if color is None else color
        cursor_x = x
        for char in text.upper():
            pattern = self.PIXEL_FONT.get(char, self.PIXEL_FONT[" "])
            for row_index, row in enumerate(pattern):
                for col_index, pixel in enumerate(row):
                    if pixel == "1":
                        pygame.draw.rect(
                            self.screen,
                            color,
                            (
                                cursor_x + col_index * scale,
                                y + row_index * scale,
                                scale,
                                scale,
                            ),
                        )
            cursor_x += (len(pattern[0]) + 1) * scale

    def reset_game(self):
        # Reset all gameplay state so restart feels like a fresh run.
        self.player = Player(self.WIDTH // 2, self.HEIGHT - 50)
        self.bullets = []
        self.enemies = []
        self.score = 0

        self.enemy_speed = 2.5
        self.spawn_interval_ms = 1000
        self.difficulty_level = 1

        self.flash_end_time = 0
        self.game_over = False

        self.survival_start_time = pygame.time.get_ticks()
        self.next_difficulty_time = self.survival_start_time + 30000

        pygame.time.set_timer(self.ENEMY_SPAWN_EVENT, self.spawn_interval_ms)

    def spawn_enemy(self):
        x = random.randint(0, self.WIDTH - 40)
        self.enemies.append(Enemy(x, self.enemy_speed))

    def lose_life(self):
        if self.game_over:
            return

        self.player.lives -= 1
        self.flash_end_time = pygame.time.get_ticks() + 200
        if self.player.lives <= 0:
            self.game_over = True

    def handle_events(self):
        current_time = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == self.ENEMY_SPAWN_EVENT and not self.game_over:
                self.spawn_enemy()

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and not self.game_over:
                    bullet = self.player.try_shoot(current_time)
                    if bullet is not None:
                        self.bullets.append(bullet)

                if event.key == pygame.K_r and self.game_over:
                    self.reset_game()

    def update_player(self):
        keys = pygame.key.get_pressed()
        direction = 0
        if keys[pygame.K_LEFT]:
            direction -= 1
        if keys[pygame.K_RIGHT]:
            direction += 1
        self.player.move(direction, self.WIDTH)

    def update_bullets(self):
        for bullet in self.bullets[:]:
            bullet.update()
            if bullet.rect.bottom < 0:
                self.bullets.remove(bullet)

    def update_enemies(self):
        for enemy in self.enemies[:]:
            enemy.update()
            if enemy.rect.top > self.HEIGHT:
                self.enemies.remove(enemy)
                self.lose_life()

    def handle_collisions(self):
        # Bullet-enemy collisions add score and remove both objects.
        for bullet in self.bullets[:]:
            hit_enemy = None
            for enemy in self.enemies:
                if bullet.rect.colliderect(enemy.rect):
                    hit_enemy = enemy
                    break

            if hit_enemy is not None:
                if bullet in self.bullets:
                    self.bullets.remove(bullet)
                if hit_enemy in self.enemies:
                    self.enemies.remove(hit_enemy)
                self.score += 10

        # Enemy-player collisions cost one life and trigger screen flash.
        for enemy in self.enemies[:]:
            if enemy.rect.colliderect(self.player.rect):
                self.enemies.remove(enemy)
                self.lose_life()

    def update_difficulty(self):
        current_time = pygame.time.get_ticks()

        while current_time >= self.next_difficulty_time:
            self.enemy_speed *= 1.10
            self.spawn_interval_ms = max(400, self.spawn_interval_ms - 100)
            self.difficulty_level += 1
            self.next_difficulty_time += 30000
            pygame.time.set_timer(self.ENEMY_SPAWN_EVENT, self.spawn_interval_ms)

            # Apply new speed to enemies already on-screen.
            for enemy in self.enemies:
                enemy.speed = self.enemy_speed

    def update(self):
        if self.game_over:
            return

        self.update_player()
        self.update_bullets()
        self.update_enemies()
        self.handle_collisions()
        self.update_difficulty()

    def draw_hud(self):
        lives_text = f"LIVES {self.player.lives}"
        score_text = f"SCORE {self.score}"
        level_text = f"LEVEL {self.difficulty_level}"

        self._draw_text(lives_text, 12, 10, scale=3)

        score_width = self._measure_text_width(score_text, scale=3)
        self._draw_text(score_text, self.WIDTH - score_width - 12, 10, scale=3)

        level_width = self._measure_text_width(level_text, scale=3)
        self._draw_text(level_text, self.WIDTH // 2 - level_width // 2, 10, scale=3)

    def draw_game_over(self):
        game_over_text = "GAME OVER"
        final_score_text = f"FINAL SCORE {self.score}"
        restart_text = "PRESS R TO RESTART"

        game_over_width = self._measure_text_width(game_over_text, scale=8)
        final_score_width = self._measure_text_width(final_score_text, scale=4)
        restart_width = self._measure_text_width(restart_text, scale=3)

        self._draw_text(
            game_over_text,
            self.WIDTH // 2 - game_over_width // 2,
            self.HEIGHT // 2 - 90,
            scale=8,
        )
        self._draw_text(
            final_score_text,
            self.WIDTH // 2 - final_score_width // 2,
            self.HEIGHT // 2 + 5,
            scale=4,
        )
        self._draw_text(
            restart_text,
            self.WIDTH // 2 - restart_width // 2,
            self.HEIGHT // 2 + 55,
            scale=3,
        )

    def draw(self):
        self.screen.fill(self.BLACK)

        for x, y, radius in self.stars:
            pygame.draw.circle(self.screen, self.WHITE, (x, y), radius)

        self.player.draw(self.screen, self.WHITE)

        for bullet in self.bullets:
            bullet.draw(self.screen, self.WHITE)

        for enemy in self.enemies:
            enemy.draw(self.screen, self.RED)

        self.draw_hud()

        if pygame.time.get_ticks() < self.flash_end_time:
            self.screen.blit(self.flash_surface, (0, 0))

        if self.game_over:
            self.draw_game_over()

        pygame.display.flip()

    def run(self):
        try:
            while self.running:
                self.handle_events()
                self.update()
                self.draw()
                self.clock.tick(self.FPS)
        finally:
            pygame.quit()


def main():
    try:
        game = Game()
        game.run()
    except KeyboardInterrupt:
        # Allow Ctrl+C in terminal without printing a traceback.
        pass


if __name__ == "__main__":
    main()
