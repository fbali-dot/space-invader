import tkinter as tk
import random
import sys
import json
import os
from abc import ABC, abstractmethod
from datetime import datetime

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
BLACK = "#000000"
WHITE = "#FFFFFF"
GREEN = "#00FF00"
RED = "#FF0000"
YELLOW = "#FFFF00"
CYAN = "#00FFFF"
MAGENTA = "#FF00FF"
ORANGE = "#FF8000"

LEADERBOARD_FILE = "leaderboard.json"
MAX_LEADERBOARD_ENTRIES = 10


class Leaderboard:
    """Manages the high score leaderboard with persistent storage."""
    
    def __init__(self, filename: str = LEADERBOARD_FILE):
        self.filename = filename
        self.entries = []
        self.load()
    
    def load(self):
        """Load leaderboard from file."""
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r') as f:
                    self.entries = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.entries = []
    
    def save(self):
        """Save leaderboard to file."""
        try:
            with open(self.filename, 'w') as f:
                json.dump(self.entries, f, indent=2)
        except IOError:
            pass
    
    def add_entry(self, score: int, level: int) -> int:
        """
        Add a new entry to the leaderboard.
        Returns the rank (1-based) or -1 if not in top entries.
        """
        entry = {
            "score": score,
            "level": level,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        
        self.entries.append(entry)
        # Sort by score (descending), then by level (descending)
        # Use .get() to handle old entries that might not have 'level'
        self.entries.sort(key=lambda x: (x.get("score", 0), x.get("level", 1)), reverse=True)
        
        # Find rank of the new entry
        rank = -1
        for i, e in enumerate(self.entries):
            if e is entry:
                rank = i + 1
                break
        
        # Keep only top entries
        self.entries = self.entries[:MAX_LEADERBOARD_ENTRIES]
        self.save()
        
        return rank if rank <= MAX_LEADERBOARD_ENTRIES else -1
    
    def is_high_score(self, score: int) -> bool:
        """Check if a score qualifies for the leaderboard."""
        if len(self.entries) < MAX_LEADERBOARD_ENTRIES:
            return True
        return score > self.entries[-1]["score"]
    
    def get_entries(self) -> list:
        """Get all leaderboard entries."""
        return self.entries


class GameObject(ABC):
    """Abstract base class for all game objects."""
    
    def __init__(self, x: float, y: float, width: int, height: int, color: str):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.color = color
        self.active = True
    
    @abstractmethod
    def update(self):
        """Update the game object's state."""
        pass
    
    @abstractmethod
    def draw(self, canvas):
        """Draw the game object on the canvas."""
        pass
    
    def collides_with(self, other: 'GameObject') -> bool:
        """Check if this object collides with another."""
        return (self.x < other.x + other.width and
                self.x + self.width > other.x and
                self.y < other.y + other.height and
                self.y + self.height > other.y)


class Player(GameObject):
    """Player ship that moves horizontally and fires bullets."""
    
    MAX_HEALTH = 3
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 40, 30, GREEN)
        self.speed = 5
        self.bullet = None
        self.health = self.MAX_HEALTH
        self.invulnerable_timer = 0
        self.invulnerable_duration = 60  # 1 second at 60 FPS
        
        # Power-up states
        self.speed_boost_timer = 0
        self.rapid_fire_timer = 0
        self.shield_timer = 0
        self.multi_shot_timer = 0
    
    def move_left(self):
        """Move player left."""
        self.x -= self.speed
        if self.x < 0:
            self.x = 0
    
    def move_right(self):
        """Move player right."""
        self.x += self.speed
        if self.x > SCREEN_WIDTH - self.width:
            self.x = SCREEN_WIDTH - self.width
    
    def shoot(self) -> list:
        """Fire bullet(s). Returns list of bullets (can be multiple with multi-shot)."""
        bullets = []
        
        # Check if can shoot (rapid fire allows faster shooting)
        if self.rapid_fire_timer > 0:
            # Rapid fire: can always shoot
            pass
        else:
            # Normal: need to wait for previous bullet to be inactive
            if self.bullet is not None and self.bullet.active:
                return bullets
        
        # Multi-shot fires 3 bullets
        if self.multi_shot_timer > 0:
            # Center bullet
            center_bullet = Bullet(self.x + self.width // 2 - 2, self.y)
            bullets.append(center_bullet)
            # Left bullet
            left_bullet = Bullet(self.x + 2, self.y)
            left_bullet.x_offset = -3  # Slight angle
            bullets.append(left_bullet)
            # Right bullet
            right_bullet = Bullet(self.x + self.width - 6, self.y)
            right_bullet.x_offset = 3  # Slight angle
            bullets.append(right_bullet)
            
            self.bullet = center_bullet  # Track center bullet for normal fire check
        else:
            # Single shot
            bullet = Bullet(self.x + self.width // 2 - 2, self.y)
            bullet.x_offset = 0
            bullets.append(bullet)
            self.bullet = bullet
        
        return bullets
    
    def apply_power_up(self, power_type: str, duration: int):
        """Apply a power-up effect."""
        if power_type == "speed":
            self.speed_boost_timer = duration
        elif power_type == "rapid_fire":
            self.rapid_fire_timer = duration
        elif power_type == "shield":
            self.shield_timer = duration
        elif power_type == "multi_shot":
            self.multi_shot_timer = duration
    
    def take_damage(self, damage: int = 1) -> bool:
        """
        Reduce player health.
        Returns True if player is still alive, False if dead.
        """
        # Shield power-up makes player invulnerable
        if self.shield_timer > 0:
            return True
        
        if self.invulnerable_timer > 0:
            return True
        
        self.health -= damage
        self.invulnerable_timer = self.invulnerable_duration
        
        return self.health > 0
    
    def update(self):
        """Update player state."""
        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= 1
        
        # Update power-up timers
        if self.speed_boost_timer > 0:
            self.speed_boost_timer -= 1
        if self.rapid_fire_timer > 0:
            self.rapid_fire_timer -= 1
        if self.shield_timer > 0:
            self.shield_timer -= 1
        if self.multi_shot_timer > 0:
            self.multi_shot_timer -= 1
    
    def get_speed(self, base_speed: float) -> float:
        """Get current speed (with power-up bonus)."""
        if self.speed_boost_timer > 0:
            return base_speed * 1.5
        return base_speed
    
    def draw(self, canvas):
        """Draw the player ship."""
        # Flash when invulnerable (but not when shielded)
        if self.invulnerable_timer > 0 and self.shield_timer <= 0:
            if self.invulnerable_timer % 10 < 5:
                return
        
        # Draw shield effect if active
        if self.shield_timer > 0:
            canvas.create_oval(
                self.x - 8, self.y - 8,
                self.x + self.width + 8, self.y + self.height + 8,
                fill="", outline="#0088FF", width=3
            )
            # Inner glow
            canvas.create_oval(
                self.x - 5, self.y - 5,
                self.x + self.width + 5, self.y + self.height + 5,
                fill="", outline="#00AAFF", width=2
            )
        
        # Determine color based on power-ups
        ship_color = self.color
        if self.speed_boost_timer > 0:
            ship_color = "#00FF00"  # Bright green
        if self.multi_shot_timer > 0:
            ship_color = "#FF00FF"  # Magenta
        if self.rapid_fire_timer > 0:
            ship_color = "#FF6600"  # Orange
        
        # Draw a simple spaceship shape
        points = [
            self.x + self.width // 2, self.y,  # Top
            self.x + self.width, self.y + self.height,  # Bottom right
            self.x + self.width // 2, self.y + self.height - 5,  # Bottom center
            self.x, self.y + self.height,  # Bottom left
        ]
        canvas.create_polygon(points, fill=ship_color, outline=WHITE, width=2)
        
        # Engine glow when speed boosted
        if self.speed_boost_timer > 0:
            canvas.create_oval(
                self.x + self.width // 2 - 5, self.y + self.height,
                self.x + self.width // 2 + 5, self.y + self.height + 8,
                fill="#FFFF00", outline="#FFAA00"
            )
    
    def draw_health(self, canvas, x: int, y: int):
        """Draw health hearts/icons at the specified position."""
        for i in range(self.MAX_HEALTH):
            color = GREEN if i < self.health else "#333333"
            # Draw small heart/health icon
            canvas.create_rectangle(
                x + i * 25, y,
                x + i * 25 + 20, y + 15,
                fill=color, outline=WHITE
            )
    
    def draw_power_up_status(self, canvas, x: int, y: int):
        """Draw active power-up status indicators."""
        status_items = []
        
        if self.speed_boost_timer > 0:
            seconds = self.speed_boost_timer // 60 + 1
            status_items.append(("SPEED", "#00FF00", seconds))
        
        if self.rapid_fire_timer > 0:
            seconds = self.rapid_fire_timer // 60 + 1
            status_items.append(("RAPID", "#FF6600", seconds))
        
        if self.shield_timer > 0:
            seconds = self.shield_timer // 60 + 1
            status_items.append(("SHIELD", "#0088FF", seconds))
        
        if self.multi_shot_timer > 0:
            seconds = self.multi_shot_timer // 60 + 1
            status_items.append(("MULTI", "#FF00FF", seconds))
        
        # Draw status bar
        for i, (name, color, seconds) in enumerate(status_items):
            bx = x + i * 80
            canvas.create_rectangle(bx, y, bx + 70, y + 20,
                                   fill="#222222", outline=color, width=2)
            canvas.create_text(bx + 35, y + 10,
                              text=f"{name}:{seconds}s",
                              fill=color, font=("Arial", 10, "bold"))


class Bullet(GameObject):
    """Bullet fired by the player."""
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 4, 10, YELLOW)
        self.speed = 8
        self.x_offset = 0  # For multi-shot angle
    
    def update(self):
        """Move bullet upward."""
        self.y -= self.speed
        self.x += self.x_offset * 0.5  # Slight horizontal movement for angled shots
        
        # Deactivate if off screen
        if self.y < 0 or self.x < 0 or self.x > SCREEN_WIDTH:
            self.active = False
    
    def draw(self, canvas):
        """Draw the bullet."""
        if self.active:
            canvas.create_rectangle(
                self.x, self.y, 
                self.x + self.width, self.y + self.height, 
                fill=self.color, outline=self.color
            )


class Enemy(GameObject):
    """Base enemy class."""
    
    def __init__(self, x: float, y: float, width: int, height: int, color: str, speed: float):
        super().__init__(x, y, width, height, color)
        self.speed = speed
    
    def update(self):
        """Move enemy downward."""
        self.y += self.speed
        
        # Deactivate if off screen
        if self.y > SCREEN_HEIGHT:
            self.active = False
    
    def draw(self, canvas):
        """Draw the enemy."""
        if self.active:
            canvas.create_rectangle(
                self.x, self.y,
                self.x + self.width, self.y + self.height,
                fill=self.color, outline=self.color
            )


class BasicEnemy(Enemy):
    """Basic enemy that falls straight down - Classic Invader shape."""
    
    def __init__(self, x: float, y: float, speed_multiplier: float = 1.0):
        super().__init__(x, y, 30, 30, RED, 2 * speed_multiplier)
    
    def draw(self, canvas):
        """Draw a classic space invader shape."""
        if self.active:
            # Main body (rectangle with notches)
            body_x = self.x + 5
            body_y = self.y + 8
            body_w = self.width - 10
            body_h = 14
            canvas.create_rectangle(body_x, body_y, body_x + body_w, body_y + body_h, 
                                   fill=self.color, outline=self.color)
            
            # Top antenna/head
            canvas.create_rectangle(self.x + 10, self.y + 2, self.x + 14, self.y + 8,
                                   fill=self.color, outline=self.color)
            canvas.create_rectangle(self.x + 16, self.y + 2, self.x + 20, self.y + 8,
                                   fill=self.color, outline=self.color)
            
            # Side legs
            canvas.create_rectangle(self.x, self.y + 18, self.x + 6, self.y + 28,
                                   fill=self.color, outline=self.color)
            canvas.create_rectangle(self.x + 24, self.y + 18, self.x + 30, self.y + 28,
                                   fill=self.color, outline=self.color)
            
            # Middle leg
            canvas.create_rectangle(self.x + 12, self.y + 22, self.x + 18, self.y + 30,
                                   fill=self.color, outline=self.color)
            
            # Eyes (darker red)
            canvas.create_rectangle(self.x + 8, self.y + 10, self.x + 12, self.y + 14,
                                   fill="#AA0000", outline="#AA0000")
            canvas.create_rectangle(self.x + 18, self.y + 10, self.x + 22, self.y + 14,
                                   fill="#AA0000", outline="#AA0000")


class ZigzagEnemy(Enemy):
    """Enemy that moves in a zigzag pattern - UFO/Saucer shape."""
    
    def __init__(self, x: float, y: float, speed_multiplier: float = 1.0):
        super().__init__(x, y, 30, 30, CYAN, 2 * speed_multiplier)
        self.start_x = x
        self.time = 0
        self.amplitude = 50
        self.frequency = 0.05
    
    def update(self):
        """Move enemy in zigzag pattern."""
        self.y += self.speed
        self.time += 1
        self.x = self.start_x + self.amplitude * (self.time * self.frequency)
        # Keep within bounds
        if self.x < 0:
            self.x = 0
            self.start_x = self.amplitude * (self.time * self.frequency)
        elif self.x > SCREEN_WIDTH - self.width:
            self.x = SCREEN_WIDTH - self.width
            self.start_x = self.x - self.amplitude * (self.time * self.frequency)
        
        if self.y > SCREEN_HEIGHT:
            self.active = False
    
    def draw(self, canvas):
        """Draw a UFO/saucer shape."""
        if self.active:
            # Dome/cockpit (top half circle)
            canvas.create_arc(self.x + 5, self.y, self.x + 25, self.y + 15,
                             start=0, extent=180, fill="#88FFFF", outline=CYAN, width=2)
            
            # Main saucer body (ellipse shape using rectangle)
            canvas.create_oval(self.x, self.y + 10, self.x + 30, self.y + 22,
                              fill=self.color, outline="#00AAAA", width=2)
            
            # Bottom lights (3 small circles)
            light_colors = ["#FF0000", "#FFFF00", "#00FF00"]
            for i, color in enumerate(light_colors):
                lx = self.x + 6 + i * 9
                canvas.create_oval(lx, self.y + 20, lx + 6, self.y + 26,
                                  fill=color, outline=color)
            
            # Side thrusters
            canvas.create_rectangle(self.x - 3, self.y + 15, self.x + 2, self.y + 20,
                                   fill="#008888", outline=CYAN)
            canvas.create_rectangle(self.x + 28, self.y + 15, self.x + 33, self.y + 20,
                                   fill="#008888", outline=CYAN)


class FastEnemy(Enemy):
    """Fast enemy that falls quickly - Dart/Arrow shape."""
    
    def __init__(self, x: float, y: float, speed_multiplier: float = 1.0):
        super().__init__(x, y, 20, 20, MAGENTA, 4 * speed_multiplier)
    
    def draw(self, canvas):
        """Draw a dart/arrow shape."""
        if self.active:
            # Main body (pointed shape)
            body_points = [
                self.x + 10, self.y,      # Top point
                self.x + 20, self.y + 8,  # Right
                self.x + 15, self.y + 12, # Right indent
                self.x + 20, self.y + 20, # Bottom right
                self.x + 10, self.y + 15, # Bottom center
                self.x, self.y + 20,      # Bottom left
                self.x + 5, self.y + 12,  # Left indent
                self.x, self.y + 8,       # Left
            ]
            canvas.create_polygon(body_points, fill=self.color, outline="#AA00AA", width=2)
            
            # Center stripe
            canvas.create_rectangle(self.x + 8, self.y + 3, self.x + 12, self.y + 17,
                                   fill="#FF88FF", outline="#FF88FF")
            
            # Engine glow at bottom
            canvas.create_oval(self.x + 6, self.y + 18, self.x + 14, self.y + 24,
                              fill="#FF00FF", outline="#FFAAFF")
            
            # Side thruster flames
            canvas.create_polygon([
                self.x - 2, self.y + 15,
                self.x + 3, self.y + 18,
                self.x, self.y + 22
            ], fill="#FF4444", outline="#FF4444")
            canvas.create_polygon([
                self.x + 22, self.y + 15,
                self.x + 17, self.y + 18,
                self.x + 20, self.y + 22
            ], fill="#FF4444", outline="#FF4444")


class LargeEnemy(Enemy):
    """Large enemy - Heavy bomber/cruiser shape."""
    
    def __init__(self, x: float, y: float, speed_multiplier: float = 1.0):
        super().__init__(x, y, 50, 50, ORANGE, 1.5 * speed_multiplier)
    
    def draw(self, canvas):
        """Draw a heavy bomber/cruiser shape."""
        if self.active:
            # Main body (large rectangle with rounded feel)
            canvas.create_rectangle(self.x + 5, self.y + 10, self.x + 45, self.y + 40,
                                   fill=self.color, outline="#CC6600", width=3)
            
            # Top command deck
            deck_points = [
                self.x + 15, self.y + 10,
                self.x + 25, self.y,
                self.x + 35, self.y + 10
            ]
            canvas.create_polygon(deck_points, fill="#FFAA44", outline="#CC6600", width=2)
            
            # Side wings
            wing_left = [
                self.x, self.y + 20,
                self.x + 5, self.y + 15,
                self.x + 5, self.y + 35,
                self.x, self.y + 30
            ]
            wing_right = [
                self.x + 50, self.y + 20,
                self.x + 45, self.y + 15,
                self.x + 45, self.y + 35,
                self.x + 50, self.y + 30
            ]
            canvas.create_polygon(wing_left, fill="#DD8800", outline="#AA5500", width=2)
            canvas.create_polygon(wing_right, fill="#DD8800", outline="#AA5500", width=2)
            
            # Bottom engines (3 of them)
            for i in range(3):
                ex = self.x + 10 + i * 15
                canvas.create_rectangle(ex, self.y + 40, ex + 10, self.y + 48,
                                       fill="#444444", outline="#666666", width=2)
                # Engine glow
                canvas.create_oval(ex + 2, self.y + 46, ex + 8, self.y + 52,
                                  fill="#FF6600", outline="#FFAA00")
            
            # Cockpit window
            canvas.create_oval(self.x + 20, self.y + 18, self.x + 30, self.y + 28,
                              fill="#88CCFF", outline="#4488AA", width=2)
            
            # Side cannons
            canvas.create_rectangle(self.x - 5, self.y + 22, self.x + 5, self.y + 28,
                                   fill="#666666", outline="#444444")
            canvas.create_rectangle(self.x + 45, self.y + 22, self.x + 55, self.y + 28,
                                   fill="#666666", outline="#444444")
            
            # Hull details (stripes)
            canvas.create_line(self.x + 10, self.y + 30, self.x + 40, self.y + 30,
                              fill="#CC6600", width=2)
            canvas.create_line(self.x + 10, self.y + 34, self.x + 40, self.y + 34,
                              fill="#CC6600", width=2)


class PowerUp(GameObject):
    """Base class for power-up drops."""
    
    DROP_CHANCE = 0.25  # 25% chance to drop when enemy is destroyed
    
    def __init__(self, x: float, y: float, width: int, height: int, color: str, power_type: str):
        super().__init__(x, y, width, height, color)
        self.power_type = power_type
        self.speed = 2
        self.bob_offset = 0
        self.bob_direction = 1
    
    def update(self):
        """Move power-up downward with slight bobbing motion."""
        self.y += self.speed
        # Bobbing effect
        self.bob_offset += 0.2 * self.bob_direction
        if abs(self.bob_offset) > 3:
            self.bob_direction *= -1
        
        # Deactivate if off screen
        if self.y > SCREEN_HEIGHT:
            self.active = False
    
    @staticmethod
    def should_drop() -> bool:
        """Determine if a power-up should drop."""
        return random.random() < PowerUp.DROP_CHANCE
    
    @staticmethod
    def create_random(x: float, y: float) -> 'PowerUp':
        """Create a random power-up at the given position."""
        power_types = [SpeedPowerUp, RapidFirePowerUp, ShieldPowerUp, MultiShotPowerUp]
        return random.choice(power_types)(x, y)


class SpeedPowerUp(PowerUp):
    """Speed boost power-up - increases movement speed temporarily."""
    
    DURATION = 300  # 5 seconds at 60 FPS
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 24, 24, "#00FF00", "speed")
    
    def draw(self, canvas):
        """Draw speed power-up - lightning bolt icon."""
        if self.active:
            draw_y = self.y + self.bob_offset
            
            # Outer glow
            canvas.create_oval(self.x - 2, draw_y - 2, self.x + 26, draw_y + 26,
                              fill="#004400", outline="#00FF00", width=2)
            
            # Inner circle
            canvas.create_oval(self.x, draw_y, self.x + 24, draw_y + 24,
                              fill="#00AA00", outline="#00FF00", width=2)
            
            # Lightning bolt symbol
            bolt_points = [
                self.x + 14, draw_y + 2,
                self.x + 8, draw_y + 11,
                self.x + 12, draw_y + 11,
                self.x + 10, draw_y + 22,
                self.x + 16, draw_y + 13,
                self.x + 12, draw_y + 13,
            ]
            canvas.create_polygon(bolt_points, fill="#FFFF00", outline="#FFAA00", width=1)


class RapidFirePowerUp(PowerUp):
    """Rapid fire power-up - allows faster shooting temporarily."""
    
    DURATION = 360  # 6 seconds at 60 FPS
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 24, 24, "#FF6600", "rapid_fire")
    
    def draw(self, canvas):
        """Draw rapid fire power-up - bullet icon."""
        if self.active:
            draw_y = self.y + self.bob_offset
            
            # Outer glow
            canvas.create_oval(self.x - 2, draw_y - 2, self.x + 26, draw_y + 26,
                              fill="#442200", outline="#FF6600", width=2)
            
            # Inner circle
            canvas.create_oval(self.x, draw_y, self.x + 24, draw_y + 24,
                              fill="#AA4400", outline="#FF6600", width=2)
            
            # Three bullet symbols
            for i in range(3):
                bx = self.x + 6 + i * 6
                by = draw_y + 6 + i * 2
                canvas.create_rectangle(bx, by, bx + 4, by + 12,
                                       fill="#FFFF00", outline="#FFAA00", width=1)


class ShieldPowerUp(PowerUp):
    """Shield power-up - grants temporary invulnerability."""
    
    DURATION = 240  # 4 seconds at 60 FPS
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 24, 24, "#0088FF", "shield")
    
    def draw(self, canvas):
        """Draw shield power-up - shield icon."""
        if self.active:
            draw_y = self.y + self.bob_offset
            
            # Outer glow
            canvas.create_oval(self.x - 2, draw_y - 2, self.x + 26, draw_y + 26,
                              fill="#002244", outline="#0088FF", width=2)
            
            # Inner circle
            canvas.create_oval(self.x, draw_y, self.x + 24, draw_y + 24,
                              fill="#004488", outline="#0088FF", width=2)
            
            # Shield symbol
            shield_points = [
                self.x + 12, draw_y + 3,
                self.x + 21, draw_y + 7,
                self.x + 21, draw_y + 13,
                self.x + 12, draw_y + 21,
                self.x + 3, draw_y + 13,
                self.x + 3, draw_y + 7,
            ]
            canvas.create_polygon(shield_points, fill="#00AAFF", outline="#FFFFFF", width=2)
            
            # Inner shield detail
            canvas.create_line(self.x + 12, draw_y + 7, self.x + 12, draw_y + 17,
                              fill="#FFFFFF", width=2)
            canvas.create_line(self.x + 7, draw_y + 10, self.x + 17, draw_y + 10,
                              fill="#FFFFFF", width=2)


class MultiShotPowerUp(PowerUp):
    """Multi-shot power-up - fires multiple bullets at once."""
    
    DURATION = 300  # 5 seconds at 60 FPS
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 24, 24, "#FF00FF", "multi_shot")
    
    def draw(self, canvas):
        """Draw multi-shot power-up - spread icon."""
        if self.active:
            draw_y = self.y + self.bob_offset
            
            # Outer glow
            canvas.create_oval(self.x - 2, draw_y - 2, self.x + 26, draw_y + 26,
                              fill="#440044", outline="#FF00FF", width=2)
            
            # Inner circle
            canvas.create_oval(self.x, draw_y, self.x + 24, draw_y + 24,
                              fill="#880088", outline="#FF00FF", width=2)
            
            # Three spread arrows
            # Center arrow
            canvas.create_polygon([
                self.x + 12, draw_y + 3,
                self.x + 15, draw_y + 10,
                self.x + 12, draw_y + 10,
                self.x + 12, draw_y + 21,
                self.x + 12, draw_y + 10,
                self.x + 9, draw_y + 10,
            ], fill="#FFAAFF", outline="#FFFFFF", width=1)
            
            # Left arrow
            canvas.create_polygon([
                self.x + 4, draw_y + 7,
                self.x + 7, draw_y + 12,
                self.x + 5, draw_y + 12,
                self.x + 8, draw_y + 21,
            ], fill="#FF88FF", outline="#FFFFFF", width=1)
            
            # Right arrow
            canvas.create_polygon([
                self.x + 20, draw_y + 7,
                self.x + 17, draw_y + 12,
                self.x + 19, draw_y + 12,
                self.x + 16, draw_y + 21,
            ], fill="#FF88FF", outline="#FFFFFF", width=1)


class Level(ABC):
    """Abstract base class for game levels."""
    
    def __init__(self, level_number: int):
        self.level_number = level_number
        self.enemies_spawned = 0
        self.enemies_defeated = 0
        self.spawn_timer = 0
        self.spawn_delay = max(30, 120 - level_number * 10)  # Faster spawning at higher levels
        self.total_enemies = 5 + level_number * 3
        self.speed_multiplier = 1.0 + (level_number - 1) * 0.2
    
    @abstractmethod
    def spawn_enemy(self) -> Enemy:
        """Spawn an enemy for this level."""
        pass
    
    def should_spawn(self) -> bool:
        """Check if an enemy should be spawned."""
        self.spawn_timer += 1
        if self.spawn_timer >= self.spawn_delay and self.enemies_spawned < self.total_enemies:
            self.spawn_timer = 0
            return True
        return False
    
    def is_complete(self) -> bool:
        """Check if level is complete."""
        return self.enemies_defeated >= self.total_enemies


class LevelOne(Level):
    """Level 1: Basic enemies only."""
    
    def __init__(self):
        super().__init__(1)
    
    def spawn_enemy(self) -> Enemy:
        x = random.randint(0, SCREEN_WIDTH - 30)
        self.enemies_spawned += 1
        return BasicEnemy(x, -30)


class LevelTwo(Level):
    """Level 2: Mix of basic and zigzag enemies."""
    
    def __init__(self):
        super().__init__(2)
    
    def spawn_enemy(self) -> Enemy:
        x = random.randint(50, SCREEN_WIDTH - 80)
        self.enemies_spawned += 1
        if random.random() < 0.5:
            return BasicEnemy(x, -30, self.speed_multiplier)
        else:
            return ZigzagEnemy(x, -30, self.speed_multiplier)


class LevelThree(Level):
    """Level 3: Fast enemies introduced."""
    
    def __init__(self):
        super().__init__(3)
    
    def spawn_enemy(self) -> Enemy:
        x = random.randint(0, SCREEN_WIDTH - 30)
        self.enemies_spawned += 1
        rand = random.random()
        if rand < 0.4:
            return BasicEnemy(x, -30, self.speed_multiplier)
        elif rand < 0.7:
            return ZigzagEnemy(x, -30, self.speed_multiplier)
        else:
            return FastEnemy(x, -30, self.speed_multiplier)


class LevelFour(Level):
    """Level 4: Large enemies introduced."""
    
    def __init__(self):
        super().__init__(4)
    
    def spawn_enemy(self) -> Enemy:
        x = random.randint(0, SCREEN_WIDTH - 50)
        self.enemies_spawned += 1
        rand = random.random()
        if rand < 0.3:
            return BasicEnemy(x, -30, self.speed_multiplier)
        elif rand < 0.5:
            return ZigzagEnemy(x, -30, self.speed_multiplier)
        elif rand < 0.75:
            return FastEnemy(x, -30, self.speed_multiplier)
        else:
            return LargeEnemy(x, -50, self.speed_multiplier)


class LevelFivePlus(Level):
    """Level 5+: All enemy types with increasing difficulty."""
    
    def __init__(self, level_number: int):
        super().__init__(level_number)
        self.spawn_delay = max(15, 100 - level_number * 8)
    
    def spawn_enemy(self) -> Enemy:
        x = random.randint(0, SCREEN_WIDTH - 50)
        self.enemies_spawned += 1
        rand = random.random()
        if rand < 0.25:
            return BasicEnemy(x, -30, self.speed_multiplier)
        elif rand < 0.45:
            return ZigzagEnemy(x, -30, self.speed_multiplier)
        elif rand < 0.65:
            return FastEnemy(x, -30, self.speed_multiplier)
        else:
            return LargeEnemy(x, -50, self.speed_multiplier)


def create_level(level_number: int) -> Level:
    """Factory function to create levels."""
    if level_number == 1:
        return LevelOne()
    elif level_number == 2:
        return LevelTwo()
    elif level_number == 3:
        return LevelThree()
    elif level_number == 4:
        return LevelFour()
    else:
        return LevelFivePlus(level_number)


class Game:
    """Main game class that manages game state and loop."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Space Invaders")
        self.root.resizable(False, False)
        
        # Create canvas
        self.canvas = tk.Canvas(root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT, bg=BLACK)
        self.canvas.pack()
        
        # Leaderboard
        self.leaderboard = Leaderboard()
        self.leaderboard_shown = False
        
        # Game state
        self.reset_game()
        
        # Input state
        self.keys_pressed = set()
        
        # Bind events
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.bind("<Escape>", lambda e: self.quit())
        
        # Start game loop
        self.game_loop()
    
    def on_key_press(self, event):
        """Handle key press."""
        key = event.keysym
        self.keys_pressed.add(key)
        
        if key == "space":
            if self.game_over:
                self.reset_game()
            elif not self.level_transition:
                bullets = self.player.shoot()
                if bullets:
                    self.bullets.extend(bullets)
    
    def on_key_release(self, event):
        """Handle key release."""
        key = event.keysym
        self.keys_pressed.discard(key)
    
    def reset_game(self):
        """Reset the game to initial state."""
        self.player = Player(SCREEN_WIDTH // 2 - 20, SCREEN_HEIGHT - 50)
        self.bullets = []
        self.enemies = []
        self.power_ups = []  # Power-up drops
        self.level_number = 1
        self.level = create_level(self.level_number)
        self.score = 0
        self.game_over = False
        self.level_transition = False
        self.transition_timer = 0
        self.leaderboard_shown = False
        self.enemies_passed = set()  # Track which enemies have passed the player
        self.leaderboard.load()  # Reload leaderboard to ensure it's up to date
    
    def handle_input(self):
        """Handle continuous key presses."""
        if self.game_over or self.level_transition:
            return
        
        # Player speed increases with level and power-ups
        base_speed = self.player.speed + (self.level_number - 1) * 0.5
        current_speed = self.player.get_speed(base_speed)
        
        if "Left" in self.keys_pressed:
            self.player.x -= current_speed
            if self.player.x < 0:
                self.player.x = 0
        if "Right" in self.keys_pressed:
            self.player.x += current_speed
            if self.player.x > SCREEN_WIDTH - self.player.width:
                self.player.x = SCREEN_WIDTH - self.player.width
    
    def update(self):
        """Update game state."""
        if self.game_over:
            # Add to leaderboard if not already done
            if not self.leaderboard_shown:
                self.leaderboard.add_entry(self.score, self.level_number)
                self.leaderboard_shown = True
            return
        
        if self.level_transition:
            self.transition_timer += 1
            if self.transition_timer > 120:  # 2 seconds at 60 FPS
                self.level_transition = False
                self.transition_timer = 0
                self.enemies_passed.clear()
            return
        
        # Update player
        self.player.update()
        
        # Update bullets
        for bullet in self.bullets[:]:
            bullet.update()
            if not bullet.active:
                self.bullets.remove(bullet)
        
        # Spawn enemies
        if self.level.should_spawn():
            enemy = self.level.spawn_enemy()
            self.enemies.append(enemy)
        
        # Update enemies
        for enemy in self.enemies[:]:
            enemy.update()
            
            # Check collision with player (DIRECT HIT = INSTANT DEATH)
            if enemy.active and enemy.collides_with(self.player):
                self.player.health = 0
                self.game_over = True
                return
            
            # Check if enemy passed the player (reduce health)
            if enemy.active and id(enemy) not in self.enemies_passed:
                if enemy.y > self.player.y + self.player.height:
                    self.enemies_passed.add(id(enemy))
                    # Count passed enemies as defeated for level completion
                    self.level.enemies_defeated += 1
                    still_alive = self.player.take_damage(1)
                    if not still_alive:
                        self.game_over = True
                        return
            
            # Check collision with bullets
            for bullet in self.bullets:
                if bullet.active and enemy.active and bullet.collides_with(enemy):
                    enemy.active = False
                    bullet.active = False
                    self.level.enemies_defeated += 1
                    self.score += 10
                    
                    # Chance to drop power-up
                    if PowerUp.should_drop():
                        power_up = PowerUp.create_random(enemy.x, enemy.y)
                        self.power_ups.append(power_up)
                    break
            
            if not enemy.active:
                self.enemies.remove(enemy)
        
        # Update power-ups
        for power_up in self.power_ups[:]:
            power_up.update()
            
            # Check collision with player
            if power_up.active and power_up.collides_with(self.player):
                # Apply power-up effect
                self.player.apply_power_up(power_up.power_type, power_up.DURATION)
                power_up.active = False
            
            if not power_up.active:
                self.power_ups.remove(power_up)
        
        # Check level completion
        if self.level.is_complete() and len(self.enemies) == 0:
            self.level_number += 1
            self.level = create_level(self.level_number)
            self.level_transition = True
            self.bullets.clear()
            self.power_ups.clear()
            self.enemies_passed.clear()
    
    def draw(self):
        """Draw everything on canvas."""
        # Clear canvas
        self.canvas.delete("all")
        
        if self.game_over:
            self.draw_game_over_screen()
        elif self.level_transition:
            # Level transition screen
            self.canvas.create_text(
                SCREEN_WIDTH // 2, 250,
                text=f"LEVEL {self.level_number}",
                fill=YELLOW,
                font=("Arial", 48, "bold")
            )
            self.canvas.create_text(
                SCREEN_WIDTH // 2, 320,
                text="PLAYER SPEED UPGRADED!",
                fill=GREEN,
                font=("Arial", 24, "bold")
            )
        else:
            # Draw game objects
            self.player.draw(self.canvas)
            
            for bullet in self.bullets:
                bullet.draw(self.canvas)
            
            for enemy in self.enemies:
                enemy.draw(self.canvas)
            
            # Draw power-ups
            for power_up in self.power_ups:
                power_up.draw(self.canvas)
            
            # Draw HUD
            self.canvas.create_text(
                60, 20,
                text=f"Score: {self.score}",
                fill=WHITE,
                font=("Arial", 16)
            )
            self.canvas.create_text(
                60, 50,
                text=f"Level: {self.level_number}",
                fill=WHITE,
                font=("Arial", 16)
            )
            self.canvas.create_text(
                100, 80,
                text=f"Enemies: {self.level.enemies_defeated}/{self.level.total_enemies}",
                fill=WHITE,
                font=("Arial", 16)
            )
            
            # Draw health bar
            self.player.draw_health(self.canvas, 10, 110)
            
            # Draw power-up status
            self.player.draw_power_up_status(self.canvas, 10, 135)
    
    def draw_game_over_screen(self):
        """Draw the game over screen with leaderboard."""
        # Game over title
        self.canvas.create_text(
            SCREEN_WIDTH // 2, 60,
            text="GAME OVER",
            fill=RED,
            font=("Arial", 36, "bold")
        )
        
        # Final score and level
        self.canvas.create_text(
            SCREEN_WIDTH // 2, 110,
            text=f"Final Score: {self.score}  |  Level Reached: {self.level_number}",
            fill=WHITE,
            font=("Arial", 18)
        )
        
        # Leaderboard title
        self.canvas.create_text(
            SCREEN_WIDTH // 2, 160,
            text="LEADERBOARD",
            fill=YELLOW,
            font=("Arial", 24, "bold")
        )
        
        # Draw leaderboard entries
        entries = self.leaderboard.get_entries()
        y_start = 200
        row_height = 28
        
        # Header
        self.canvas.create_text(
            SCREEN_WIDTH // 2 - 150, y_start,
            text="RANK",
            fill=CYAN,
            font=("Arial", 14, "bold")
        )
        self.canvas.create_text(
            SCREEN_WIDTH // 2 - 50, y_start,
            text="SCORE",
            fill=CYAN,
            font=("Arial", 14, "bold")
        )
        self.canvas.create_text(
            SCREEN_WIDTH // 2 + 50, y_start,
            text="LEVEL",
            fill=CYAN,
            font=("Arial", 14, "bold")
        )
        self.canvas.create_text(
            SCREEN_WIDTH // 2 + 150, y_start,
            text="DATE",
            fill=CYAN,
            font=("Arial", 14, "bold")
        )
        
        # Separator line
        self.canvas.create_line(
            200, y_start + 15,
            600, y_start + 15,
            fill=WHITE,
            width=1
        )
        
        # Entries
        for i, entry in enumerate(entries[:MAX_LEADERBOARD_ENTRIES]):
            y = y_start + 30 + i * row_height
            
            # Highlight current game score
            # Use get() to avoid KeyError if 'level' is missing in old entries
            score_val = entry.get("score", 0)
            level_val = entry.get("level", 1)
            
            is_current = (score_val == self.score and 
                         level_val == self.level_number and
                         self.leaderboard_shown)
            color = YELLOW if is_current else WHITE
            font = ("Arial", 14, "bold") if is_current else ("Arial", 14)
            
            self.canvas.create_text(
                SCREEN_WIDTH // 2 - 150, y,
                text=f"#{i + 1}",
                fill=color,
                font=font
            )
            self.canvas.create_text(
                SCREEN_WIDTH // 2 - 50, y,
                text=str(score_val),
                fill=color,
                font=font
            )
            self.canvas.create_text(
                SCREEN_WIDTH // 2 + 50, y,
                text=str(level_val),
                fill=color,
                font=font
            )
            self.canvas.create_text(
                SCREEN_WIDTH // 2 + 150, y,
                text=entry.get("date", "N/A"),
                fill=color,
                font=font
            )
        
        # Fill empty slots
        for i in range(len(entries), MAX_LEADERBOARD_ENTRIES):
            y = y_start + 30 + i * row_height
            self.canvas.create_text(
                SCREEN_WIDTH // 2, y,
                text="-",
                fill="#555555",
                font=("Arial", 14)
            )
        
        # Restart instruction
        self.canvas.create_text(
            SCREEN_WIDTH // 2, 530,
            text="Press SPACE to restart",
            fill=GREEN,
            font=("Arial", 18, "bold")
        )
    
    def game_loop(self):
        """Main game loop."""
        self.handle_input()
        self.update()
        self.draw()
        self.root.after(16, self.game_loop)  # ~60 FPS
    
    def quit(self):
        """Quit the game."""
        self.root.destroy()
        sys.exit()


if __name__ == "__main__":
    root = tk.Tk()
    game = Game(root)
    root.mainloop()