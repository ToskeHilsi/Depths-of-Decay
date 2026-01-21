#!/usr/bin/env python3
"""
DEPTHS OF DECAY - A Complete Roguelike Game
============================================

A fast-paced, real-time action roguelike with:
- Procedurally generated dungeons using BSP algorithm
- Permanent death with run statistics
- Deep progression and item systems
- Multiple enemy types with unique AI
- Particle effects and screen shake
- Fog of war and dungeon exploration

Controls:
- WASD/Arrow Keys: Move
- Space: Dash ability
- Mouse: Aim and attack
- ESC: Pause menu
- F3: Debug overlay

Author: Claude
Version: 1.0
"""

import pygame
import random
import math
import json
import os
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
from collections import defaultdict

# Initialize Pygame
pygame.init()

# =============================================================================
# CONSTANTS AND CONFIGURATION
# =============================================================================

# Display settings
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TILE_SIZE = 32

# CRT/Old TV Effect settings (Toggle with F4 in-game)
CRT_ENABLED = False  # Disabled by default - causes lag. Press F4 to toggle
CRT_DISTORTION = 0.18  # True barrel distortion
CRT_SCANLINE_INTENSITY = 0.08  # Subtle scanlines
CRT_VIGNETTE_STRENGTH = 0.15  # Gentle vignette

# Game settings
FLOOR_SEED_ENABLED = True
FOV_RADIUS = 12  # Tiles visible around player
MAX_FLOORS = 20

# Colors
COLOR_BG = (15, 15, 20)
COLOR_WALL = (40, 40, 50)
COLOR_FLOOR = (25, 25, 30)
COLOR_PLAYER = (100, 200, 255)
COLOR_ENEMY_BASIC = (200, 50, 50)
COLOR_ENEMY_RANGED = (200, 100, 50)
COLOR_ENEMY_ELITE = (150, 50, 200)
COLOR_ENEMY_BOSS = (255, 200, 50)
COLOR_EXIT = (50, 255, 100)
COLOR_ITEM_COMMON = (200, 200, 200)
COLOR_ITEM_RARE = (100, 150, 255)
COLOR_ITEM_LEGENDARY = (255, 215, 0)
COLOR_FOG = (10, 10, 15)
COLOR_TEXT = (220, 220, 230)
COLOR_UI_BG = (20, 20, 30, 200)
COLOR_HEALTH_BAR = (200, 50, 50)
COLOR_HEALTH_BG = (50, 20, 20)

# =============================================================================
# ENUMS AND DATA CLASSES
# =============================================================================

class GameState(Enum):
    MENU = "menu"
    CLASS_SELECTION = "class_selection"
    PLAYING = "playing"
    PAUSED = "paused"
    UPGRADE_CHOICE = "upgrade_choice"
    DEATH = "death"
    VICTORY = "victory"


class PlayerClass(Enum):
    SCOUT = "scout"
    MAGE = "mage"
    BOMBER = "bomber"

class SpellType(Enum):
    """Mage spell types"""
    FIREBALL = "fireball"
    ICE_SHARD = "ice_shard"
    LIGHTNING_BOLT = "lightning_bolt"
    METEOR = "meteor"
    FROST_NOVA = "frost_nova"
    CHAIN_LIGHTNING = "chain_lightning"
    ARCANE_MISSILES = "arcane_missiles"
    FLAME_WAVE = "flame_wave"
    TELEPORT = "teleport"
    TIME_STOP = "time_stop"
    POISON_CLOUD = "poison_cloud"
    VOID_ZONE = "void_zone"
    HEAL = "heal"
    WIND_BLAST = "wind_blast"
    GRAVITY_WELL = "gravity_well"
    ARCANE_EXPLOSION = "arcane_explosion"
    METEOR_SHOWER = "meteor_shower"
    THUNDER_STORM = "thunder_storm"
    INFERNO = "inferno"
    BLIZZARD = "blizzard"
    DEATH_RAY = "death_ray"

class ItemType(Enum):
    WEAPON = "weapon"
    PASSIVE = "passive"
    CONSUMABLE = "consumable"

class UpgradeType(Enum):
    WEAPON = "weapon"
    ABILITY = "ability"
    PLAYER = "player"

class ItemRarity(Enum):
    COMMON = ("Common", COLOR_ITEM_COMMON, 1.0)
    RARE = ("Rare", COLOR_ITEM_RARE, 1.5)
    LEGENDARY = ("Legendary", COLOR_ITEM_LEGENDARY, 2.0)

class EnemyType(Enum):
    BASIC = "basic"
    RANGED = "ranged"
    ELITE = "elite"
    BOSS = "boss"
    TANK = "tank"
    SNIPER = "sniper"
    SUMMONER = "summoner"
    CHARGER = "charger"
    SPLITTER = "splitter"
    TELEPORTER = "teleporter"
    SHIELDER = "shielder"
    BERSERKER = "berserker"

@dataclass
class Stats:
    """Player/Enemy statistics"""
    max_health: float
    health: float
    damage: float
    defense: float
    speed: float
    attack_speed: float
    
    def take_damage(self, amount: float) -> float:
        """Apply damage with defense calculation"""
        actual_damage = max(1, amount - self.defense)
        self.health -= actual_damage
        return actual_damage
    
    def heal(self, amount: float):
        """Heal, capped at max health"""
        self.health = min(self.max_health, self.health + amount)

@dataclass
class Upgrade:
    """Upgrade option shown between floors"""
    name: str
    upgrade_type: UpgradeType
    description: str
    icon_color: Tuple[int, int, int]
    effect: Dict[str, any]
    rarity_color: Tuple[int, int, int]
    
    def apply_to_player(self, player: 'Player'):
        """Apply the upgrade effects to the player"""
        # Weapon upgrades
        if 'damage' in self.effect:
            player.stats.damage += float(self.effect['damage'])
        
        if 'attack_speed_mult' in self.effect:
            player.stats.attack_speed *= float(self.effect['attack_speed_mult'])
        
        if 'projectile_count' in self.effect:
            player.projectile_count += int(self.effect['projectile_count'])
        
        if 'projectile_pierce' in self.effect:
            player.projectile_pierce = True
        
        if 'projectile_size' in self.effect:
            player.projectile_size += float(self.effect['projectile_size'])
        
        if 'projectile_speed_mult' in self.effect:
            player.projectile_speed_mult *= float(self.effect['projectile_speed_mult'])
        
        # Critical strike
        if 'crit_chance' in self.effect:
            player.crit_chance += float(self.effect['crit_chance'])
        if 'crit_multiplier' in self.effect:
            player.crit_multiplier = max(player.crit_multiplier, float(self.effect['crit_multiplier']))
        
        # Explosions
        if 'explosion_radius' in self.effect:
            player.explosion_radius = max(player.explosion_radius, float(self.effect['explosion_radius']))
        if 'explosion_damage' in self.effect:
            player.explosion_damage = max(player.explosion_damage, float(self.effect['explosion_damage']))
        
        # Homing
        if 'homing_strength' in self.effect:
            player.homing_strength = max(player.homing_strength, float(self.effect['homing_strength']))
        
        # Chain lightning
        if 'chain_count' in self.effect:
            player.chain_count = max(player.chain_count, int(self.effect['chain_count']))
        if 'chain_damage' in self.effect:
            player.chain_damage = max(player.chain_damage, float(self.effect['chain_damage']))
        
        # Ricochet
        if 'ricochet_count' in self.effect:
            player.ricochet_count = max(player.ricochet_count, int(self.effect['ricochet_count']))
        
        # Shotgun spread
        if 'spread_angle' in self.effect:
            player.spread_angle += float(self.effect['spread_angle'])
        
        # Spiral shot
        if 'spiral_shot' in self.effect:
            player.spiral_shot = True
        
        # Black hole
        if 'blackhole_chance' in self.effect:
            player.blackhole_chance += float(self.effect['blackhole_chance'])
        if 'blackhole_radius' in self.effect:
            player.blackhole_radius = max(player.blackhole_radius, float(self.effect['blackhole_radius']))
        
        # Ability upgrades
        if 'dash_charges' in self.effect:
            player.max_dash_charges += int(self.effect['dash_charges'])
            player.dash_charges = player.max_dash_charges
        
        if 'dash_cooldown_reduction' in self.effect:
            player.dash_base_cooldown *= float(self.effect['dash_cooldown_reduction'])
        
        if 'invuln_duration' in self.effect:
            player.invuln_duration_bonus += float(self.effect['invuln_duration'])
        
        if 'dash_damage' in self.effect:
            player.dash_damage += float(self.effect['dash_damage'])
        
        if 'lifesteal' in self.effect:
            player.lifesteal += float(self.effect['lifesteal'])
        
        if 'dodge_chance' in self.effect:
            player.dodge_chance += float(self.effect['dodge_chance'])
        
        if 'retaliation_damage' in self.effect:
            player.retaliation_damage += float(self.effect['retaliation_damage'])
        
        if 'dash_trail_damage' in self.effect:
            player.dash_trail_damage += float(self.effect['dash_trail_damage'])
        
        if 'damage_immunity_threshold' in self.effect:
            player.damage_immunity_threshold = max(player.damage_immunity_threshold, 
                                                  float(self.effect['damage_immunity_threshold']))
        
        if 'berserk_threshold' in self.effect:
            player.berserk_threshold = float(self.effect['berserk_threshold'])
        if 'berserk_mult' in self.effect:
            player.berserk_mult = max(player.berserk_mult, float(self.effect['berserk_mult']))
        
        if 'heal_on_kill' in self.effect:
            player.heal_on_kill += float(self.effect['heal_on_kill'])
        
        # Player stat upgrades
        if 'max_health' in self.effect:
            health_bonus = float(self.effect['max_health'])
            player.stats.max_health += health_bonus
            player.stats.health += health_bonus  # Also heal
        
        if 'defense' in self.effect:
            player.stats.defense += float(self.effect['defense'])
        
        if 'speed' in self.effect:
            player.stats.speed += float(self.effect['speed'])
        
        if 'health_regen' in self.effect:
            player.health_regen += float(self.effect['health_regen'])
        
        if 'thorns' in self.effect:
            player.thorns_damage += float(self.effect['thorns'])
        
        if 'max_hp_mult' in self.effect:
            bonus = float(self.effect['max_hp_mult'])
            old_max = player.stats.max_health
            player.max_hp_mult += bonus
            new_max = old_max * (1 + bonus)
            health_diff = new_max - old_max
            player.stats.max_health = new_max
            player.stats.health += health_diff
        
        if 'damage_reduction' in self.effect:
            player.damage_reduction += float(self.effect['damage_reduction'])
        
        if 'low_hp_speed' in self.effect:
            player.low_hp_speed += float(self.effect['low_hp_speed'])
        if 'low_hp_threshold' in self.effect:
            player.low_hp_threshold = float(self.effect['low_hp_threshold'])
        
        # MAGE: Spell upgrades
        if 'spell_unlock' in self.effect:
            spell_type = self.effect['spell_unlock']
            # New spell REPLACES current spell (not added to list)
            player.current_spell = spell_type
            # Track which spells have been unlocked (for UI/info purposes)
            if not hasattr(player, 'unlocked_spells'):
                player.unlocked_spells = []
            if spell_type not in player.unlocked_spells:
                player.unlocked_spells.append(spell_type)
        
        if 'spell_damage_mult' in self.effect:
            player.spell_damage_mult *= float(self.effect['spell_damage_mult'])
        

        if 'spell_size_mult' in self.effect:
            player.spell_size_mult *= float(self.effect['spell_size_mult'])
        
        if 'max_mana' in self.effect:
            old_max = player.max_mana
            player.max_mana += float(self.effect['max_mana'])
            player.mana += player.max_mana - old_max
        
        if 'mana_regen' in self.effect:
            player.mana_regen += float(self.effect['mana_regen'])
        
        # BOMBER: Mine upgrades
        if 'mine_damage' in self.effect:
            player.mine_damage += float(self.effect['mine_damage'])
        
        if 'mine_radius' in self.effect:
            player.mine_radius += float(self.effect['mine_radius'])
        
        if 'mine_charges' in self.effect:
            player.max_mine_charges += int(self.effect['mine_charges'])
            player.mine_charges = player.max_mine_charges
        
        if 'mine_cooldown_reduction' in self.effect:
            player.mine_cooldown -= float(self.effect['mine_cooldown_reduction'])
        
        if 'mine_trigger_time' in self.effect:
            player.mine_trigger_time = max(0.5, player.mine_trigger_time + float(self.effect['mine_trigger_time']))
        
        if 'mine_clusters' in self.effect:
            player.mine_cluster_count = max(player.mine_cluster_count, int(self.effect['mine_clusters']))

@dataclass
class Item:
    """Item data structure"""
    name: str
    item_type: ItemType
    rarity: ItemRarity
    stats_modifier: Dict[str, float]
    description: str
    icon_color: Tuple[int, int, int]
    
    def apply_to_stats(self, stats: Stats):
        """Apply item effects to stats"""
        for stat, value in self.stats_modifier.items():
            if hasattr(stats, stat):
                current = getattr(stats, stat)
                setattr(stats, stat, current + value)

# =============================================================================
# VECTOR MATH
# =============================================================================

class Vec2:
    """2D Vector class for positions and directions"""
    def __init__(self, x: float = 0, y: float = 0):
        self.x = x
        self.y = y
    
    def __add__(self, other):
        return Vec2(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vec2(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vec2(self.x * scalar, self.y * scalar)
    
    def __truediv__(self, scalar):
        return Vec2(self.x / scalar, self.y / scalar)
    
    def length(self) -> float:
        return math.sqrt(self.x ** 2 + self.y ** 2)
    
    def normalize(self):
        """Return normalized vector"""
        length = self.length()
        if length == 0:
            return Vec2(0, 0)
        return Vec2(self.x / length, self.y / length)
    
    def distance_to(self, other) -> float:
        return (self - other).length()
    
    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)
    
    def to_int_tuple(self) -> Tuple[int, int]:
        return (int(self.x), int(self.y))
    
    def copy(self):
        return Vec2(self.x, self.y)

# =============================================================================
# PARTICLE SYSTEM
# =============================================================================

class Particle:
    """Individual particle for effects"""
    def __init__(self, pos: Vec2, velocity: Vec2, color: Tuple[int, int, int], 
                 lifetime: float, size: int = 4):
        self.pos = pos.copy()
        self.velocity = velocity
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size
    
    def update(self, dt: float):
        self.pos = self.pos + self.velocity * dt
        self.lifetime -= dt
        self.velocity = self.velocity * 0.95  # Friction
    
    def draw(self, screen, camera_offset: Vec2):
        if self.lifetime > 0:
            alpha = int(255 * (self.lifetime / self.max_lifetime))
            size = int(self.size * (self.lifetime / self.max_lifetime))
            pos = self.pos - camera_offset
            color = (*self.color, alpha)
            
            # Create surface with per-pixel alpha
            surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, color, (size, size), size)
            screen.blit(surf, (int(pos.x - size), int(pos.y - size)))

class ParticleSystem:
    """Manages all particles"""
    def __init__(self):
        self.particles: List[Particle] = []
    
    def emit(self, pos: Vec2, color: Tuple[int, int, int], count: int = 10, 
             speed: float = 100):
        """Emit a burst of particles"""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            vel = Vec2(math.cos(angle), math.sin(angle)) * random.uniform(speed * 0.5, speed)
            lifetime = random.uniform(0.3, 0.8)
            self.particles.append(Particle(pos.copy(), vel, color, lifetime))
    
    def update(self, dt: float):
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.lifetime > 0]
    
    def draw(self, screen, camera_offset: Vec2):
        for particle in self.particles:
            particle.draw(screen, camera_offset)

# =============================================================================
# DUNGEON GENERATION (BSP Algorithm)
# =============================================================================

class Room:
    """Rectangular room in the dungeon"""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.center_x = x + width // 2
        self.center_y = y + height // 2
    
    def intersects(self, other) -> bool:
        """Check if this room intersects with another"""
        return (self.x < other.x + other.width and
                self.x + self.width > other.x and
                self.y < other.y + other.height and
                self.y + self.height > other.y)

class DungeonGenerator:
    """Generates dungeons using Binary Space Partitioning"""
    def __init__(self, width: int, height: int, seed: Optional[int] = None):
        self.width = width
        self.height = height
        self.rooms: List[Room] = []
        self.tiles = [[1 for _ in range(width)] for _ in range(height)]  # 1 = wall, 0 = floor
        
        if seed is not None:
            random.seed(seed)
    
    def generate(self) -> Tuple[List[Room], List[List[int]]]:
        """Generate the dungeon"""
        # Create rooms using BSP
        self._bsp_split(0, 0, self.width, self.height, 0)
        
        # Ensure we have at least 2 rooms
        if len(self.rooms) < 2:
            # Fallback: create rooms manually
            self.rooms.clear()
            # Create a starting room
            self.rooms.append(Room(10, 10, 8, 8))
            # Create an ending room
            self.rooms.append(Room(self.width - 20, self.height - 20, 8, 8))
            # Create a few more rooms
            for _ in range(5):
                x = random.randint(5, self.width - 15)
                y = random.randint(5, self.height - 15)
                self.rooms.append(Room(x, y, 8, 8))
        
        # Connect rooms with corridors - use multiple strategies for better connectivity
        # Strategy 1: Connect each room to the next (linear chain)
        for i in range(len(self.rooms) - 1):
            self._create_corridor(self.rooms[i], self.rooms[i + 1])
        
        # Strategy 2: Connect some rooms to nearby rooms (add loops to prevent dead ends)
        for i, room in enumerate(self.rooms):
            # Find nearby rooms
            nearby_rooms = []
            for j, other_room in enumerate(self.rooms):
                if i != j:
                    dist = math.sqrt((room.center_x - other_room.center_x) ** 2 + 
                                   (room.center_y - other_room.center_y) ** 2)
                    if dist < 30:  # Close enough to connect
                        nearby_rooms.append((dist, j, other_room))
            
            # Connect to 1-2 nearby rooms (creates redundant paths)
            nearby_rooms.sort()
            connections = min(2, len(nearby_rooms))
            for k in range(connections):
                if random.random() < 0.6:  # 60% chance to create extra connection
                    self._create_corridor(room, nearby_rooms[k][2])
        
        # Carve rooms into the tile map
        for room in self.rooms:
            for x in range(room.x, room.x + room.width):
                for y in range(room.y, room.y + room.height):
                    if 0 <= x < self.width and 0 <= y < self.height:
                        self.tiles[y][x] = 0
        
        # Verify connectivity: ensure spawn can reach exit
        spawn_room = self.rooms[0]
        exit_room = self.rooms[-1]
        
        if not self._is_connected(spawn_room.center_x, spawn_room.center_y, 
                                   exit_room.center_x, exit_room.center_y):
            # Not connected! Force a direct corridor between them
            self._create_corridor(spawn_room, exit_room)
        
        return self.rooms, self.tiles
    
    def _is_connected(self, x1: int, y1: int, x2: int, y2: int) -> bool:
        """Check if two points are connected using flood fill"""
        visited = set()
        queue = [(x1, y1)]
        target = (x2, y2)
        
        # Flood fill to check connectivity
        while queue:
            x, y = queue.pop(0)
            
            if (x, y) == target:
                return True
            
            if (x, y) in visited:
                continue
            
            visited.add((x, y))
            
            # Check all 4 directions
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    if self.tiles[ny][nx] == 0 and (nx, ny) not in visited:
                        queue.append((nx, ny))
            
            # Prevent infinite loops
            if len(visited) > self.width * self.height:
                break
        
        return False
    
    def _bsp_split(self, x: int, y: int, width: int, height: int, depth: int):
        """Recursively split space and create rooms"""
        MAX_DEPTH = 4
        MIN_ROOM_SIZE = 6
        MIN_SPLIT_SIZE = MIN_ROOM_SIZE * 2 + 2  # Minimum size needed to split
        
        # Check if space is too small to create a room
        if width < MIN_ROOM_SIZE + 2 or height < MIN_ROOM_SIZE + 2:
            return  # Skip this space
        
        if depth >= MAX_DEPTH or (width < MIN_SPLIT_SIZE and height < MIN_SPLIT_SIZE):
            # Create a room
            max_room_width = min(width - 2, 12)
            max_room_height = min(height - 2, 12)
            
            # Ensure we have valid room dimensions
            if max_room_width < MIN_ROOM_SIZE or max_room_height < MIN_ROOM_SIZE:
                return  # Skip if can't make valid room
            
            room_width = random.randint(MIN_ROOM_SIZE, max_room_width)
            room_height = random.randint(MIN_ROOM_SIZE, max_room_height)
            
            # Calculate room position with bounds checking
            max_x_offset = max(1, width - room_width - 1)
            max_y_offset = max(1, height - room_height - 1)
            
            room_x = x + random.randint(1, max_x_offset)
            room_y = y + random.randint(1, max_y_offset)
            
            self.rooms.append(Room(room_x, room_y, room_width, room_height))
            return
        
        # Decide split direction
        split_horizontally = False
        split_vertically = False
        
        if width >= MIN_SPLIT_SIZE and height >= MIN_SPLIT_SIZE:
            # Can split either way, choose based on aspect ratio
            split_vertically = width > height
        elif width >= MIN_SPLIT_SIZE:
            split_vertically = True
        elif height >= MIN_SPLIT_SIZE:
            split_horizontally = True
        else:
            # Can't split, create room
            max_room_width = min(width - 2, 12)
            max_room_height = min(height - 2, 12)
            
            if max_room_width >= MIN_ROOM_SIZE and max_room_height >= MIN_ROOM_SIZE:
                room_width = random.randint(MIN_ROOM_SIZE, max_room_width)
                room_height = random.randint(MIN_ROOM_SIZE, max_room_height)
                room_x = x + random.randint(1, max(1, width - room_width - 1))
                room_y = y + random.randint(1, max(1, height - room_height - 1))
                self.rooms.append(Room(room_x, room_y, room_width, room_height))
            return
        
        # Perform split
        if split_vertically:
            # Split vertically (left/right)
            min_split = MIN_ROOM_SIZE + 1
            max_split = width - MIN_ROOM_SIZE - 1
            if min_split < max_split:
                split_pos = random.randint(min_split, max_split)
                self._bsp_split(x, y, split_pos, height, depth + 1)
                self._bsp_split(x + split_pos, y, width - split_pos, height, depth + 1)
            else:
                # Can't split properly, create room
                self._create_room_in_space(x, y, width, height)
        elif split_horizontally:
            # Split horizontally (top/bottom)
            min_split = MIN_ROOM_SIZE + 1
            max_split = height - MIN_ROOM_SIZE - 1
            if min_split < max_split:
                split_pos = random.randint(min_split, max_split)
                self._bsp_split(x, y, width, split_pos, depth + 1)
                self._bsp_split(x, y + split_pos, width, height - split_pos, depth + 1)
            else:
                # Can't split properly, create room
                self._create_room_in_space(x, y, width, height)
    
    def _create_room_in_space(self, x: int, y: int, width: int, height: int):
        """Helper to create a room in the given space"""
        MIN_ROOM_SIZE = 6
        max_room_width = min(width - 2, 12)
        max_room_height = min(height - 2, 12)
        
        if max_room_width >= MIN_ROOM_SIZE and max_room_height >= MIN_ROOM_SIZE:
            room_width = random.randint(MIN_ROOM_SIZE, max_room_width)
            room_height = random.randint(MIN_ROOM_SIZE, max_room_height)
            room_x = x + random.randint(1, max(1, width - room_width - 1))
            room_y = y + random.randint(1, max(1, height - room_height - 1))
            self.rooms.append(Room(room_x, room_y, room_width, room_height))
    
    def _create_corridor(self, room1: Room, room2: Room):
        """Create an L-shaped corridor between two rooms"""
        x1, y1 = room1.center_x, room1.center_y
        x2, y2 = room2.center_x, room2.center_y
        
        # Choose random corner point
        if random.random() > 0.5:
            corner_x, corner_y = x2, y1
        else:
            corner_x, corner_y = x1, y2
        
        # Carve horizontal segment (made wider for better connectivity)
        for x in range(min(x1, corner_x), max(x1, corner_x) + 1):
            if 0 <= x < self.width:
                for dy in range(-1, 2):  # 3 tiles wide
                    ny = y1 + dy
                    if 0 <= ny < self.height:
                        self.tiles[ny][x] = 0
        
        # Carve vertical segment (made wider for better connectivity)
        for y in range(min(y1, y2), max(y1, y2) + 1):
            if 0 <= y < self.height:
                for dx in range(-1, 2):  # 3 tiles wide
                    nx = corner_x + dx
                    if 0 <= nx < self.width:
                        self.tiles[y][nx] = 0

# =============================================================================
# ENTITY BASE CLASS
# =============================================================================

class Entity:
    """Base class for all game entities"""
    def __init__(self, pos: Vec2, size: float, color: Tuple[int, int, int]):
        self.pos = pos
        self.size = size
        self.color = color
        self.velocity = Vec2(0, 0)
        self.alive = True
    
    def update(self, dt: float, dungeon: 'Dungeon'):
        """Update entity logic"""
        pass
    
    def draw(self, screen, camera_offset: Vec2):
        """Draw the entity"""
        pos = self.pos - camera_offset
        pygame.draw.circle(screen, self.color, pos.to_int_tuple(), int(self.size))
    
    def get_rect(self) -> pygame.Rect:
        """Get collision rectangle"""
        return pygame.Rect(self.pos.x - self.size, self.pos.y - self.size,
                          self.size * 2, self.size * 2)
    
    def collides_with(self, other: 'Entity') -> bool:
        """Check collision with another entity"""
        distance = self.pos.distance_to(other.pos)
        return distance < (self.size + other.size)

# =============================================================================
# BLACK HOLE
# =============================================================================

class BlackHole(Entity):
    """Black hole that pulls enemies towards it"""
    def __init__(self, pos: Vec2, radius: float, duration: float = 3.0):
        super().__init__(pos, radius, (50, 0, 100))
        self.pull_radius = radius
        self.pull_strength = 300  # Pixels per second pull force
        self.lifetime = duration
        self.damage_per_second = 10
        self.animation_time = 0
    
    def update(self, dt: float):
        """Update black hole lifetime and animation"""
        self.lifetime -= dt
        self.animation_time += dt
        
        if self.lifetime <= 0:
            self.alive = False
    
    def pull_enemy(self, enemy: 'Enemy', dt: float):
        """Apply gravitational pull to enemy"""
        distance = self.pos.distance_to(enemy.pos)
        
        if distance < self.pull_radius and distance > 5:
            # Pull force increases as enemy gets closer
            pull_force = self.pull_strength * (1 - distance / self.pull_radius)
            direction = (self.pos - enemy.pos).normalize()
            
            # Apply pull as velocity modification
            pull_velocity = direction * pull_force * dt
            enemy.pos = enemy.pos + pull_velocity
    
    def draw(self, screen, camera_offset: Vec2):
        """Draw black hole with swirling animation"""
        pos = self.pos - camera_offset
        
        # Pulsing outer ring
        pulse = abs(math.sin(self.animation_time * 3)) * 0.2 + 0.8
        outer_radius = int(self.pull_radius * pulse)
        
        # Draw multiple rings for depth
        for i in range(5):
            radius = int(outer_radius * (1 - i * 0.15))
            alpha = int(150 * (1 - i * 0.2))
            color = (50 + i * 20, 0, 100 + i * 20)
            pygame.draw.circle(screen, color, pos.to_int_tuple(), radius, 2)
        
        # Dark center
        center_radius = int(self.size * 0.4)
        pygame.draw.circle(screen, (10, 0, 30), pos.to_int_tuple(), center_radius)
        
        # Swirling particles effect
        for i in range(8):
            angle = (self.animation_time * 2 + i * math.pi / 4) % (2 * math.pi)
            dist = self.pull_radius * 0.7
            particle_x = int(pos.x + math.cos(angle) * dist)
            particle_y = int(pos.y + math.sin(angle) * dist)
            particle_size = 2 + int(abs(math.sin(angle + self.animation_time)) * 2)
            pygame.draw.circle(screen, (100, 50, 150), (particle_x, particle_y), particle_size)

# =============================================================================
# PROJECTILE
# =============================================================================

class Projectile(Entity):
    """Projectile fired by player or enemies"""
    def __init__(self, pos: Vec2, direction: Vec2, speed: float, damage: float,
                 color: Tuple[int, int, int], owner_is_player: bool, 
                 size: float = 4, pierce: bool = False):
        super().__init__(pos, size, color)
        self.velocity = direction.normalize() * speed
        self.damage = damage
        self.owner_is_player = owner_is_player
        self.lifetime = 3.0  # Seconds
        self.pierce = pierce
        self.hit_entities = set()  # Track what we've hit for pierce
        
        # Special effects (set by player when firing)
        self.explosion_radius = 0
        self.explosion_damage_mult = 0
        self.homing_strength = 0
        self.chain_count = 0
        self.chain_damage_mult = 0
        self.ricochet_count = 0
        self.ricochets_remaining = 0
        
        # Black hole effect
        self.creates_blackhole = False
        self.blackhole_radius = 0
    
    def update(self, dt: float, dungeon: 'Dungeon'):
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            return
        
        # Move projectile
        new_pos = self.pos + self.velocity * dt
        
        # Check wall collision
        tile_x = int(new_pos.x // TILE_SIZE)
        tile_y = int(new_pos.y // TILE_SIZE)
        
        if dungeon.is_wall(tile_x, tile_y):
            # Ricochet if available
            if self.ricochets_remaining > 0:
                # Determine which axis hit the wall
                old_tile_x = int(self.pos.x // TILE_SIZE)
                old_tile_y = int(self.pos.y // TILE_SIZE)
                
                # Check if X or Y changed to determine bounce direction
                if tile_x != old_tile_x:
                    # Hit vertical wall - reflect X velocity
                    self.velocity.x *= -1
                if tile_y != old_tile_y:
                    # Hit horizontal wall - reflect Y velocity
                    self.velocity.y *= -1
                
                self.ricochets_remaining -= 1
                # Move away from wall slightly
                self.pos = self.pos + self.velocity * dt * 2
            else:
                self.alive = False
            return
        
        self.pos = new_pos
    
    def apply_homing(self, target: Vec2, dt: float):
        """Apply homing behavior towards target"""
        if self.homing_strength > 0:
            to_target = (target - self.pos).normalize()
            # Blend current velocity with target direction
            current_dir = self.velocity.normalize()
            new_dir = Vec2(
                current_dir.x * (1 - self.homing_strength) + to_target.x * self.homing_strength,
                current_dir.y * (1 - self.homing_strength) + to_target.y * self.homing_strength
            ).normalize()
            speed = self.velocity.length()
            self.velocity = new_dir * speed

# =============================================================================
# PLAYER
# =============================================================================

class Player(Entity):
    """Player character"""
    def __init__(self, pos: Vec2, player_class: PlayerClass = PlayerClass.SCOUT):
        super().__init__(pos, 12, COLOR_PLAYER)

        self.player_class = player_class
        
        # Class-specific base stats
        if player_class == PlayerClass.SCOUT:
            base_damage = 15
            base_attack_speed = 1.0
            self.color = (100, 200, 255)
        elif player_class == PlayerClass.MAGE:
            base_damage = 18
            base_attack_speed = 0.8
            self.color = (200, 100, 255)
        elif player_class == PlayerClass.BOMBER:
            base_damage = 25
            base_attack_speed = 0.5
            self.color = (255, 150, 50)
        else:
            base_damage = 15
            base_attack_speed = 1.0
            self.color = COLOR_PLAYER

        self.stats = Stats(
            max_health=100,
            health=100,
            damage=base_damage,
            defense=0,
            speed=200,
            attack_speed=base_attack_speed
        )
        self.items: List[Item] = []
        self.upgrades: List[Upgrade] = []
        self.attack_cooldown = 0
        
        # Dash system with charges
        self.max_dash_charges = 1
        self.dash_charges = 1
        self.dash_base_cooldown = 2.0
        self.dash_cooldown = 0
        self.dash_duration = 0
        self.invulnerable_time = 0
        self.invuln_duration_bonus = 0
        self.dash_damage = 0  # Damage dealt when dashing through enemies
        
        # Weapon modifiers
        self.projectile_count = 1
        self.projectile_pierce = False
        self.projectile_size = 4
        self.projectile_speed_mult = 1.0
        
        # Critical strike
        self.crit_chance = 0
        self.crit_multiplier = 1.0
        
        # Explosive/AOE
        self.explosion_radius = 0
        self.explosion_damage = 0
        
        # Homing projectiles
        self.homing_strength = 0
        
        # Chain lightning
        self.chain_count = 0
        self.chain_damage = 0
        
        # Ricochet
        self.ricochet_count = 0
        
        # Spread angle
        self.spread_angle = 0.3  # Base spread angle for multi-shot
        
        # Spiral shot
        self.spiral_shot = False
        
        # Black hole
        self.blackhole_chance = 0
        self.blackhole_radius = 0
        
        # Player abilities
        self.lifesteal = 0  # Percentage of damage healed
        self.health_regen = 0  # Health per second
        self.thorns_damage = 0  # Damage reflected to attackers
        self.dodge_chance = 0  # Chance to avoid damage
        self.retaliation_damage = 0  # Damage dealt when hit
        self.dash_trail_damage = 0
        
        # MAGE-SPECIFIC
        self.unlocked_spells = []
        self.current_spell = None
        self.spell_damage_mult = 1.0
        self.spell_size_mult = 1.0
        self.spell_duration_mult = 1.0
        self.max_mana = 100 if player_class == PlayerClass.MAGE else 0
        self.mana = 100 if player_class == PlayerClass.MAGE else 0
        self.mana_regen = 10 if player_class == PlayerClass.MAGE else 0
        
        # Spell-specific upgrades (only apply to current spell)
        self.spell_projectile_count = 1  # For missile-type spells
        self.spell_chain_count = 0  # For chain spells
        self.spell_pierce = False  # Does spell pierce
        self.spell_explosion_mult = 1.0  # Explosion size multiplier
        self.spell_cast_speed_mult = 1.0  # Projectile speed
        self.spell_lifesteal = 0.0  # Lifesteal from spells
        self.spell_crit_chance = 0.0  # Spell crit chance
        self.spell_crit_mult = 2.0  # Spell crit multiplier
        self.spell_mana_cost_mult = 1.0  # Mana cost multiplier
        self.spell_range_mult = 1.0  # Range/distance multiplier
        
        # BOMBER-SPECIFIC
        self.mine_damage = 50 if player_class == PlayerClass.BOMBER else 0
        self.mine_radius = 80 if player_class == PlayerClass.BOMBER else 0
        self.mine_cooldown = 1.5 if player_class == PlayerClass.BOMBER else 0
        self.mine_timer = 0
        self.max_mine_charges = 1 if player_class == PlayerClass.BOMBER else 0
        self.mine_charges = 1 if player_class == PlayerClass.BOMBER else 0
        self.mine_charge_timer = 0
        self.mine_trigger_time = 3.0 if player_class == PlayerClass.BOMBER else 0
        self.mine_cluster_count = 1 if player_class == PlayerClass.BOMBER else 1
        self.mine_chain_reaction = False
        self.mine_stun_duration = 0
  # Damage from dash trail
        self.damage_immunity_threshold = 0  # Ignore damage below this
        self.berserk_threshold = 0  # HP% to trigger berserk
        self.berserk_mult = 1.0  # Damage multiplier when berserk
        self.heal_on_kill = 0  # HP healed per kill
        
        # Player stat modifiers
        self.max_hp_mult = 1.0  # Multiplier to max HP
        self.damage_reduction = 0  # Percentage damage reduction
        self.low_hp_speed = 0  # Bonus speed at low HP
        self.low_hp_threshold = 0  # HP% threshold for low HP bonuses
        
        # Stats
        self.kills = 0
        self.items_collected = 0
        self.damage_dealt = 0
        self.damage_taken = 0
        self.regen_timer = 0
    
    def update(self, dt: float, dungeon: 'Dungeon'):
        # Update cooldowns
        self.attack_cooldown = max(0, self.attack_cooldown - dt)
        self.dash_cooldown = max(0, self.dash_cooldown - dt)
        self.dash_duration = max(0, self.dash_duration - dt)
        self.invulnerable_time = max(0, self.invulnerable_time - dt)
        
        # Recharge dash (Scout only)
        if self.player_class == PlayerClass.SCOUT:
            if self.dash_cooldown == 0 and self.dash_charges < self.max_dash_charges:
                self.dash_charges += 1
                self.dash_cooldown = self.dash_base_cooldown
        
        # Mage: Mana regeneration
        if self.player_class == PlayerClass.MAGE:
            if self.mana < self.max_mana:
                self.mana = min(self.max_mana, self.mana + self.mana_regen * dt)
        
        # Bomber: Recharge mines
        if self.player_class == PlayerClass.BOMBER:
            if self.mine_timer > 0:
                self.mine_timer = max(0, self.mine_timer - dt)
            if self.mine_charges < self.max_mine_charges:
                self.mine_charge_timer += dt
                if self.mine_charge_timer >= self.mine_cooldown:
                    self.mine_charges += 1
                    self.mine_charge_timer = 0
        
        # Health regeneration
        if self.health_regen > 0:
            self.regen_timer += dt
            if self.regen_timer >= 1.0:
                self.stats.heal(self.health_regen)
                self.regen_timer = 0
    
    def move(self, direction: Vec2, dt: float, dungeon: 'Dungeon'):
        """Move player with collision detection"""
        if direction.length() == 0:
            return
        
        # Calculate effective speed
        effective_speed = self.stats.speed
        
        # Low HP speed bonus
        if self.low_hp_speed > 0 and self.low_hp_threshold > 0:
            health_pct = self.stats.health / self.stats.max_health
            if health_pct <= self.low_hp_threshold:
                effective_speed += self.low_hp_speed
        
        # Dash speed boost
        speed_mult = 3.0 if self.dash_duration > 0 else 1.0
        move = direction.normalize() * effective_speed * speed_mult * dt
        
        # X-axis movement
        new_x = self.pos.x + move.x
        if not dungeon.is_wall(int(new_x // TILE_SIZE), int(self.pos.y // TILE_SIZE)):
            self.pos.x = new_x
        
        # Y-axis movement
        new_y = self.pos.y + move.y
        if not dungeon.is_wall(int(self.pos.x // TILE_SIZE), int(new_y // TILE_SIZE)):
            self.pos.y = new_y
    
    def attack(self, target_pos: Vec2) -> List[Projectile]:
        """Fire projectile(s) towards target"""
        if self.attack_cooldown > 0:
            return []
        
        direction = target_pos - self.pos
        self.attack_cooldown = self.stats.attack_speed
        
        # Calculate damage with berserk bonus
        damage = self.stats.damage
        if self.berserk_threshold > 0:
            health_pct = self.stats.health / self.stats.max_health
            if health_pct <= self.berserk_threshold:
                damage *= self.berserk_mult
        
        # Critical strike check
        if self.crit_chance > 0 and random.random() < self.crit_chance:
            damage *= self.crit_multiplier
        
        projectiles = []
        
        if self.projectile_count == 1:
            # Single projectile
            proj = Projectile(self.pos.copy(), direction, 600 * self.projectile_speed_mult, 
                            damage, (150, 200, 255), True, self.projectile_size, 
                            self.projectile_pierce)
            proj.explosion_radius = self.explosion_radius
            proj.explosion_damage_mult = self.explosion_damage
            proj.homing_strength = self.homing_strength
            proj.chain_count = self.chain_count
            proj.chain_damage_mult = self.chain_damage
            proj.ricochets_remaining = self.ricochet_count
            
            # Check for black hole creation (chance-based)
            if self.blackhole_chance > 0 and random.random() < self.blackhole_chance:
                proj.creates_blackhole = True
                proj.blackhole_radius = self.blackhole_radius
            
            projectiles.append(proj)
        else:
            # Multiple projectiles in a spread
            base_angle = math.atan2(direction.y, direction.x)
            spread = self.spread_angle  # Use player's spread angle
            
            for i in range(self.projectile_count):
                offset = (i - (self.projectile_count - 1) / 2) * spread / max(1, self.projectile_count - 1)
                angle = base_angle + offset
                proj_dir = Vec2(math.cos(angle), math.sin(angle))
                
                proj = Projectile(self.pos.copy(), proj_dir, 600 * self.projectile_speed_mult, 
                                damage, (150, 200, 255), True, self.projectile_size, 
                                self.projectile_pierce)
                proj.explosion_radius = self.explosion_radius
                proj.explosion_damage_mult = self.explosion_damage
                proj.homing_strength = self.homing_strength
                proj.chain_count = self.chain_count
                proj.chain_damage_mult = self.chain_damage
                proj.ricochets_remaining = self.ricochet_count
                
                # Check for black hole creation (chance-based)
                if self.blackhole_chance > 0 and random.random() < self.blackhole_chance:
                    proj.creates_blackhole = True
                    proj.blackhole_radius = self.blackhole_radius
                
                projectiles.append(proj)
        
        return projectiles
    
    def dash(self):
        """Activate dash ability (Scout only)"""
        if self.player_class != PlayerClass.SCOUT:
            return False
        if self.dash_charges <= 0:
            return False
        
        self.dash_charges -= 1
        if self.dash_charges == 0:
            self.dash_cooldown = self.dash_base_cooldown
        
        self.dash_duration = 0.2
        self.invulnerable_time = 0.2 + self.invuln_duration_bonus
        return True
    
    def use_ability(self):
        """Use class-specific ability - returns True if ability was used"""
        if self.player_class == PlayerClass.SCOUT:
            return self.dash()
        elif self.player_class == PlayerClass.MAGE:
            return self.cast_spell()
        elif self.player_class == PlayerClass.BOMBER:
            return self.place_mine()
        return False
    
    def cast_spell(self):
        """Cast current spell (Mage only) - returns mana cost if successful, 0 if failed"""
        if self.player_class != PlayerClass.MAGE:
            return 0
        if self.current_spell is None:
            return 0
        
        # Calculate mana cost based on spell type
        mana_costs = {
            SpellType.FIREBALL: 15,
            SpellType.ICE_SHARD: 12,
            SpellType.LIGHTNING_BOLT: 25,
            SpellType.METEOR: 35,
            SpellType.FROST_NOVA: 30,
            SpellType.CHAIN_LIGHTNING: 40,
            SpellType.ARCANE_MISSILES: 20,
            SpellType.FLAME_WAVE: 18,
            SpellType.TELEPORT: 25,
            SpellType.TIME_STOP: 50,
            SpellType.POISON_CLOUD: 20,
            SpellType.VOID_ZONE: 25,
            SpellType.HEAL: 40,
            SpellType.WIND_BLAST: 15,
            SpellType.GRAVITY_WELL: 30,
            SpellType.ARCANE_EXPLOSION: 45,
            SpellType.METEOR_SHOWER: 60,
            SpellType.THUNDER_STORM: 50,
            SpellType.INFERNO: 55,
            SpellType.BLIZZARD: 50,
            SpellType.DEATH_RAY: 35,
        }
        
        base_cost = mana_costs.get(self.current_spell, 20)
        actual_cost = base_cost * self.spell_mana_cost_mult
        
        # Check if player has enough mana
        if self.mana < actual_cost:
            return 0  # Not enough mana
        
        # Consume mana
        self.mana -= actual_cost
        return actual_cost
    
    def place_mine(self):
        """Place a mine (Bomber only)"""
        if self.player_class != PlayerClass.BOMBER:
            return False
        if self.mine_charges <= 0:
            return False
        if self.mine_timer > 0:
            return False
        
        self.mine_charges -= 1
        self.mine_timer = self.mine_cooldown
        return True
    
    def take_damage(self, amount: float, particles: ParticleSystem, attacker: Optional['Enemy'] = None) -> float:
        """Take damage if not invulnerable"""
        if self.invulnerable_time > 0:
            return 0
        
        # Dodge check
        if self.dodge_chance > 0 and random.random() < self.dodge_chance:
            particles.emit(self.pos, (255, 255, 100), 10, 100)
            return 0
        
        # Damage immunity threshold
        if self.damage_immunity_threshold > 0 and amount < self.damage_immunity_threshold:
            return 0
        
        # Damage reduction percentage
        if self.damage_reduction > 0:
            amount *= (1 - self.damage_reduction)
        
        actual_damage = self.stats.take_damage(amount)
        self.damage_taken += actual_damage
        self.invulnerable_time = 0.5 + self.invuln_duration_bonus
        
        # Emit particles
        particles.emit(self.pos, (255, 100, 100), 15, 150)
        
        # Thorns damage
        if self.thorns_damage > 0 and attacker:
            attacker.take_damage(self.thorns_damage, particles, self.pos)
        
        # Retaliation damage
        if self.retaliation_damage > 0 and attacker:
            attacker.take_damage(self.retaliation_damage, particles, self.pos)
        
        return actual_damage
    
    def pickup_item(self, item: Item):
        """Pickup and apply item"""
        self.items.append(item)
        self.items_collected += 1
        item.apply_to_stats(self.stats)
        
        # Heal on pickup if health item
        if "max_health" in item.stats_modifier:
            self.stats.health = self.stats.max_health
    
    def draw(self, screen, camera_offset: Vec2):
        pos = self.pos - camera_offset
        
        # Spawn immunity visual (blue pulsing shield) - 3 seconds
        if self.invulnerable_time > 2.0:
            spawn_immunity_time = self.invulnerable_time - 0.5
            pulse = abs(math.sin(spawn_immunity_time * 5)) * 0.3 + 0.7
            shield_radius = int(self.size + 8 * pulse)
            shield_color = (100, 200, 255)
            pygame.draw.circle(screen, shield_color, pos.to_int_tuple(), shield_radius, 3)
            
            # Draw countdown text
            countdown = int(spawn_immunity_time) + 1
            font = pygame.font.Font(None, 28)
            text = font.render(f"{countdown}", True, (150, 220, 255))
            text_rect = text.get_rect(center=(int(pos.x), int(pos.y - self.size - 25)))
            screen.blit(text, text_rect)
            color = self.color
        # Regular invulnerability flash (after taking damage)
        elif self.invulnerable_time > 0 and int(self.invulnerable_time * 20) % 2:
            color = (255, 255, 255)
        else:
            color = self.color
        pygame.draw.circle(screen, color, pos.to_int_tuple(), int(self.size))
        
        # Draw direction indicator
        mouse_pos = Vec2(*pygame.mouse.get_pos())
        world_mouse = mouse_pos + camera_offset
        direction = (world_mouse - self.pos).normalize()
        indicator_pos = self.pos + direction * (self.size + 5)
        indicator_screen = indicator_pos - camera_offset
        pygame.draw.circle(screen, (255, 255, 255), indicator_screen.to_int_tuple(), 3)

# =============================================================================
# ENEMY AI
# =============================================================================

class Enemy(Entity):
    """Base enemy class"""
    def __init__(self, pos: Vec2, enemy_type: EnemyType, floor_number: int):
        color = {
            EnemyType.BASIC: COLOR_ENEMY_BASIC,
            EnemyType.RANGED: COLOR_ENEMY_RANGED,
            EnemyType.ELITE: COLOR_ENEMY_ELITE,
            EnemyType.BOSS: COLOR_ENEMY_BOSS,
            EnemyType.TANK: (100, 100, 150),  # Blue-gray
            EnemyType.SNIPER: (255, 100, 255),  # Pink
            EnemyType.SUMMONER: (150, 255, 150),  # Light green
            EnemyType.CHARGER: (255, 200, 0),  # Yellow
            EnemyType.SPLITTER: (200, 100, 150),  # Purple-pink
            EnemyType.TELEPORTER: (100, 255, 255),  # Cyan
            EnemyType.SHIELDER: (200, 200, 255),  # Light blue
            EnemyType.BERSERKER: (255, 50, 0)  # Bright red
        }[enemy_type]
        
        size = {
            EnemyType.BASIC: 10,
            EnemyType.RANGED: 8,
            EnemyType.ELITE: 14,
            EnemyType.BOSS: 20,
            EnemyType.TANK: 16,
            EnemyType.SNIPER: 7,
            EnemyType.SUMMONER: 12,
            EnemyType.CHARGER: 11,
            EnemyType.SPLITTER: 9,
            EnemyType.TELEPORTER: 10,
            EnemyType.SHIELDER: 13,
            EnemyType.BERSERKER: 12
        }[enemy_type]
        
        super().__init__(pos, size, color)
        
        self.enemy_type = enemy_type
        self.floor_number = floor_number
        
        # More reasonable scaling - was way too brutal
        base_scale = 1 + (floor_number - 1) * 0.3  # Reduced from 0.5
        
        # Gentler late game scaling
        if floor_number > 5:
            late_scale = 1 + (floor_number - 5) * 0.35  # Reduced from 0.6
        else:
            late_scale = 1.0
        
        # Still challenging but not impossible after floor 10
        if floor_number > 10:
            ultra_scale = 1 + (floor_number - 10) * 0.4  # Reduced from 0.8
        else:
            ultra_scale = 1.0
        
        # Endgame difficulty after floor 15
        if floor_number > 15:
            nightmare_scale = 1 + (floor_number - 15) * 0.6  # Reduced from 1.2
        else:
            nightmare_scale = 1.0
        
        total_scale = base_scale * late_scale * ultra_scale * nightmare_scale
        
        base_stats = {
            EnemyType.BASIC: Stats(30, 30, 10, 0, 100, 1.0),
            EnemyType.RANGED: Stats(20, 20, 8, 0, 80, 2.0),
            EnemyType.ELITE: Stats(60, 60, 15, 2, 120, 0.8),
            EnemyType.BOSS: Stats(200, 200, 25, 5, 80, 0.5),
            EnemyType.TANK: Stats(100, 100, 12, 8, 60, 1.5),
            EnemyType.SNIPER: Stats(15, 15, 20, 0, 50, 3.0),
            EnemyType.SUMMONER: Stats(40, 40, 5, 1, 70, 4.0),
            EnemyType.CHARGER: Stats(35, 35, 18, 0, 150, 2.0),
            EnemyType.SPLITTER: Stats(25, 25, 8, 0, 90, 1.2),
            EnemyType.TELEPORTER: Stats(30, 30, 12, 0, 100, 1.5),
            EnemyType.SHIELDER: Stats(50, 50, 10, 5, 70, 1.8),
            EnemyType.BERSERKER: Stats(40, 40, 20, 0, 130, 0.6)
        }
        
        base = base_stats[enemy_type]
        self.stats = Stats(
            max_health=base.max_health * total_scale,
            health=base.health * total_scale,
            damage=base.damage * total_scale,
            defense=base.defense * total_scale,
            speed=base.speed,
            attack_speed=base.attack_speed
        )
        
        self.target: Optional[Vec2] = None
        self.attack_cooldown = 0
        self.ai_state = "idle"
        self.state_timer = 0
        self.knockback = Vec2(0, 0)
        
        # Special abilities
        self.teleport_cooldown = 0
        self.summon_cooldown = 0
        self.charge_cooldown = 0
        self.shield_active = False
        self.shield_cooldown = 0
        self.split_on_death = (enemy_type == EnemyType.SPLITTER)
        self.has_split = False
        self.rage_threshold = 0.3  # Berserker enrages below 30% HP
    
    def update(self, dt: float, dungeon: 'Dungeon'):
        self.attack_cooldown = max(0, self.attack_cooldown - dt)
        self.state_timer -= dt
        self.teleport_cooldown = max(0, self.teleport_cooldown - dt)
        self.summon_cooldown = max(0, self.summon_cooldown - dt)
        self.charge_cooldown = max(0, self.charge_cooldown - dt)
        self.shield_cooldown = max(0, self.shield_cooldown - dt)
        
        # Shield recharge for shielder
        if self.enemy_type == EnemyType.SHIELDER and self.shield_cooldown == 0 and not self.shield_active:
            self.shield_active = True
        
        # Apply knockback with wall collision
        if self.knockback.length() > 0:
            new_pos = self.pos + self.knockback * dt
            
            # Check wall collision for knockback
            tile_x = int(new_pos.x // TILE_SIZE)
            tile_y = int(new_pos.y // TILE_SIZE)
            
            # Only apply knockback if not hitting a wall
            if not dungeon.is_wall(tile_x, tile_y):
                self.pos = new_pos
            else:
                # Stop knockback if hitting wall
                self.knockback = Vec2(0, 0)
            
            self.knockback = self.knockback * 0.9
            if self.knockback.length() < 10:
                self.knockback = Vec2(0, 0)
    
    def update_ai(self, player: Player, dt: float, dungeon: 'Dungeon') -> Optional[Projectile]:
        """Update AI behavior - returns projectile if enemy attacks"""
        distance_to_player = self.pos.distance_to(player.pos)
        
        if self.enemy_type == EnemyType.BASIC:
            return self._ai_melee(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.RANGED:
            return self._ai_ranged(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.ELITE:
            return self._ai_elite(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.BOSS:
            return self._ai_boss(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.TANK:
            return self._ai_tank(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.SNIPER:
            return self._ai_sniper(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.SUMMONER:
            return self._ai_summoner(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.CHARGER:
            return self._ai_charger(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.SPLITTER:
            return self._ai_splitter(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.TELEPORTER:
            return self._ai_teleporter(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.SHIELDER:
            return self._ai_shielder(player, dt, dungeon, distance_to_player)
        elif self.enemy_type == EnemyType.BERSERKER:
            return self._ai_berserker(player, dt, dungeon, distance_to_player)
    
    def _ai_melee(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Simple chase AI"""
        if distance < 300:  # Aggro range
            direction = (player.pos - self.pos).normalize()
            self._move_with_collision(direction, dt, dungeon)
        return None
    
    def _ai_ranged(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Keep distance and shoot"""
        OPTIMAL_RANGE = 250
        SHOOT_RANGE = 400
        
        if distance < SHOOT_RANGE:
            if distance < OPTIMAL_RANGE - 50:
                # Too close, back away
                direction = (self.pos - player.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
            elif distance > OPTIMAL_RANGE + 50:
                # Too far, move closer
                direction = (player.pos - self.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
            
            # Shoot at player
            if self.attack_cooldown == 0:
                self.attack_cooldown = self.stats.attack_speed
                direction = (player.pos - self.pos).normalize()
                return Projectile(self.pos.copy(), direction, 400, self.stats.damage,
                                (255, 150, 50), False, 4, False)
        
        return None
    
    def _ai_elite(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Aggressive chase with charge attack"""
        if distance < 400:
            if self.ai_state == "idle" or self.state_timer <= 0:
                # Random behavior change
                if random.random() < 0.3:
                    self.ai_state = "charge"
                    self.state_timer = 1.0
                else:
                    self.ai_state = "chase"
                    self.state_timer = 2.0
            
            if self.ai_state == "charge":
                # Fast charge
                direction = (player.pos - self.pos).normalize()
                self._move_with_collision(direction * 2, dt, dungeon)
            else:
                # Normal chase
                direction = (player.pos - self.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
        
        return None
    
    def _ai_boss(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Complex pattern with multiple attacks"""
        if distance < 500:
            if self.ai_state == "idle" or self.state_timer <= 0:
                # Choose attack pattern
                choice = random.random()
                if choice < 0.4:
                    self.ai_state = "chase"
                    self.state_timer = 3.0
                elif choice < 0.7:
                    self.ai_state = "shoot"
                    self.state_timer = 2.0
                else:
                    self.ai_state = "circle"
                    self.state_timer = 3.0
            
            if self.ai_state == "chase":
                direction = (player.pos - self.pos).normalize()
                self._move_with_collision(direction * 0.7, dt, dungeon)
            
            elif self.ai_state == "shoot":
                # Strafe and shoot
                if self.attack_cooldown == 0:
                    self.attack_cooldown = 0.5
                    direction = (player.pos - self.pos).normalize()
                    return Projectile(self.pos.copy(), direction, 500, self.stats.damage,
                                    COLOR_ENEMY_BOSS, False, 4, False)
                
                # Strafe movement
                to_player = (player.pos - self.pos).normalize()
                perpendicular = Vec2(-to_player.y, to_player.x)
                if random.random() < 0.5:
                    perpendicular = perpendicular * -1
                self._move_with_collision(perpendicular * 0.5, dt, dungeon)
            
            elif self.ai_state == "circle":
                # Circle around player
                to_player = player.pos - self.pos
                angle = math.atan2(to_player.y, to_player.x)
                angle += 2 * dt  # Circle speed
                target = player.pos + Vec2(math.cos(angle), math.sin(angle)) * 200
                direction = (target - self.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
        
        return None
    
    def _ai_tank(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Slow but tanky, pushes forward relentlessly"""
        if distance < 350:
            direction = (player.pos - self.pos).normalize()
            self._move_with_collision(direction * 0.6, dt, dungeon)  # Slow movement
        return None
    
    def _ai_sniper(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Long range, high damage, stationary shooter"""
        SNIPER_RANGE = 600
        
        if distance < SNIPER_RANGE:
            # Stay far away
            if distance < 400:
                direction = (self.pos - player.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
            
            # Long cooldown, high damage shots
            if self.attack_cooldown == 0:
                self.attack_cooldown = self.stats.attack_speed
                direction = (player.pos - self.pos).normalize()
                # High damage, fast projectile
                return Projectile(self.pos.copy(), direction, 700, self.stats.damage * 2,
                                (255, 100, 255), False, 6, False)
        return None
    
    def _ai_summoner(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Summons minions and runs away"""
        # Always try to keep distance
        if distance < 300:
            direction = (self.pos - player.pos).normalize()
            self._move_with_collision(direction, dt, dungeon)
        
        # Note: Actual summoning handled in Game.update()
        return None
    
    def _ai_charger(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Charges at player with warning"""
        if distance < 450:
            if self.charge_cooldown == 0:
                self.ai_state = "charging"
                self.charge_cooldown = 3.0
                self.state_timer = 0.5  # Warning time
            
            if self.ai_state == "charging":
                if self.state_timer > 0:
                    # Warning phase - don't move
                    pass
                else:
                    # Charge!
                    direction = (player.pos - self.pos).normalize()
                    self._move_with_collision(direction * 3, dt, dungeon)
                    
                    if self.charge_cooldown < 2.5:  # Charge lasts 0.5s
                        self.ai_state = "idle"
            else:
                # Normal movement
                direction = (player.pos - self.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
        return None
    
    def _ai_splitter(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Normal chase but splits into two on death"""
        if distance < 300:
            direction = (player.pos - self.pos).normalize()
            self._move_with_collision(direction, dt, dungeon)
        return None
    
    def _ai_teleporter(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Teleports around player randomly"""
        if distance < 400:
            # Teleport every 3 seconds
            if self.teleport_cooldown == 0:
                # Note: Actual teleport handled in Game.update()
                self.teleport_cooldown = 3.0
            
            # Chase between teleports
            if distance > 100:
                direction = (player.pos - self.pos).normalize()
                self._move_with_collision(direction, dt, dungeon)
        return None
    
    def _ai_shielder(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Has shield that blocks damage, shoots when shield down"""
        if distance < 350:
            direction = (player.pos - self.pos).normalize()
            self._move_with_collision(direction * 0.7, dt, dungeon)
            
            # Only shoot when shield is down
            if not self.shield_active and self.attack_cooldown == 0:
                self.attack_cooldown = self.stats.attack_speed
                return Projectile(self.pos.copy(), direction, 450, self.stats.damage,
                                (200, 200, 255), False, 5, False)
        return None
    
    def _ai_berserker(self, player: Player, dt: float, dungeon: 'Dungeon', distance: float) -> Optional[Projectile]:
        """Gets faster and stronger when low HP"""
        health_percent = self.stats.health / self.stats.max_health
        
        if distance < 350:
            # Enraged when below threshold
            if health_percent < self.rage_threshold:
                speed_mult = 2.0
                self.color = (255, 0, 0)  # Flash red when enraged
            else:
                speed_mult = 1.0
                self.color = (255, 50, 0)
            
            direction = (player.pos - self.pos).normalize()
            self._move_with_collision(direction * speed_mult, dt, dungeon)
        return None
    
    def _move_with_collision(self, direction: Vec2, dt: float, dungeon: 'Dungeon'):
        """Move enemy with wall collision"""
        if direction.length() == 0:
            return
        
        move = direction.normalize() * self.stats.speed * dt
        
        # X-axis
        new_x = self.pos.x + move.x
        if not dungeon.is_wall(int(new_x // TILE_SIZE), int(self.pos.y // TILE_SIZE)):
            self.pos.x = new_x
        
        # Y-axis
        new_y = self.pos.y + move.y
        if not dungeon.is_wall(int(self.pos.x // TILE_SIZE), int(new_y // TILE_SIZE)):
            self.pos.y = new_y
    
    def take_damage(self, amount: float, particles: ParticleSystem, 
                   damage_source_pos: Vec2) -> float:
        """Take damage and apply knockback"""
        # Shielder blocks damage when shield is active
        if self.enemy_type == EnemyType.SHIELDER and self.shield_active:
            self.shield_active = False
            self.shield_cooldown = 4.0  # Shield recharge time
            particles.emit(self.pos, (150, 150, 255), 20, 150)
            return 0  # No damage taken
        
        actual_damage = self.stats.take_damage(amount)
        
        # Knockback
        direction = (self.pos - damage_source_pos).normalize()
        self.knockback = direction * 200
        
        # Particles
        particles.emit(self.pos, self.color, 12, 120)
        
        if self.stats.health <= 0:
            self.alive = False
        
        return actual_damage
    
    def draw(self, screen, camera_offset: Vec2):
        super().draw(screen, camera_offset)
        
        # Shield visual for shielder
        if self.enemy_type == EnemyType.SHIELDER and self.shield_active:
            pos = self.pos - camera_offset
            pygame.draw.circle(screen, (150, 200, 255), pos.to_int_tuple(), 
                             int(self.size + 5), 2)
        
        # Charging warning for charger
        if self.enemy_type == EnemyType.CHARGER and self.ai_state == "charging" and self.state_timer > 0:
            pos = self.pos - camera_offset
            # Red warning circle
            pygame.draw.circle(screen, (255, 0, 0), pos.to_int_tuple(), 
                             int(self.size + 8), 3)
        
        # Health bar
        if self.stats.health < self.stats.max_health:
            pos = self.pos - camera_offset
            bar_width = 30
            bar_height = 4
            bar_x = int(pos.x - bar_width / 2)
            bar_y = int(pos.y - self.size - 10)
            
            # Background
            pygame.draw.rect(screen, COLOR_HEALTH_BG, 
                           (bar_x, bar_y, bar_width, bar_height))
            
            # Health
            health_width = int(bar_width * (self.stats.health / self.stats.max_health))
            pygame.draw.rect(screen, COLOR_HEALTH_BAR,
                           (bar_x, bar_y, health_width, bar_height))

# =============================================================================
# UPGRADE GENERATION
# =============================================================================

class UpgradeGenerator:
    """Generates unique upgrade options for each floor"""
    
    # Track which upgrades have been offered to avoid duplicates
    offered_upgrades = set()
    
    @staticmethod
    def reset():
        """Reset offered upgrades for new run"""
        UpgradeGenerator.offered_upgrades.clear()
    
    @staticmethod
    def generate_upgrades(floor: int, player: 'Player') -> List[Upgrade]:
        """Generate 3 unique upgrades: weapon, ability, and player"""
        weapon_upgrade = UpgradeGenerator._generate_weapon_upgrade(floor, player)
        ability_upgrade = UpgradeGenerator._generate_ability_upgrade(floor, player)
        player_upgrade = UpgradeGenerator._generate_player_upgrade(floor, player)
        
        return [weapon_upgrade, ability_upgrade, player_upgrade]
    
    @staticmethod
    def _generate_weapon_upgrade(floor: int, player: 'Player') -> Upgrade:
        """Generate a weapon upgrade"""
        available = []
        
        # Multi-shot upgrades
        if player.projectile_count < 10:
            available.append(('multishot', {
                'name': f'Multi-Shot {player.projectile_count + 1}',
                'description': f'Fire {player.projectile_count + 1} projectiles',
                'effect': {'projectile_count': 1},
                'color': (255, 200, 100)
            }))
            
            if player.projectile_count >= 3:
                available.append(('doubleshot', {
                    'name': 'Double Barrel',
                    'description': f'+2 projectiles at once',
                    'effect': {'projectile_count': 2},
                    'color': (255, 180, 80)
                }))
            
            if player.projectile_count >= 5:
                available.append(('tripleshot', {
                    'name': 'Triple Threat',
                    'description': f'+3 projectiles at once',
                    'effect': {'projectile_count': 3},
                    'color': (255, 160, 60)
                }))
        
        # Damage upgrades (many tiers)
        available.extend([
            ('damage1', {
                'name': 'Raw Power',
                'description': f'+{10 + floor * 2} damage',
                'effect': {'damage': 10 + floor * 2},
                'color': (255, 100, 100)
            }),
            ('damage2', {
                'name': 'Devastating Shot',
                'description': f'+{15 + floor * 3} damage',
                'effect': {'damage': 15 + floor * 3},
                'color': (255, 50, 50)
            }),
            ('damage3', {
                'name': 'Overwhelming Force',
                'description': f'+{20 + floor * 4} damage',
                'effect': {'damage': 20 + floor * 4},
                'color': (255, 0, 0)
            }),
            ('damage4', {
                'name': 'Cataclysmic Power',
                'description': f'+{30 + floor * 5} damage',
                'effect': {'damage': 30 + floor * 5},
                'color': (200, 0, 0)
            }),
            ('damage5', {
                'name': 'Apocalypse',
                'description': f'+{40 + floor * 6} damage',
                'effect': {'damage': 40 + floor * 6},
                'color': (150, 0, 0)
            })
        ])
        
        # Attack speed upgrades
        if player.stats.attack_speed > 0.05:
            available.extend([
                ('attackspeed1', {
                    'name': 'Rapid Fire',
                    'description': '25% faster attacks',
                    'effect': {'attack_speed_mult': 0.75},
                    'color': (255, 255, 100)
                }),
                ('attackspeed2', {
                    'name': 'Machine Gun',
                    'description': '40% faster attacks',
                    'effect': {'attack_speed_mult': 0.6},
                    'color': (255, 255, 0)
                }),
                ('attackspeed3', {
                    'name': 'Minigun',
                    'description': '50% faster attacks',
                    'effect': {'attack_speed_mult': 0.5},
                    'color': (255, 200, 0)
                }),
                ('attackspeed4', {
                    'name': 'Gatling Cannon',
                    'description': '60% faster attacks',
                    'effect': {'attack_speed_mult': 0.4},
                    'color': (255, 150, 0)
                })
            ])
        
        # Pierce upgrade
        if not player.projectile_pierce:
            available.append(('pierce', {
                'name': 'Piercing Rounds',
                'description': 'Projectiles pierce all enemies',
                'effect': {'projectile_pierce': True},
                'color': (100, 255, 255)
            }))
        
        # Size upgrades
        if player.projectile_size < 18:
            available.extend([
                ('size1', {
                    'name': 'Larger Projectiles',
                    'description': '+2 projectile size',
                    'effect': {'projectile_size': 2},
                    'color': (200, 150, 255)
                }),
                ('size2', {
                    'name': 'Massive Rounds',
                    'description': '+3 projectile size',
                    'effect': {'projectile_size': 3},
                    'color': (180, 130, 255)
                }),
                ('size3', {
                    'name': 'Colossal Shots',
                    'description': '+4 projectile size',
                    'effect': {'projectile_size': 4},
                    'color': (160, 110, 255)
                }),
                ('size4', {
                    'name': 'Titanic Rounds',
                    'description': '+5 projectile size',
                    'effect': {'projectile_size': 5},
                    'color': (140, 90, 255)
                })
            ])
        
        # Projectile speed
        available.extend([
            ('proj_speed1', {
                'name': 'Accelerated Rounds',
                'description': '+50% projectile speed',
                'effect': {'projectile_speed_mult': 1.5},
                'color': (255, 180, 100)
            }),
            ('proj_speed2', {
                'name': 'Hypersonic',
                'description': '+100% projectile speed',
                'effect': {'projectile_speed_mult': 2.0},
                'color': (255, 160, 80)
            }),
            ('proj_speed3', {
                'name': 'Lightspeed',
                'description': '+150% projectile speed',
                'effect': {'projectile_speed_mult': 2.5},
                'color': (255, 140, 60)
            })
        ])
        
        # Critical strike (stackable)
        available.extend([
            ('crit1', {
                'name': 'Critical Strike',
                'description': '+20% crit, 2x damage',
                'effect': {'crit_chance': 0.2, 'crit_multiplier': 2.0},
                'color': (255, 215, 0)
            }),
            ('crit2', {
                'name': 'Deadly Precision',
                'description': '+15% crit, 3x damage',
                'effect': {'crit_chance': 0.15, 'crit_multiplier': 3.0},
                'color': (255, 200, 0)
            }),
            ('crit3', {
                'name': 'Assassin\'s Mark',
                'description': '+10% crit, 4x damage',
                'effect': {'crit_chance': 0.1, 'crit_multiplier': 4.0},
                'color': (255, 185, 0)
            }),
            ('crit4', {
                'name': 'Executioner',
                'description': '+8% crit, 5x damage',
                'effect': {'crit_chance': 0.08, 'crit_multiplier': 5.0},
                'color': (255, 170, 0)
            })
        ])
        
        # Explosive rounds (upgradeable)
        if player.explosion_radius == 0:
            available.append(('explosive1', {
                'name': 'Explosive Rounds',
                'description': 'Shots explode on hit',
                'effect': {'explosion_radius': 50, 'explosion_damage': 0.5},
                'color': (255, 100, 0)
            }))
        elif player.explosion_radius < 150:
            available.extend([
                ('explosive_up', {
                    'name': 'Bigger Explosions',
                    'description': '+30 explosion radius',
                    'effect': {'explosion_radius': 30, 'explosion_damage': 0.15},
                    'color': (255, 80, 0)
                }),
                ('explosive_up2', {
                    'name': 'Mega Blast',
                    'description': '+50 explosion radius',
                    'effect': {'explosion_radius': 50, 'explosion_damage': 0.25},
                    'color': (255, 60, 0)
                })
            ])
        
        # Homing projectiles
        if player.homing_strength == 0:
            available.append(('homing1', {
                'name': 'Seeking Shots',
                'description': 'Projectiles track enemies',
                'effect': {'homing_strength': 0.5},
                'color': (200, 100, 255)
            }))
        elif player.homing_strength < 0.9:
            available.extend([
                ('homing_up', {
                    'name': 'Perfect Tracking',
                    'description': '+30% homing strength',
                    'effect': {'homing_strength': 0.3},
                    'color': (180, 80, 255)
                }),
                ('homing_up2', {
                    'name': 'Magnetic Lock',
                    'description': '+40% homing strength',
                    'effect': {'homing_strength': 0.4},
                    'color': (160, 60, 255)
                })
            ])
        
        # Chain lightning (upgradeable)
        if player.chain_count == 0:
            available.append(('chain1', {
                'name': 'Chain Lightning',
                'description': 'Hits jump to 2 enemies',
                'effect': {'chain_count': 2, 'chain_damage': 0.6},
                'color': (150, 200, 255)
            }))
        elif player.chain_count < 8:
            available.extend([
                ('chain_up', {
                    'name': 'Forked Lightning',
                    'description': '+2 chain targets',
                    'effect': {'chain_count': 2, 'chain_damage': 0.1},
                    'color': (130, 180, 255)
                }),
                ('chain_up2', {
                    'name': 'Arc Storm',
                    'description': '+3 chain targets',
                    'effect': {'chain_count': 3, 'chain_damage': 0.15},
                    'color': (110, 160, 255)
                })
            ])
        
        # Ricochet
        if player.ricochet_count == 0:
            available.append(('ricochet', {
                'name': 'Ricochet',
                'description': 'Projectiles bounce 2 times',
                'effect': {'ricochet_count': 2},
                'color': (255, 255, 150)
            }))
        elif player.ricochet_count < 6:
            available.extend([
                ('ricochet_up', {
                    'name': 'Multi-Bounce',
                    'description': '+2 bounces',
                    'effect': {'ricochet_count': 2},
                    'color': (255, 255, 130)
                }),
                ('ricochet_up2', {
                    'name': 'Pinball',
                    'description': '+3 bounces',
                    'effect': {'ricochet_count': 3},
                    'color': (255, 255, 110)
                })
            ])
        
        # Shotgun spread
        available.extend([
            ('shotgun', {
                'name': 'Shotgun Spread',
                'description': 'Wider projectile spread',
                'effect': {'spread_angle': 0.2},
                'color': (255, 150, 150)
            }),
            ('shotgun2', {
                'name': 'Scatter Shot',
                'description': 'Much wider spread',
                'effect': {'spread_angle': 0.3},
                'color': (255, 130, 130)
            })
        ])
        
        # Projectile lifetime
        available.extend([
            ('lifetime1', {
                'name': 'Extended Range',
                'description': 'Projectiles last 2x longer',
                'effect': {'projectile_lifetime_mult': 2.0},
                'color': (150, 255, 200)
            }),
            ('lifetime2', {
                'name': 'Infinite Range',
                'description': 'Projectiles last 3x longer',
                'effect': {'projectile_lifetime_mult': 3.0},
                'color': (130, 255, 180)
            })
        ])
        
        # Split shot (projectile splits on hit)
        if not hasattr(player, 'split_count') or player.split_count == 0:
            available.append(('split', {
                'name': 'Split Shot',
                'description': 'Projectiles split into 2 on hit',
                'effect': {'split_count': 2},
                'color': (200, 255, 100)
            }))
        
        # Laser beam (continuous damage)
        if not hasattr(player, 'laser_mode') or not player.laser_mode:
            available.append(('laser', {
                'name': 'Laser Beam',
                'description': 'Hold to fire continuous beam',
                'effect': {'laser_mode': True},
                'color': (255, 50, 150)
            }))
        
        # Boomerang (returns to player)
        if not hasattr(player, 'boomerang_mode') or not player.boomerang_mode:
            available.append(('boomerang', {
                'name': 'Boomerang',
                'description': 'Projectiles return to you',
                'effect': {'boomerang_mode': True},
                'color': (100, 200, 200)
            }))
        
        # Orbital shots
        if not hasattr(player, 'orbital_count') or player.orbital_count == 0:
            available.append(('orbital', {
                'name': 'Orbital Strike',
                'description': '2 projectiles orbit you',
                'effect': {'orbital_count': 2},
                'color': (150, 150, 255)
            }))
        
        # Shotgun blast (fires all shots instantly)
        if not hasattr(player, 'shotgun_blast') or not player.shotgun_blast:
            available.append(('blast', {
                'name': 'Shotgun Blast',
                'description': 'Fire all shots at once',
                'effect': {'shotgun_blast': True},
                'color': (255, 100, 100)
            }))
        
        # Spiral pattern
        if not player.spiral_shot:
            available.append(('spiral', {
                'name': 'Spiral Shot',
                'description': 'Shots spiral in a pattern',
                'effect': {'spiral_shot': True},
                'color': (180, 255, 180)
            }))
        
        # Combo upgrades (powerful combinations)
        available.extend([
            ('combo1', {
                'name': 'Balanced Arsenal',
                'description': f'+{5 + floor} dmg, +15% speed',
                'effect': {'damage': 5 + floor, 'attack_speed_mult': 0.85},
                'color': (255, 150, 100)
            }),
            ('combo2', {
                'name': 'Sharpshooter',
                'description': f'+{8 + floor} dmg, +2 size',
                'effect': {'damage': 8 + floor, 'projectile_size': 2},
                'color': (255, 170, 120)
            }),
            ('combo3', {
                'name': 'Spray and Pray',
                'description': '+2 shots, +20% speed',
                'effect': {'projectile_count': 2, 'attack_speed_mult': 0.8},
                'color': (255, 190, 140)
            }),
            ('combo4', {
                'name': 'Obliterator',
                'description': f'+{12 + floor * 2} dmg, +1 shot, +1 size',
                'effect': {'damage': 12 + floor * 2, 'projectile_count': 1, 'projectile_size': 1},
                'color': (255, 120, 80)
            }),
            ('combo5', {
                'name': 'Glass Cannon',
                'description': f'+{25 + floor * 3} dmg, +50% speed',
                'effect': {'damage': 25 + floor * 3, 'attack_speed_mult': 0.5},
                'color': (255, 80, 80)
            }),
            ('combo6', {
                'name': 'Explosive Barrage',
                'description': '+2 shots, +25 explosion radius',
                'effect': {'projectile_count': 2, 'explosion_radius': 25, 'explosion_damage': 0.3},
                'color': (255, 120, 0)
            }),
            ('combo7', {
                'name': 'Lightning Storm',
                'description': '+2 chains, +3 shots',
                'effect': {'chain_count': 2, 'projectile_count': 3},
                'color': (150, 150, 255)
            }),
            ('combo8', {
                'name': 'Sniper Elite',
                'description': f'+{15 + floor * 3} dmg, +20% crit, pierce',
                'effect': {'damage': 15 + floor * 3, 'crit_chance': 0.2, 'projectile_pierce': True},
                'color': (255, 200, 150)
            })
        ])
        
        # Filter out already offered
        available = [u for u in available if u[0] not in UpgradeGenerator.offered_upgrades]
        
        if not available:
            # Fallback
            available.append(('damage_fallback', {
                'name': 'More Power',
                'description': f'+{8 + floor * 2} damage',
                'effect': {'damage': 8 + floor * 2},
                'color': (255, 120, 120)
            }))
        
        chosen = random.choice(available)
        UpgradeGenerator.offered_upgrades.add(chosen[0])
        
        data = chosen[1]
        return Upgrade(
            name=data['name'],
            upgrade_type=UpgradeType.WEAPON,
            description=data['description'],
            icon_color=data['color'],
            effect=data['effect'],
            rarity_color=(255, 200, 100)
        )
        """Generate a weapon upgrade"""
        available = []
        
        # Multi-shot upgrades
        if player.projectile_count < 10:
            available.append(('multishot', {
                'name': f'Multi-Shot {player.projectile_count + 1}',
                'description': f'Fire {player.projectile_count + 1} projectiles',
                'effect': {'projectile_count': 1},
                'color': (255, 200, 100)
            }))
            
            if player.projectile_count >= 3:
                available.append(('doubleshot', {
                    'name': 'Double Barrel',
                    'description': f'Fire {player.projectile_count + 2} projectiles',
                    'effect': {'projectile_count': 2},
                    'color': (255, 180, 80)
                }))
        
        # Damage upgrades (many tiers)
        available.append(('damage1', {
            'name': 'Raw Power',
            'description': f'+{10 + floor * 2} damage',
            'effect': {'damage': 10 + floor * 2},
            'color': (255, 100, 100)
        }))
        
        available.append(('damage2', {
            'name': 'Devastating Shot',
            'description': f'+{15 + floor * 3} damage',
            'effect': {'damage': 15 + floor * 3},
            'color': (255, 50, 50)
        }))
        
        available.append(('damage3', {
            'name': 'Overwhelming Force',
            'description': f'+{20 + floor * 4} damage',
            'effect': {'damage': 20 + floor * 4},
            'color': (255, 0, 0)
        }))
        
        available.append(('damage4', {
            'name': 'Cataclysmic Power',
            'description': f'+{30 + floor * 5} damage',
            'effect': {'damage': 30 + floor * 5},
            'color': (200, 0, 0)
        }))
        
        # Attack speed upgrades
        if player.stats.attack_speed > 0.05:
            available.append(('attackspeed1', {
                'name': 'Rapid Fire',
                'description': '25% faster attacks',
                'effect': {'attack_speed_mult': 0.75},
                'color': (255, 255, 100)
            }))
            
            available.append(('attackspeed2', {
                'name': 'Machine Gun',
                'description': '40% faster attacks',
                'effect': {'attack_speed_mult': 0.6},
                'color': (255, 255, 0)
            }))
            
            available.append(('attackspeed3', {
                'name': 'Minigun',
                'description': '50% faster attacks',
                'effect': {'attack_speed_mult': 0.5},
                'color': (255, 200, 0)
            }))
        
        # Pierce upgrade
        if not player.projectile_pierce:
            available.append(('pierce', {
                'name': 'Piercing Rounds',
                'description': 'Projectiles pierce all enemies',
                'effect': {'projectile_pierce': True},
                'color': (100, 255, 255)
            }))
        
        # Size upgrades
        if player.projectile_size < 16:
            available.append(('size1', {
                'name': 'Larger Projectiles',
                'description': '+2 projectile size',
                'effect': {'projectile_size': 2},
                'color': (200, 150, 255)
            }))
            
            available.append(('size2', {
                'name': 'Massive Rounds',
                'description': '+3 projectile size',
                'effect': {'projectile_size': 3},
                'color': (180, 130, 255)
            }))
            
            available.append(('size3', {
                'name': 'Colossal Shots',
                'description': '+4 projectile size',
                'effect': {'projectile_size': 4},
                'color': (160, 110, 255)
            }))
        
        # Projectile speed
        available.append(('proj_speed1', {
            'name': 'Accelerated Rounds',
            'description': '50% faster projectiles',
            'effect': {'projectile_speed_mult': 1.5},
            'color': (255, 180, 100)
        }))
        
        available.append(('proj_speed2', {
            'name': 'Hypersonic',
            'description': '100% faster projectiles',
            'effect': {'projectile_speed_mult': 2.0},
            'color': (255, 160, 80)
        }))
        
        # Critical strike (stacking)
        available.append(('crit1', {
            'name': 'Critical Strike',
            'description': '+20% crit chance, 2x damage',
            'effect': {'crit_chance': 0.2, 'crit_multiplier': 2.0},
            'color': (255, 215, 0)
        }))
        
        available.append(('crit2', {
            'name': 'Deadly Precision',
            'description': '+15% crit chance, 3x damage',
            'effect': {'crit_chance': 0.15, 'crit_multiplier': 3.0},
            'color': (255, 200, 0)
        }))
        
        available.append(('crit3', {
            'name': 'Assassin\'s Mark',
            'description': '+10% crit chance, 4x damage',
            'effect': {'crit_chance': 0.1, 'crit_multiplier': 4.0},
            'color': (255, 185, 0)
        }))
        
        # Explosive rounds (upgradeable)
        if player.explosion_radius == 0:
            available.append(('explosive1', {
                'name': 'Explosive Rounds',
                'description': 'Projectiles explode on hit',
                'effect': {'explosion_radius': 50, 'explosion_damage': 0.5},
                'color': (255, 100, 0)
            }))
        elif player.explosion_radius < 100:
            available.append(('explosive_up', {
                'name': 'Bigger Explosions',
                'description': '+25 explosion radius',
                'effect': {'explosion_radius': 25, 'explosion_damage': 0.2},
                'color': (255, 80, 0)
            }))
        
        # Homing projectiles
        if player.homing_strength == 0:
            available.append(('homing1', {
                'name': 'Seeking Shots',
                'description': 'Projectiles track enemies',
                'effect': {'homing_strength': 0.5},
                'color': (200, 100, 255)
            }))
        elif player.homing_strength < 0.9:
            available.append(('homing_up', {
                'name': 'Perfect Tracking',
                'description': 'Much stronger homing',
                'effect': {'homing_strength': 0.3},
                'color': (180, 80, 255)
            }))
        
        # Chain lightning (upgradeable)
        if player.chain_count == 0:
            available.append(('chain1', {
                'name': 'Chain Lightning',
                'description': 'Hits jump to 2 enemies',
                'effect': {'chain_count': 2, 'chain_damage': 0.6},
                'color': (150, 200, 255)
            }))
        elif player.chain_count < 5:
            available.append(('chain_up', {
                'name': 'Forked Lightning',
                'description': f'+2 chain targets',
                'effect': {'chain_count': 2, 'chain_damage': 0.1},
                'color': (130, 180, 255)
            }))
        
        # Ricochet (new mechanic)
        if not hasattr(player, 'ricochet_count') or player.ricochet_count == 0:
            available.append(('ricochet', {
                'name': 'Ricochet',
                'description': 'Projectiles bounce off walls',
                'effect': {'ricochet_count': 2},
                'color': (255, 255, 150)
            }))
        
        # Shotgun spread (new mechanic)
        if not hasattr(player, 'spread_angle') or player.spread_angle < 0.5:
            available.append(('shotgun', {
                'name': 'Shotgun Spread',
                'description': 'Wider projectile spread',
                'effect': {'spread_angle': 0.2},
                'color': (255, 150, 150)
            }))
        
        # Spiral shot (new mechanic)
        if not hasattr(player, 'spiral_shot') or not player.spiral_shot:
            available.append(('spiral', {
                'name': 'Spiral Shot',
                'description': 'Projectiles spiral outward',
                'effect': {'spiral_shot': True},
                'color': (180, 255, 180)
            }))
        
        # Poison damage (new mechanic - DoT)
        if not hasattr(player, 'poison_damage') or player.poison_damage == 0:
            available.append(('poison', {
                'name': 'Toxic Rounds',
                'description': f'Deal {5 + floor} damage/sec for 3s',
                'effect': {'poison_damage': 5 + floor, 'poison_duration': 3.0},
                'color': (100, 255, 100)
            }))
        
        # Freeze chance (new mechanic)
        if not hasattr(player, 'freeze_chance') or player.freeze_chance == 0:
            available.append(('freeze', {
                'name': 'Frost Bullets',
                'description': '30% chance to freeze enemies',
                'effect': {'freeze_chance': 0.3, 'freeze_duration': 1.5},
                'color': (100, 200, 255)
            }))
        
        # Burn damage (new mechanic - DoT)
        if not hasattr(player, 'burn_damage') or player.burn_damage == 0:
            available.append(('burn', {
                'name': 'Incendiary Rounds',
                'description': f'Deal {8 + floor * 2} damage/sec for 2s',
                'effect': {'burn_damage': 8 + floor * 2, 'burn_duration': 2.0},
                'color': (255, 150, 0)
            }))
        
        # Black hole (new mechanic)
        if not hasattr(player, 'blackhole_chance') or player.blackhole_chance == 0:
            available.append(('blackhole', {
                'name': 'Singularity',
                'description': '10% chance to create black hole',
                'effect': {'blackhole_chance': 0.1, 'blackhole_radius': 100},
                'color': (50, 0, 100)
            }))
        
        # Combo upgrades
        available.append(('combo1', {
            'name': 'Balanced Arsenal',
            'description': f'+{5 + floor} damage, 15% faster',
            'effect': {'damage': 5 + floor, 'attack_speed_mult': 0.85},
            'color': (255, 150, 100)
        }))
        
        available.append(('combo2', {
            'name': 'Sharpshooter',
            'description': f'+{8 + floor} damage, +2 size',
            'effect': {'damage': 8 + floor, 'projectile_size': 2},
            'color': (255, 170, 120)
        }))
        
        available.append(('combo3', {
            'name': 'Spray and Pray',
            'description': '+2 projectiles, 20% faster',
            'effect': {'projectile_count': 2, 'attack_speed_mult': 0.8},
            'color': (255, 190, 140)
        }))
        
        available.append(('combo4', {
            'name': 'Obliterator',
            'description': f'+{12 + floor * 2} damage, +1 shot, +1 size',
            'effect': {'damage': 12 + floor * 2, 'projectile_count': 1, 'projectile_size': 1},
            'color': (255, 120, 80)
        }))
        
        available.append(('combo5', {
            'name': 'Glass Cannon',
            'description': f'+{25 + floor * 3} damage, 50% faster',
            'effect': {'damage': 25 + floor * 3, 'attack_speed_mult': 0.5},
            'color': (255, 80, 80)
        }))
        
        # Filter out already offered
        available = [u for u in available if u[0] not in UpgradeGenerator.offered_upgrades]
        
        if not available:
            # Fallback if all taken
            available.append(('damage_fallback', {
                'name': 'More Power',
                'description': f'+{8 + floor * 2} damage',
                'effect': {'damage': 8 + floor * 2},
                'color': (255, 120, 120)
            }))
        
        chosen = random.choice(available)
        UpgradeGenerator.offered_upgrades.add(chosen[0])
        
        data = chosen[1]
        return Upgrade(
            name=data['name'],
            upgrade_type=UpgradeType.WEAPON,
            description=data['description'],
            icon_color=data['color'],
            effect=data['effect'],
            rarity_color=(255, 200, 100)
        )
    
    @staticmethod
    def _generate_ability_upgrade(floor: int, player: 'Player') -> Upgrade:
        """Generate a class-specific ability upgrade"""
        available = []
        
        # ===== SCOUT UPGRADES =====
        if player.player_class == PlayerClass.SCOUT:
            # Dash charges
            if player.max_dash_charges < 7:
                available.append(('scout_dash_charges', {
                    'name': 'Swift Dash',
                    'description': f'+1 dash charge ({player.max_dash_charges + 1} total)',
                    'effect': {'dash_charges': 1},
                    'color': (100, 200, 255)
                }))
            
            # Dash cooldown
            if player.dash_base_cooldown > 0.3:
                available.append(('scout_dash_cooldown', {
                    'name': 'Lightning Dash',
                    'description': 'Reduce cooldown by 0.3s',
                    'effect': {'dash_cooldown_reduction': 0.7},
                    'color': (150, 220, 255)
                }))
            
            # Invulnerability
            if player.invuln_duration_bonus < 2.0:
                available.append(('scout_invuln', {
                    'name': 'Phase Dash',
                    'description': '+0.5s invulnerability',
                    'effect': {'invuln_duration': 0.5},
                    'color': (180, 230, 255)
                }))
            
            # Dash damage
            if player.dash_damage == 0:
                available.append(('scout_dash_damage', {
                    'name': 'Impact Dash',
                    'description': f'Dash deals {20 + floor * 5} damage',
                    'effect': {'dash_damage': 20 + floor * 5},
                    'color': (140, 200, 255)
                }))
            elif player.dash_damage < 100:
                available.append(('scout_dash_damage_up', {
                    'name': 'Greater Impact',
                    'description': f'+{15 + floor * 3} dash damage',
                    'effect': {'dash_damage': 15 + floor * 3},
                    'color': (140, 200, 255)
                }))
        
        # ===== MAGE UPGRADES =====
        elif player.player_class == PlayerClass.MAGE:
            # Can ALWAYS switch to a new spell
            all_spells = [
                (SpellType.FIREBALL, "Fireball", "Switch: Explosive projectile", (255, 100, 50)),
                (SpellType.ICE_SHARD, "Ice Shard", "Switch: Freezing projectile", (100, 200, 255)),
                (SpellType.LIGHTNING_BOLT, "Lightning Bolt", "Switch: Instant strikes", (255, 255, 100)),
                (SpellType.METEOR, "Meteor", "Switch: Delayed impact", (255, 150, 50)),
                (SpellType.FROST_NOVA, "Frost Nova", "Switch: Area freeze", (150, 220, 255)),
                (SpellType.CHAIN_LIGHTNING, "Chain Lightning", "Switch: Enemy chains", (200, 200, 255)),
                (SpellType.ARCANE_MISSILES, "Arcane Missiles", "Switch: Homing missiles", (200, 100, 255)),
                (SpellType.FLAME_WAVE, "Flame Wave", "Switch: Wide fire arc", (255, 150, 100)),
                (SpellType.TELEPORT, "Blink", "Switch: Instant teleport", (150, 100, 255)),
                (SpellType.TIME_STOP, "Time Stop", "Switch: Freeze enemies", (100, 100, 200)),
                (SpellType.POISON_CLOUD, "Poison Cloud", "Switch: Toxic DoT zone", (100, 255, 100)),
                (SpellType.VOID_ZONE, "Void Zone", "Switch: Void damage zone", (100, 50, 150)),
                (SpellType.HEAL, "Healing Light", "Switch: Restore health", (255, 220, 150)),
                (SpellType.WIND_BLAST, "Wind Blast", "Switch: Push enemies", (200, 230, 255)),
                (SpellType.GRAVITY_WELL, "Gravity Well", "Switch: Pull enemies", (150, 100, 200)),
                (SpellType.ARCANE_EXPLOSION, "Arcane Explosion", "Switch: Massive burst", (220, 150, 255)),
                (SpellType.METEOR_SHOWER, "Meteor Shower", "Switch: Multi meteors", (255, 180, 100)),
                (SpellType.THUNDER_STORM, "Thunder Storm", "Switch: Lightning storm", (230, 230, 150)),
                (SpellType.INFERNO, "Inferno", "Switch: Fire zone", (255, 100, 50)),
                (SpellType.BLIZZARD, "Blizzard", "Switch: Freeze storm", (180, 220, 255)),
                (SpellType.DEATH_RAY, "Death Ray", "Switch: Destruction beam", (200, 50, 200)),
            ]
            
            # Always allow switching spells
            for spell_type, name, desc, color in all_spells:
                if spell_type != player.current_spell:  # Don't offer current spell
                    available.append((f'mage_spell_{spell_type.value}', {
                        'name': name,
                        'description': desc,
                        'effect': {'spell_unlock': spell_type},
                        'color': color
                    }))
            
            # If player has a spell, offer 20+ upgrades specific to that spell
            if player.current_spell:
                # Universal spell upgrades (work for all spells)
                available.extend([
                    ('mage_spell_damage1', {
                        'name': 'Spell Power I',
                        'description': '+20% spell damage',
                        'effect': {'spell_damage_mult': 1.2},
                        'color': (200, 100, 255)
                    }),
                    ('mage_spell_damage2', {
                        'name': 'Spell Power II',
                        'description': '+35% spell damage',
                        'effect': {'spell_damage_mult': 1.35},
                        'color': (180, 80, 255)
                    }),
                    ('mage_mana_eff1', {
                        'name': 'Mana Efficiency I',
                        'description': '-20% mana cost',
                        'effect': {'spell_mana_cost_mult': 0.8},
                        'color': (130, 90, 255)
                    }),
                    ('mage_mana_eff2', {
                        'name': 'Mana Efficiency II',
                        'description': '-40% mana cost',
                        'effect': {'spell_mana_cost_mult': 0.6},
                        'color': (110, 70, 255)
                    }),
                    ('mage_spell_size1', {
                        'name': 'Enlarged Spell',
                        'description': '+25% spell size/range',
                        'effect': {'spell_size_mult': 1.25},
                        'color': (220, 140, 255)
                    }),
                    ('mage_spell_size2', {
                        'name': 'Massive Spell',
                        'description': '+50% spell size/range',
                        'effect': {'spell_size_mult': 1.5},
                        'color': (200, 120, 255)
                    }),
                    ('mage_mana_pool', {
                        'name': 'Mana Reserves',
                        'description': '+50 max mana',
                        'effect': {'max_mana': 50},
                        'color': (150, 100, 255)
                    }),
                    ('mage_mana_regen', {
                        'name': 'Mana Regeneration',
                        'description': '+5 mana/sec',
                        'effect': {'mana_regen': 5},
                        'color': (170, 110, 255)
                    }),
                    ('mage_spell_pierce', {
                        'name': 'Piercing Magic',
                        'description': 'Spells pierce enemies',
                        'effect': {'spell_pierce': True},
                        'color': (190, 130, 255)
                    }),
                    ('mage_spell_lifesteal', {
                        'name': 'Vampiric Spells',
                        'description': '15% spell lifesteal',
                        'effect': {'spell_lifesteal': 0.15},
                        'color': (210, 90, 180)
                    }),
                    ('mage_spell_crit', {
                        'name': 'Critical Magic',
                        'description': '25% crit chance, 2x damage',
                        'effect': {'spell_crit_chance': 0.25},
                        'color': (255, 200, 100)
                    }),
                    ('mage_spell_crit_damage', {
                        'name': 'Devastating Magic',
                        'description': 'Spell crits deal 3x damage',
                        'effect': {'spell_crit_mult': 3.0},
                        'color': (255, 180, 80)
                    }),
                    ('mage_mana_efficiency', {
                        'name': 'Mana Efficiency',
                        'description': '-30% mana cost',
                        'effect': {'spell_mana_cost_mult': 0.7},
                        'color': (130, 90, 255)
                    }),
                ])
                
                # Spell-specific upgrades based on current spell
                spell_color = (200, 100, 255)
                if player.current_spell == SpellType.FIREBALL:
                    available.extend([
                        ('fireball_explosion', {'name': 'Bigger Boom', 'description': '+50% explosion size',
                         'effect': {'spell_explosion_mult': 1.5}, 'color': (255, 120, 50)}),
                        ('fireball_multishot', {'name': 'Triple Fireball', 'description': 'Fire 3 fireballs',
                         'effect': {'spell_projectile_count': 3}, 'color': (255, 100, 30)}),
                        ('fireball_speed', {'name': 'Meteor Speed', 'description': '+100% projectile speed',
                         'effect': {'spell_cast_speed_mult': 2.0}, 'color': (255, 140, 70)}),
                    ])
                elif player.current_spell == SpellType.ARCANE_MISSILES:
                    available.extend([
                        ('missiles_count', {'name': 'Barrage', 'description': 'Fire 8 missiles instead of 5',
                         'effect': {'spell_projectile_count': 8}, 'color': (220, 120, 255)}),
                        ('missiles_homing', {'name': 'Perfect Tracking', 'description': '+50% homing strength',
                         'effect': {'spell_range_mult': 1.5}, 'color': (200, 100, 255)}),
                    ])
                elif player.current_spell == SpellType.CHAIN_LIGHTNING:
                    available.extend([
                        ('chain_count', {'name': 'Forked Lightning', 'description': 'Chain to 8 enemies',
                         'effect': {'spell_chain_count': 8}, 'color': (220, 220, 255)}),
                        ('chain_range', {'name': 'Extended Chain', 'description': '+100% chain range',
                         'effect': {'spell_range_mult': 2.0}, 'color': (200, 200, 255)}),
                    ])
                elif player.current_spell == SpellType.FLAME_WAVE:
                    available.extend([
                        ('wave_width', {'name': 'Infernal Wave', 'description': 'Fire 11 projectiles',
                         'effect': {'spell_projectile_count': 11}, 'color': (255, 170, 120)}),
                        ('wave_pierce', {'name': 'Unstoppable Flames', 'description': 'Flames pierce all',
                         'effect': {'spell_pierce': True}, 'color': (255, 150, 100)}),
                    ])
                # Add more spell-specific upgrades as needed
        
        # ===== BOMBER UPGRADES =====
        elif player.player_class == PlayerClass.BOMBER:
            # Mine damage
            available.append(('bomber_damage', {
                'name': 'Bigger Bombs',
                'description': f'+{30 + floor * 5} mine damage',
                'effect': {'mine_damage': 30 + floor * 5},
                'color': (255, 150, 50)
            }))
            
            # Mine radius
            available.append(('bomber_radius', {
                'name': 'Explosive Radius',
                'description': '+30 explosion radius',
                'effect': {'mine_radius': 30},
                'color': (255, 130, 70)
            }))
            
            # Mine charges
            if player.max_mine_charges < 8:
                available.append(('bomber_charges', {
                    'name': 'Mine Stock',
                    'description': f'+1 mine charge ({player.max_mine_charges + 1} total)',
                    'effect': {'mine_charges': 1},
                    'color': (255, 170, 90)
                }))
            
            # Mine cooldown
            if player.mine_cooldown > 0.5:
                available.append(('bomber_cooldown', {
                    'name': 'Quick Deployment',
                    'description': '-0.5s mine cooldown',
                    'effect': {'mine_cooldown_reduction': 0.5},
                    'color': (255, 140, 60)
                }))
            
            # Trigger time
            if player.mine_trigger_time > 1.0:
                available.append(('bomber_hair_trigger', {
                    'name': 'Hair Trigger',
                    'description': 'Mines explode 1s faster',
                    'effect': {'mine_trigger_time': -1.0},
                    'color': (255, 120, 50)
                }))
            
            # Cluster bombs
            if player.mine_cluster_count < 5:
                available.append(('bomber_cluster', {
                    'name': 'Cluster Bomb',
                    'description': f'Place {player.mine_cluster_count + 2} mines in pattern',
                    'effect': {'mine_clusters': player.mine_cluster_count + 2},
                    'color': (255, 180, 100)
                }))
            
            # Legendary combo
            available.append(('bomber_nuclear', {
                'name': 'Nuclear Option',
                'description': '+100 damage, +50 radius',
                'effect': {'mine_damage': 100, 'mine_radius': 50},
                'color': (255, 220, 150)
            }))
        
        # Filter out already offered
        available = [u for u in available if u[0] not in UpgradeGenerator.offered_upgrades]
        
        if not available:
            # Fallback
            available.append(('ability_fallback', {
                'name': 'Enhanced Ability',
                'description': 'Improved ability power',
                'effect': {},
                'color': (200, 200, 200)
            }))
        
        chosen = random.choice(available)
        UpgradeGenerator.offered_upgrades.add(chosen[0])
        
        data = chosen[1]
        return Upgrade(
            name=data['name'],
            upgrade_type=UpgradeType.ABILITY,
            description=data['description'],
            icon_color=data['color'],
            effect=data['effect'],
            rarity_color=(150, 200, 255)
        )
    
    @staticmethod
    @staticmethod
    def _generate_player_upgrade(floor: int, player: 'Player') -> Upgrade:
        """Generate a player stat upgrade"""
        available = []
        
        # Health upgrades (various tiers)
        available.append(('health1', {
            'name': 'Vitality Boost',
            'description': f'+{20 + floor * 5} max health',
            'effect': {'max_health': 20 + floor * 5},
            'color': (255, 100, 100)
        }))
        
        available.append(('health2', {
            'name': 'Fortified',
            'description': f'+{30 + floor * 8} max health',
            'effect': {'max_health': 30 + floor * 8},
            'color': (255, 50, 50)
        }))
        
        available.append(('health3', {
            'name': 'Titan\'s Endurance',
            'description': f'+{50 + floor * 10} max health',
            'effect': {'max_health': 50 + floor * 10},
            'color': (255, 0, 0)
        }))
        
        # Defense upgrades
        available.append(('defense1', {
            'name': 'Armor Plating',
            'description': f'+{2 + floor} defense',
            'effect': {'defense': 2 + floor},
            'color': (150, 150, 150)
        }))
        
        available.append(('defense2', {
            'name': 'Heavy Armor',
            'description': f'+{3 + floor * 1.5:.1f} defense',
            'effect': {'defense': 3 + floor * 1.5},
            'color': (100, 100, 120)
        }))
        
        available.append(('defense3', {
            'name': 'Impenetrable',
            'description': f'+{5 + floor * 2} defense',
            'effect': {'defense': 5 + floor * 2},
            'color': (80, 80, 100)
        }))
        
        # Speed upgrades
        if player.stats.speed < 450:
            available.append(('speed1', {
                'name': 'Swift Feet',
                'description': f'+{30 + floor * 5} movement speed',
                'effect': {'speed': 30 + floor * 5},
                'color': (100, 255, 100)
            }))
            
            available.append(('speed2', {
                'name': 'Lightning Step',
                'description': f'+{50 + floor * 8} movement speed',
                'effect': {'speed': 50 + floor * 8},
                'color': (80, 255, 80)
            }))
        
        # Health regeneration
        if player.health_regen < 20:
            available.append(('regen1', {
                'name': 'Regeneration',
                'description': f'+{2 + floor} HP per second',
                'effect': {'health_regen': 2 + floor},
                'color': (100, 255, 150)
            }))
            
            available.append(('regen2', {
                'name': 'Rapid Healing',
                'description': f'+{4 + floor * 2} HP per second',
                'effect': {'health_regen': 4 + floor * 2},
                'color': (80, 255, 130)
            }))
        
        # Thorns damage
        if player.thorns_damage < 40:
            available.append(('thorns1', {
                'name': 'Thorns',
                'description': f'Reflect {5 + floor * 2} damage to attackers',
                'effect': {'thorns': 5 + floor * 2},
                'color': (200, 100, 200)
            }))
            
            available.append(('thorns2', {
                'name': 'Iron Maiden',
                'description': f'Reflect {10 + floor * 4} damage to attackers',
                'effect': {'thorns': 10 + floor * 4},
                'color': (220, 80, 180)
            }))
        
        # Max HP percentage increase
        if not hasattr(player, 'max_hp_mult') or player.max_hp_mult < 2.0:
            available.append(('hp_mult', {
                'name': 'Giant\'s Blood',
                'description': '+25% maximum health',
                'effect': {'max_hp_mult': 0.25},
                'color': (255, 120, 120)
            }))
        
        # Damage reduction percentage
        if not hasattr(player, 'damage_reduction') or player.damage_reduction < 0.4:
            available.append(('damage_reduction', {
                'name': 'Stone Skin',
                'description': 'Reduce all damage by 15%',
                'effect': {'damage_reduction': 0.15},
                'color': (120, 120, 150)
            }))
        
        # Movement speed when low HP
        if not hasattr(player, 'low_hp_speed') or player.low_hp_speed == 0:
            available.append(('low_hp_speed', {
                'name': 'Adrenaline Rush',
                'description': '+100 speed when below 30% HP',
                'effect': {'low_hp_speed': 100, 'low_hp_threshold': 0.3},
                'color': (255, 200, 100)
            }))
        
        # Combo upgrades
        available.append(('tank_combo1', {
            'name': 'Tank Build',
            'description': f'+{15 + floor * 3} HP, +{1 + floor * 0.5:.1f} defense',
            'effect': {'max_health': 15 + floor * 3, 'defense': 1 + floor * 0.5},
            'color': (200, 150, 150)
        }))
        
        available.append(('tank_combo2', {
            'name': 'Juggernaut',
            'description': f'+{25 + floor * 5} HP, +{2 + floor} defense',
            'effect': {'max_health': 25 + floor * 5, 'defense': 2 + floor},
            'color': (220, 130, 130)
        }))
        
        available.append(('speed_combo', {
            'name': 'Agile Fighter',
            'description': f'+{20 + floor * 3} speed, +{1 + floor} HP/s',
            'effect': {'speed': 20 + floor * 3, 'health_regen': 1 + floor},
            'color': (150, 255, 150)
        }))
        
        available.append(('balanced_combo', {
            'name': 'Well-Rounded',
            'description': f'+{15 + floor * 2} HP, +{15 + floor * 2} speed, +1 defense',
            'effect': {'max_health': 15 + floor * 2, 'speed': 15 + floor * 2, 'defense': 1},
            'color': (180, 180, 200)
        }))
        
        available.append(('regen_combo', {
            'name': 'Immortal',
            'description': f'+{10 + floor * 2} HP, +{2 + floor} HP/s',
            'effect': {'max_health': 10 + floor * 2, 'health_regen': 2 + floor},
            'color': (120, 255, 180)
        }))
        
        # Filter out already offered
        available = [u for u in available if u[0] not in UpgradeGenerator.offered_upgrades]
        
        if not available:
            # Fallback
            available.append(('health_fallback', {
                'name': 'Health Up',
                'description': f'+{15 + floor * 3} max health',
                'effect': {'max_health': 15 + floor * 3},
                'color': (255, 120, 120)
            }))
        
        chosen = random.choice(available)
        UpgradeGenerator.offered_upgrades.add(chosen[0])
        
        data = chosen[1]
        return Upgrade(
            name=data['name'],
            upgrade_type=UpgradeType.PLAYER,
            description=data['description'],
            icon_color=data['color'],
            effect=data['effect'],
            rarity_color=(100, 255, 100)
        )

# =============================================================================
# ITEM DROP
# =============================================================================

class ItemDrop(Entity):
    """Item that can be picked up"""
    def __init__(self, pos: Vec2, item: Item):
        super().__init__(pos, 8, item.icon_color)
        self.item = item
        self.bob_offset = random.uniform(0, math.pi * 2)
        self.time = 0
    
    def update(self, dt: float, dungeon: 'Dungeon'):
        self.time += dt
    
    def draw(self, screen, camera_offset: Vec2):
        # Bobbing animation
        bob = math.sin(self.time * 3 + self.bob_offset) * 3
        pos = self.pos - camera_offset
        pos.y += bob
        
        # Glow effect
        glow_radius = int(self.size + 4)
        glow_surf = pygame.Surface((glow_radius * 4, glow_radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 50), 
                          (glow_radius * 2, glow_radius * 2), glow_radius * 2)
        screen.blit(glow_surf, (int(pos.x - glow_radius * 2), int(pos.y - glow_radius * 2)))
        
        # Item
        pygame.draw.circle(screen, self.color, pos.to_int_tuple(), int(self.size))
        
        # Rarity indicator
        rarity_color = self.item.rarity.value[1]
        pygame.draw.circle(screen, rarity_color, pos.to_int_tuple(), int(self.size), 2)

# =============================================================================
# ITEM GENERATION
# =============================================================================

class ItemGenerator:
    """Procedurally generates items"""
    
    WEAPON_PREFIXES = ["Sharp", "Heavy", "Swift", "Burning", "Frozen", "Electric", 
                      "Deadly", "Ancient", "Cursed", "Blessed"]
    WEAPON_NAMES = ["Blade", "Hammer", "Staff", "Bow", "Wand", "Sword", "Axe"]
    
    PASSIVE_PREFIXES = ["Sturdy", "Light", "Tough", "Quick", "Strong"]
    PASSIVE_NAMES = ["Armor", "Boots", "Ring", "Amulet", "Shield", "Cloak"]
    
    @staticmethod
    def generate_weapon(floor: int, rarity: ItemRarity) -> Item:
        """Generate a weapon"""
        mult = rarity.value[2] * (1 + floor * 0.1)
        
        damage_bonus = random.uniform(5, 15) * mult
        speed_bonus = random.uniform(-0.05, 0.05) * mult
        
        name = f"{random.choice(ItemGenerator.WEAPON_PREFIXES)} {random.choice(ItemGenerator.WEAPON_NAMES)}"
        
        return Item(
            name=name,
            item_type=ItemType.WEAPON,
            rarity=rarity,
            stats_modifier={
                "damage": damage_bonus,
                "attack_speed": speed_bonus
            },
            description=f"+{damage_bonus:.1f} damage",
            icon_color=rarity.value[1]
        )
    
    @staticmethod
    def generate_passive(floor: int, rarity: ItemRarity) -> Item:
        """Generate a passive item"""
        mult = rarity.value[2] * (1 + floor * 0.1)
        
        # Random stat boost
        stat_choice = random.choice(["health", "defense", "speed"])
        
        if stat_choice == "health":
            bonus = random.uniform(20, 40) * mult
            stats = {"max_health": bonus}
            desc = f"+{bonus:.0f} max health"
        elif stat_choice == "defense":
            bonus = random.uniform(2, 5) * mult
            stats = {"defense": bonus}
            desc = f"+{bonus:.1f} defense"
        else:
            bonus = random.uniform(20, 40) * mult
            stats = {"speed": bonus}
            desc = f"+{bonus:.0f} speed"
        
        name = f"{random.choice(ItemGenerator.PASSIVE_PREFIXES)} {random.choice(ItemGenerator.PASSIVE_NAMES)}"
        
        return Item(
            name=name,
            item_type=ItemType.PASSIVE,
            rarity=rarity,
            stats_modifier=stats,
            description=desc,
            icon_color=rarity.value[1]
        )
    
    @staticmethod
    def generate_item(floor: int) -> Item:
        """Generate a random item with rarity"""
        # Rarity chances (better items on deeper floors)
        floor_bonus = min(floor * 0.05, 0.3)
        
        roll = random.random()
        if roll < 0.5 - floor_bonus:
            rarity = ItemRarity.COMMON
        elif roll < 0.85:
            rarity = ItemRarity.RARE
        else:
            rarity = ItemRarity.LEGENDARY
        
        # Type
        if random.random() < 0.6:
            return ItemGenerator.generate_weapon(floor, rarity)
        else:
            return ItemGenerator.generate_passive(floor, rarity)

# =============================================================================
# DUNGEON (Map + Fog of War)
# =============================================================================

class Dungeon:
    """Dungeon with fog of war"""
    def __init__(self, width: int, height: int, floor_number: int, seed: Optional[int] = None):
        self.width = width
        self.height = height
        self.floor_number = floor_number
        
        # Generate dungeon
        generator = DungeonGenerator(width, height, seed)
        self.rooms, self.tiles = generator.generate()
        
        # Fog of war (0 = unexplored, 1 = explored but not visible, 2 = visible)
        self.fog = [[0 for _ in range(width)] for _ in range(height)]
        
        # Exit location (last room)
        exit_room = self.rooms[-1]
        self.exit_pos = Vec2(
            exit_room.center_x * TILE_SIZE + TILE_SIZE // 2,
            exit_room.center_y * TILE_SIZE + TILE_SIZE // 2
        )
    
    def is_wall(self, tile_x: int, tile_y: int) -> bool:
        """Check if a tile is a wall"""
        if tile_x < 0 or tile_x >= self.width or tile_y < 0 or tile_y >= self.height:
            return True
        return self.tiles[tile_y][tile_x] == 1
    
    def update_fog(self, player_pos: Vec2):
        """Update fog of war around player"""
        player_tile_x = int(player_pos.x // TILE_SIZE)
        player_tile_y = int(player_pos.y // TILE_SIZE)
        
        # Reset visibility
        for y in range(self.height):
            for x in range(self.width):
                if self.fog[y][x] == 2:
                    self.fog[y][x] = 1
        
        # Set visible tiles around player
        for dy in range(-FOV_RADIUS, FOV_RADIUS + 1):
            for dx in range(-FOV_RADIUS, FOV_RADIUS + 1):
                tile_x = player_tile_x + dx
                tile_y = player_tile_y + dy
                
                if 0 <= tile_x < self.width and 0 <= tile_y < self.height:
                    # Distance check
                    dist = math.sqrt(dx * dx + dy * dy)
                    if dist <= FOV_RADIUS:
                        self.fog[tile_y][tile_x] = 2
    
    def draw(self, screen, camera_offset: Vec2):
        """Draw dungeon with fog of war"""
        # Calculate visible tile range
        start_x = max(0, int(camera_offset.x // TILE_SIZE) - 1)
        start_y = max(0, int(camera_offset.y // TILE_SIZE) - 1)
        end_x = min(self.width, int((camera_offset.x + SCREEN_WIDTH) // TILE_SIZE) + 2)
        end_y = min(self.height, int((camera_offset.y + SCREEN_HEIGHT) // TILE_SIZE) + 2)
        
        for y in range(start_y, end_y):
            for x in range(start_x, end_x):
                fog_state = self.fog[y][x]
                
                if fog_state == 0:
                    continue  # Not explored
                
                screen_x = x * TILE_SIZE - camera_offset.x
                screen_y = y * TILE_SIZE - camera_offset.y
                
                # Draw tile
                color = COLOR_WALL if self.tiles[y][x] == 1 else COLOR_FLOOR
                
                # Darken if not currently visible
                if fog_state == 1:
                    color = tuple(c // 3 for c in color)
                
                pygame.draw.rect(screen, color, 
                               (screen_x, screen_y, TILE_SIZE, TILE_SIZE))
                
                # Draw grid lines
                if fog_state == 2:
                    pygame.draw.rect(screen, (color[0] + 10, color[1] + 10, color[2] + 10),
                                   (screen_x, screen_y, TILE_SIZE, TILE_SIZE), 1)
        
        # Draw exit
        if self.fog[int(self.exit_pos.y // TILE_SIZE)][int(self.exit_pos.x // TILE_SIZE)] > 0:
            exit_screen = self.exit_pos - camera_offset
            pygame.draw.circle(screen, COLOR_EXIT, exit_screen.to_int_tuple(), 16)
            pygame.draw.circle(screen, (0, 0, 0), exit_screen.to_int_tuple(), 12)
            pygame.draw.circle(screen, COLOR_EXIT, exit_screen.to_int_tuple(), 8)

# =============================================================================
# CAMERA
# =============================================================================

class Camera:
    """Smooth following camera"""
    def __init__(self):
        self.offset = Vec2(0, 0)
        self.shake_amount = 0
        self.shake_duration = 0
    
    def update(self, target: Vec2, dt: float):
        """Update camera to follow target"""
        # Target offset (center on screen)
        target_offset = Vec2(
            target.x - SCREEN_WIDTH / 2,
            target.y - SCREEN_HEIGHT / 2
        )
        
        # Smooth lerp
        lerp_speed = 5
        self.offset.x += (target_offset.x - self.offset.x) * lerp_speed * dt
        self.offset.y += (target_offset.y - self.offset.y) * lerp_speed * dt
        
        # Screen shake
        if self.shake_duration > 0:
            self.shake_duration -= dt
            self.offset.x += random.uniform(-self.shake_amount, self.shake_amount)
            self.offset.y += random.uniform(-self.shake_amount, self.shake_amount)
    
    def shake(self, amount: float, duration: float):
        """Add screen shake"""
        self.shake_amount = amount
        self.shake_duration = duration

# =============================================================================
# UI SYSTEM
# =============================================================================

class UI:
    """User interface renderer"""
    def __init__(self):
        self.font_small = pygame.font.Font(None, 24)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_large = pygame.font.Font(None, 48)
        self.font_title = pygame.font.Font(None, 72)
    
    def draw_text(self, screen, text: str, pos: Tuple[int, int], 
                  font: pygame.font.Font, color: Tuple[int, int, int] = COLOR_TEXT,
                  center: bool = False):
        """Draw text"""
        surf = font.render(text, True, color)
        rect = surf.get_rect()
        if center:
            rect.center = pos
        else:
            rect.topleft = pos
        screen.blit(surf, rect)
    
    def draw_hud(self, screen, player: Player, floor: int):
        """Draw player HUD"""
        margin = 20
        
        # Health bar
        bar_width = 300
        bar_height = 30
        bar_x = margin
        bar_y = margin
        
        # Background
        pygame.draw.rect(screen, COLOR_HEALTH_BG, 
                        (bar_x, bar_y, bar_width, bar_height))
        
        # Health
        health_pct = player.stats.health / player.stats.max_health
        health_width = int(bar_width * health_pct)
        pygame.draw.rect(screen, COLOR_HEALTH_BAR,
                        (bar_x, bar_y, health_width, bar_height))
        
        # Border
        pygame.draw.rect(screen, COLOR_TEXT,
                        (bar_x, bar_y, bar_width, bar_height), 2)
        
        # Health text
        health_text = f"{int(player.stats.health)}/{int(player.stats.max_health)}"
        self.draw_text(screen, health_text, 
                      (bar_x + bar_width // 2, bar_y + bar_height // 2),
                      self.font_small, COLOR_TEXT, center=True)
        
        # Floor number
        floor_text = f"Floor {floor}"
        self.draw_text(screen, floor_text, (SCREEN_WIDTH - margin, margin),
                      self.font_medium, COLOR_TEXT)
        floor_surf = self.font_medium.render(floor_text, True, COLOR_TEXT)
        floor_rect = floor_surf.get_rect()
        floor_rect.topright = (SCREEN_WIDTH - margin, margin)
        screen.blit(floor_surf, floor_rect)
        
        # Cooldown indicators
        cd_y = bar_y + bar_height + 10
        
        # Class-specific ability display
        if player.player_class == PlayerClass.SCOUT:
            # Dash charges display
            dash_text = f"Dash: {player.dash_charges}/{player.max_dash_charges}"
            if player.dash_charges == 0:
                dash_color = (150, 150, 150)
                if player.dash_cooldown > 0:
                    dash_text += f" ({player.dash_cooldown:.1f}s)"
            else:
                dash_color = (100, 255, 100)
            self.draw_text(screen, dash_text, (bar_x, cd_y), self.font_small, dash_color)
        
        elif player.player_class == PlayerClass.MAGE:
            # Mana bar
            mana_bar_width = 200
            mana_bar_height = 20
            pygame.draw.rect(screen, (30, 30, 60), 
                           (bar_x, cd_y, mana_bar_width, mana_bar_height))
            mana_pct = player.mana / player.max_mana if player.max_mana > 0 else 0
            mana_width = int(mana_bar_width * mana_pct)
            pygame.draw.rect(screen, (100, 100, 255),
                           (bar_x, cd_y, mana_width, mana_bar_height))
            pygame.draw.rect(screen, COLOR_TEXT,
                           (bar_x, cd_y, mana_bar_width, mana_bar_height), 1)
            mana_text = f"Mana: {int(player.mana)}/{int(player.max_mana)}"
            self.draw_text(screen, mana_text, 
                         (bar_x + mana_bar_width // 2, cd_y + mana_bar_height // 2),
                         self.font_small, COLOR_TEXT, center=True)
            
            # Current spell and mana cost
            cd_y += mana_bar_height + 5
            if player.current_spell:
                # Show mana cost for current spell
                mana_costs = {
                    SpellType.FIREBALL: 15, SpellType.ICE_SHARD: 12, SpellType.LIGHTNING_BOLT: 25,
                    SpellType.METEOR: 35, SpellType.FROST_NOVA: 30, SpellType.CHAIN_LIGHTNING: 40,
                    SpellType.ARCANE_MISSILES: 20, SpellType.FLAME_WAVE: 18, SpellType.TELEPORT: 25,
                    SpellType.TIME_STOP: 50, SpellType.POISON_CLOUD: 20, SpellType.VOID_ZONE: 25,
                    SpellType.HEAL: 40, SpellType.WIND_BLAST: 15, SpellType.GRAVITY_WELL: 30,
                    SpellType.ARCANE_EXPLOSION: 45, SpellType.METEOR_SHOWER: 60, SpellType.THUNDER_STORM: 50,
                    SpellType.INFERNO: 55, SpellType.BLIZZARD: 50, SpellType.DEATH_RAY: 35,
                }
                base_cost = mana_costs.get(player.current_spell, 20)
                actual_cost = int(base_cost * player.spell_mana_cost_mult)
                
                spell_name = player.current_spell.value.replace('_', ' ').title()
                spell_text = f"{spell_name}: {actual_cost} mana"
                # Color based on if player can afford it
                if player.mana >= actual_cost:
                    spell_color = (200, 100, 255)
                else:
                    spell_color = (150, 150, 150)
                self.draw_text(screen, spell_text, (bar_x, cd_y), self.font_small, spell_color)
            else:
                self.draw_text(screen, "No spell selected", (bar_x, cd_y), 
                             self.font_small, (150, 150, 150))
        
        elif player.player_class == PlayerClass.BOMBER:
            # Mine charges display
            mine_text = f"Mines: {player.mine_charges}/{player.max_mine_charges}"
            if player.mine_charges == 0:
                mine_color = (150, 150, 150)
                if player.mine_timer > 0:
                    mine_text += f" ({player.mine_timer:.1f}s)"
            else:
                mine_color = (255, 150, 50)
            self.draw_text(screen, mine_text, (bar_x, cd_y), self.font_small, mine_color)
        
        # Current stats display (right side)
        stats_x = SCREEN_WIDTH - margin - 200
        stats_y = bar_y
        
        stat_display = [
            f"DMG: {int(player.stats.damage)}",
            f"DEF: {int(player.stats.defense)}",
            f"SPD: {int(player.stats.speed)}"
        ]
        
        if player.projectile_count > 1:
            stat_display.append(f"Shots: {player.projectile_count}")
        if player.projectile_pierce:
            stat_display.append("Pierce")
        if player.lifesteal > 0:
            stat_display.append(f"Lifesteal: {int(player.lifesteal * 100)}%")
        if player.health_regen > 0:
            stat_display.append(f"Regen: {player.health_regen:.1f}/s")
        if player.dash_damage > 0:
            stat_display.append(f"Dash DMG: {int(player.dash_damage)}")
        
        for i, stat in enumerate(stat_display):
            self.draw_text(screen, stat, (stats_x, stats_y + i * 20), 
                          self.font_small, (180, 180, 200))
        
        # CRT effect status indicator (bottom left)
        if CRT_ENABLED:
            crt_text = "CRT: ON (F4 to toggle)"
            crt_color = (255, 200, 100)
        else:
            crt_text = "CRT: OFF (F4 to toggle)"
            crt_color = (150, 150, 150)
        self.draw_text(screen, crt_text, (margin, SCREEN_HEIGHT - margin - 20),
                      self.font_small, crt_color)
    
    def draw_menu(self, screen):
        """Draw main menu"""
        screen.fill(COLOR_BG)
        
        # Title
        self.draw_text(screen, "DEPTHS OF DECAY",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3),
                      self.font_title, COLOR_TEXT, center=True)
        
        # Instructions
        y = SCREEN_HEIGHT // 2
        self.draw_text(screen, "Press SPACE to Start",
                      (SCREEN_WIDTH // 2, y),
                      self.font_medium, COLOR_TEXT, center=True)
        
        y += 50
        self.draw_text(screen, "Controls:",
                      (SCREEN_WIDTH // 2, y),
                      self.font_medium, COLOR_TEXT, center=True)
        
        y += 40
        controls = [
            "WASD/Arrows - Move",
            "Mouse - Aim",
            "Left Click - Shoot",
            "Space - Dash",
            "ESC - Pause"
        ]
        for control in controls:
            self.draw_text(screen, control,
                          (SCREEN_WIDTH // 2, y),
                          self.font_small, (180, 180, 190), center=True)
            y += 30
    

    
    def draw_class_selection(self, screen, selected_index: int):
        """Draw class selection screen"""
        screen.fill(COLOR_BG)
        
        # Title
        self.draw_text(screen, "CHOOSE YOUR CLASS",
                      (SCREEN_WIDTH // 2, 80),
                      self.font_title, COLOR_TEXT, center=True)
        
        # Class cards
        classes = [
            ("SCOUT", "Fast & Agile", "Dash Ability", (100, 200, 255), [
                "Regular damage",
                "Normal attack speed",
                "Teleport dash",
                "8+ unique upgrades"
            ]),
            ("MAGE", "Arcane Power", "20+ Unique Spells", (200, 100, 255), [
                "Higher damage",
                "Slower attacks",
                "Mana system",
                "Fireball, Meteor, etc."
            ]),
            ("BOMBER", "Explosive Expert", "Mine Placement", (255, 150, 50), [
                "High damage",
                "Slow attacks",
                "Proximity mines",
                "Cluster bombs"
            ])
        ]
        
        card_width = 350
        card_height = 450
        spacing = 40
        start_x = (SCREEN_WIDTH - (card_width * 3 + spacing * 2)) // 2
        
        for i, (name, subtitle, ability, color, features) in enumerate(classes):
            x = start_x + i * (card_width + spacing)
            y = 180
            
            # Card background
            if i == selected_index:
                # Selected card - brighter
                bg_color = tuple(min(255, c + 30) for c in color)
                border_width = 6
                border_color = (255, 255, 255)
            else:
                # Unselected - dimmer
                bg_color = tuple(c // 2 for c in color)
                border_width = 3
                border_color = color
            
            # Draw card
            card_rect = pygame.Rect(x, y, card_width, card_height)
            pygame.draw.rect(screen, bg_color, card_rect)
            pygame.draw.rect(screen, border_color, card_rect, border_width)
            
            # Class name
            self.draw_text(screen, name,
                          (x + card_width // 2, y + 40),
                          self.font_large, (255, 255, 255), center=True)
            
            # Subtitle
            self.draw_text(screen, subtitle,
                          (x + card_width // 2, y + 85),
                          self.font_small, (220, 220, 220), center=True)
            
            # Ability
            self.draw_text(screen, ability,
                          (x + card_width // 2, y + 115),
                          self.font_medium, color, center=True)
            
            # Class icon (large circle)
            icon_y = y + 200
            pygame.draw.circle(screen, color,
                             (x + card_width // 2, icon_y), 50)
            pygame.draw.circle(screen, (255, 255, 255),
                             (x + card_width // 2, icon_y), 50, 3)
            
            # Features list
            feature_y = y + 280
            for feature in features:
                self.draw_text(screen, "• " + feature,
                              (x + card_width // 2, feature_y),
                              self.font_small, (200, 200, 200), center=True)
                feature_y += 25
            
            if i == selected_index:
                # Selection indicator
                self.draw_text(screen, "▼ SELECTED ▼",
                              (x + card_width // 2, y + card_height - 30),
                              self.font_medium, (255, 255, 100), center=True)
        
        # Instructions
        self.draw_text(screen, "← → or A/D to select  |  SPACE/ENTER to confirm",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40),
                      self.font_medium, COLOR_TEXT, center=True)

    def draw_pause(self, screen):
        """Draw pause overlay"""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        self.draw_text(screen, "PAUSED",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50),
                      self.font_large, COLOR_TEXT, center=True)
        
        self.draw_text(screen, "Press ESC to resume",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20),
                      self.font_small, (180, 180, 190), center=True)
        
        self.draw_text(screen, "Press Q to quit to menu",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50),
                      self.font_small, (180, 180, 190), center=True)
    
    def draw_death(self, screen, player: Player, floor: int):
        """Draw death screen"""
        screen.fill(COLOR_BG)
        
        self.draw_text(screen, "YOU DIED",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4),
                      self.font_title, (255, 50, 50), center=True)
        
        # Stats
        y = SCREEN_HEIGHT // 2 - 100
        stats = [
            f"Floor Reached: {floor}",
            f"Enemies Killed: {player.kills}",
            f"Items Collected: {player.items_collected}",
            f"Damage Dealt: {int(player.damage_dealt)}",
            f"Damage Taken: {int(player.damage_taken)}"
        ]
        
        for stat in stats:
            self.draw_text(screen, stat,
                          (SCREEN_WIDTH // 2, y),
                          self.font_medium, COLOR_TEXT, center=True)
            y += 40
        
        y += 40
        self.draw_text(screen, "Press SPACE to return to menu",
                      (SCREEN_WIDTH // 2, y),
                      self.font_small, (180, 180, 190), center=True)
    
    def draw_upgrade_choice(self, screen, upgrades: List[Upgrade], floor: int):
        """Draw upgrade selection screen"""
        screen.fill(COLOR_BG)
        
        # Title
        self.draw_text(screen, f"FLOOR {floor} COMPLETE",
                      (SCREEN_WIDTH // 2, 80),
                      self.font_large, COLOR_TEXT, center=True)
        
        self.draw_text(screen, "Choose Your Upgrade",
                      (SCREEN_WIDTH // 2, 140),
                      self.font_medium, (200, 200, 210), center=True)
        
        # Draw three upgrade cards
        card_width = 350
        card_height = 200
        spacing = 30
        total_width = card_width * 3 + spacing * 2
        start_x = (SCREEN_WIDTH - total_width) // 2
        card_y = SCREEN_HEIGHT // 2 - 50
        
        mouse_x, mouse_y = pygame.mouse.get_pos()
        
        for i, upgrade in enumerate(upgrades):
            card_x = start_x + i * (card_width + spacing)
            
            # Check if mouse is hovering
            is_hovering = (card_x <= mouse_x <= card_x + card_width and
                          card_y <= mouse_y <= card_y + card_height)
            
            # Card background
            card_color = (50, 50, 60) if not is_hovering else (70, 70, 85)
            pygame.draw.rect(screen, card_color,
                           (card_x, card_y, card_width, card_height))
            
            # Card border (category color)
            border_color = upgrade.rarity_color
            pygame.draw.rect(screen, border_color,
                           (card_x, card_y, card_width, card_height), 3)
            
            # Category label
            category_text = upgrade.upgrade_type.value.upper()
            category_y = card_y + 15
            self.draw_text(screen, category_text,
                          (card_x + card_width // 2, category_y),
                          self.font_small, border_color, center=True)
            
            # Icon (colored circle)
            icon_y = card_y + 60
            pygame.draw.circle(screen, upgrade.icon_color,
                             (card_x + card_width // 2, icon_y), 25)
            
            # Upgrade name
            name_y = card_y + 100
            self.draw_text(screen, upgrade.name,
                          (card_x + card_width // 2, name_y),
                          self.font_medium, COLOR_TEXT, center=True)
            
            # Description (word wrap)
            desc_y = card_y + 135
            words = upgrade.description.split()
            lines = []
            current_line = []
            
            for word in words:
                current_line.append(word)
                test_line = ' '.join(current_line)
                test_surf = self.font_small.render(test_line, True, COLOR_TEXT)
                if test_surf.get_width() > card_width - 20:
                    current_line.pop()
                    lines.append(' '.join(current_line))
                    current_line = [word]
            
            if current_line:
                lines.append(' '.join(current_line))
            
            for line in lines:
                self.draw_text(screen, line,
                              (card_x + card_width // 2, desc_y),
                              self.font_small, (180, 180, 190), center=True)
                desc_y += 22
            
            # Number indicator
            number_text = f"[{i + 1}]"
            self.draw_text(screen, number_text,
                          (card_x + 15, card_y + card_height - 25),
                          self.font_small, (150, 150, 160))
        
        # Instructions
        self.draw_text(screen, "Click on a card or press 1, 2, or 3 to choose",
                      (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 60),
                      self.font_small, (150, 150, 160), center=True)

# =============================================================================
# CRT/OLD TV SHADER
# =============================================================================

class CRTShader:
    """Apply CRT/Old TV effects including fisheye distortion, scanlines, and vignette"""
    
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        
        # Pre-compute barrel distortion lookup table (one-time cost)
        self.distortion_map = self._create_distortion_map()
        
        # Pre-create scanline surface for performance
        self.scanline_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(0, height, 2):
            alpha = int(255 * CRT_SCANLINE_INTENSITY)
            pygame.draw.line(self.scanline_surface, (0, 0, 0, alpha), (0, y), (width, y))
        
        # Pre-create vignette surface
        self.vignette_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        cx = width / 2
        cy = height / 2
        max_dist = math.sqrt(cx * cx + cy * cy)
        
        for i in range(100):
            progress = i / 100.0
            radius = int(max_dist * (1 - progress))
            alpha = int(255 * CRT_VIGNETTE_STRENGTH * progress * progress)
            if alpha > 0:
                color = (0, 0, 0, min(255, alpha))
                pygame.draw.circle(self.vignette_surface, color, (int(cx), int(cy)), radius, 2)
    
    def _create_distortion_map(self):
        """Pre-compute barrel distortion mapping for every pixel (one-time cost at startup)"""
        distortion_map = {}
        
        cx = self.width / 2
        cy = self.height / 2
        
        for y in range(self.height):
            for x in range(self.width):
                # Normalize coordinates to -1 to 1
                nx = (x - cx) / cx
                ny = (y - cy) / cy
                
                # Calculate distance from center
                r = math.sqrt(nx * nx + ny * ny)
                
                # Apply barrel distortion formula: r' = r * (1 + k * r^2)
                r_distorted = r * (1 + CRT_DISTORTION * r * r)
                
                # Convert back to pixel coordinates
                if r > 0:
                    theta = math.atan2(ny, nx)
                    src_x = int(cx + r_distorted * math.cos(theta) * cx)
                    src_y = int(cy + r_distorted * math.sin(theta) * cy)
                    
                    # Bounds check
                    if 0 <= src_x < self.width and 0 <= src_y < self.height:
                        distortion_map[(x, y)] = (src_x, src_y)
                    else:
                        distortion_map[(x, y)] = None  # Out of bounds = black
                else:
                    distortion_map[(x, y)] = (x, y)
        
        return distortion_map
    
    def apply_barrel_distortion(self, source_surface: pygame.Surface) -> pygame.Surface:
        """Apply true barrel distortion using surfarray (numpy-fast!)"""
        if not CRT_ENABLED:
            return source_surface
        
        output = pygame.Surface((self.width, self.height))
        
        # Use surfarray for numpy-speed pixel access
        src_array = pygame.surfarray.array3d(source_surface)
        dst_array = pygame.surfarray.pixels3d(output)
        
        # Copy pixels using pre-computed map
        for y in range(self.height):
            for x in range(self.width):
                src_coords = self.distortion_map[(x, y)]
                if src_coords:
                    src_x, src_y = src_coords
                    dst_array[x, y] = src_array[src_x, src_y]
                else:
                    dst_array[x, y] = [0, 0, 0]  # Black for out of bounds
        
        # Release array references
        del dst_array
        
        return output
    
    def apply_all_effects(self, source_surface: pygame.Surface) -> pygame.Surface:
        """Apply all CRT effects in sequence"""
        if not CRT_ENABLED:
            return source_surface
        
        # Apply true barrel distortion with lookup table
        result = self.apply_barrel_distortion(source_surface)
        
        # Apply pre-rendered scanlines (super fast blit)
        result.blit(self.scanline_surface, (0, 0))
        
        # Apply pre-rendered vignette (super fast blit)
        result.blit(self.vignette_surface, (0, 0))
        
        return result

# =============================================================================
# GAME MANAGER
# =============================================================================

class Game:
    """Main game manager"""
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.NOFRAME)
        pygame.display.set_caption("Depths of Decay")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # CRT shader for old TV effect
        self.crt_shader = CRTShader(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.render_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        
        # Class selection
        self.selected_class = PlayerClass.SCOUT
        self.selected_class_index = 0
        
        self.state = GameState.MENU
        self.ui = UI()
        
        # Game objects
        self.dungeon: Optional[Dungeon] = None
        self.player: Optional[Player] = None
        self.enemies: List[Enemy] = []
        self.projectiles: List[Projectile] = []
        self.items: List[ItemDrop] = []
        self.blackholes: List[BlackHole] = []
        self.mines: List[dict] = []  # Bomber mines
        self.spell_zones: List[dict] = []  # Mage spell zones (meteor, poison cloud, etc.)
        
        self.particles = ParticleSystem()
        self.camera = Camera()
        
        self.floor_number = 1
        self.debug_mode = False
        
        # Upgrade system
        self.available_upgrades: List[Upgrade] = []
        self.selected_upgrade_index = 0
        
        # Room regeneration cooldown
        self.room_regen_cooldown = 0
        
        # Audio hooks (can be expanded with pygame.mixer)
        self.sound_enabled = False
    
    def new_game(self):
        """Start a new game"""
        self.floor_number = 1
        self.player = None  # Reset player so new_floor creates a fresh one
        UpgradeGenerator.reset()  # Reset upgrade tracking
        
        # Generate the dungeon but don't create player yet
        seed = random.randint(0, 999999) if FLOOR_SEED_ENABLED else None
        self.dungeon = Dungeon(80, 60, self.floor_number, seed)
        
        # Go to class selection - player will be created when class is chosen
        self.state = GameState.CLASS_SELECTION
        self.selected_class_index = 0
        self.selected_class = PlayerClass.SCOUT
    
    def new_floor(self):
        """Generate a new floor"""
        # Generate dungeon
        seed = random.randint(0, 999999) if FLOOR_SEED_ENABLED else None
        self.dungeon = Dungeon(80, 60, self.floor_number, seed)
        
        # Place player in first room (preserve existing player or create new one)
        start_room = self.dungeon.rooms[0]
        spawn_pos = Vec2(
            start_room.center_x * TILE_SIZE + TILE_SIZE // 2,
            start_room.center_y * TILE_SIZE + TILE_SIZE // 2
        )
        
        if self.player is None:
            # First floor - create new player with selected class
            self.player = Player(spawn_pos, self.selected_class)
        else:
            # Subsequent floors - just move player to spawn
            self.player.pos = spawn_pos
            # Give 3 seconds of spawn immunity
            self.player.invulnerable_time = 3.0
        
        # Clear entities
        self.enemies.clear()
        self.projectiles.clear()
        self.items.clear()
        self.blackholes.clear()
        self.mines.clear()
        self.spell_zones.clear()
        self.particles = ParticleSystem()
        
        # Spawn enemies
        self._spawn_enemies()
        
        # Spawn items
        self._spawn_items()
        
        # Reset camera
        self.camera.offset = Vec2(
            self.player.pos.x - SCREEN_WIDTH / 2,
            self.player.pos.y - SCREEN_HEIGHT / 2
        )
    
    def _spawn_enemies(self):
        """Spawn enemies in rooms"""
        floor = self.floor_number
        
        # Base multiplier increases with floor
        base_mult = 1.0 + (floor - 1) * 0.2
        
        # Exponential multiplier for late game
        if floor >= 8:
            base_mult *= 1.5
        if floor >= 12:
            base_mult *= 2.0
        if floor >= 16:
            base_mult *= 2.5
        
        # Base enemy counts scale aggressively
        enemy_counts = {
            EnemyType.BASIC: int((3 + floor * 1.5) * base_mult),
            EnemyType.RANGED: int((2 + floor) * base_mult),
        }
        
        # Unlock enemies progressively with MORE spawns
        if floor >= 3:
            enemy_counts[EnemyType.ELITE] = int((1 + floor // 2) * base_mult)
        
        if floor >= 4:
            enemy_counts[EnemyType.TANK] = int((1 + floor // 3) * base_mult)
        
        if floor >= 5:
            enemy_counts[EnemyType.CHARGER] = int((1 + floor // 3) * base_mult)
            enemy_counts[EnemyType.SPLITTER] = int((2 + floor // 3) * base_mult)
        
        if floor >= 6:
            enemy_counts[EnemyType.SNIPER] = int((1 + floor // 4) * base_mult)
            enemy_counts[EnemyType.SHIELDER] = int((1 + floor // 4) * base_mult)
        
        if floor >= 7:
            enemy_counts[EnemyType.TELEPORTER] = int((1 + floor // 4) * base_mult)
            enemy_counts[EnemyType.BERSERKER] = int((1 + floor // 4) * base_mult)
        
        if floor >= 8:
            enemy_counts[EnemyType.SUMMONER] = int((1 + floor // 5) * base_mult)
        
        # Late game enemy spam
        if floor >= 10:
            # Double all counts
            for enemy_type in list(enemy_counts.keys()):
                enemy_counts[enemy_type] = int(enemy_counts[enemy_type] * 1.8)
        
        if floor >= 15:
            # Triple all counts - absolute chaos
            for enemy_type in list(enemy_counts.keys()):
                enemy_counts[enemy_type] = int(enemy_counts[enemy_type] * 2.0)
        
        # Boss on every 5th floor + MORE regular enemies
        if floor % 5 == 0:
            enemy_counts[EnemyType.BOSS] = 1
            # Boss floors have even more enemies
            for enemy_type in list(enemy_counts.keys()):
                if enemy_type != EnemyType.BOSS:
                    enemy_counts[enemy_type] = int(enemy_counts[enemy_type] * 1.5)
        
        # Mini-bosses on floors 3, 7, 13, 17
        if floor in [3, 7, 13, 17]:
            enemy_counts[EnemyType.ELITE] = int(enemy_counts.get(EnemyType.ELITE, 0) + 3)
            enemy_counts[EnemyType.BERSERKER] = enemy_counts.get(EnemyType.BERSERKER, 0) + 2
        
        # Skip first room (player spawn)
        available_rooms = self.dungeon.rooms[1:]
        
        for enemy_type, count in enemy_counts.items():
            for _ in range(count):
                if not available_rooms:
                    break
                
                room = random.choice(available_rooms)
                pos = Vec2(
                    random.randint(room.x + 1, room.x + room.width - 1) * TILE_SIZE + TILE_SIZE // 2,
                    random.randint(room.y + 1, room.y + room.height - 1) * TILE_SIZE + TILE_SIZE // 2
                )
                
                self.enemies.append(Enemy(pos, enemy_type, self.floor_number))
    
    def _spawn_items(self):
        """Spawn items in rooms"""
        item_count = 2 + self.floor_number // 2
        
        available_rooms = self.dungeon.rooms[1:-1]  # Skip first and last
        
        for _ in range(item_count):
            if not available_rooms:
                break
            
            room = random.choice(available_rooms)
            pos = Vec2(
                random.randint(room.x + 1, room.x + room.width - 1) * TILE_SIZE + TILE_SIZE // 2,
                random.randint(room.y + 1, room.y + room.height - 1) * TILE_SIZE + TILE_SIZE // 2
            )
            
            item = ItemGenerator.generate_item(self.floor_number)
            self.items.append(ItemDrop(pos, item))
    
    def _handle_enemy_death(self, enemy: Enemy):
        """Handle enemy death with special mechanics"""
        self.enemies.remove(enemy)
        self.player.kills += 1
        
        # Splitter splits into two smaller enemies
        if enemy.enemy_type == EnemyType.SPLITTER and not enemy.has_split:
            for i in range(2):
                angle = i * math.pi  # Opposite directions
                offset = Vec2(math.cos(angle), math.sin(angle)) * 30
                split_pos = enemy.pos + offset
                
                # Create smaller splitters that don't split again
                new_splitter = Enemy(split_pos, EnemyType.SPLITTER, self.floor_number)
                new_splitter.stats.max_health *= 0.5
                new_splitter.stats.health = new_splitter.stats.max_health
                new_splitter.stats.damage *= 0.7
                new_splitter.size = 6
                new_splitter.has_split = True  # Don't split again
                self.enemies.append(new_splitter)
            
            self.particles.emit(enemy.pos, (200, 100, 150), 40, 250)
    
    def handle_events(self):
        """Handle input events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F3:
                    self.debug_mode = not self.debug_mode
                elif event.key == pygame.K_F4:
                    # Toggle CRT effect (global variable)
                    global CRT_ENABLED
                    CRT_ENABLED = not CRT_ENABLED
                    status = "ENABLED" if CRT_ENABLED else "DISABLED"
                    print(f"CRT Effect: {status} (expect lag when enabled)")
                
                if self.state == GameState.MENU:
                    if event.key == pygame.K_SPACE:
                        self.new_game()
                
                elif self.state == GameState.CLASS_SELECTION:
                    if event.key == pygame.K_LEFT or event.key == pygame.K_a:
                        self.selected_class_index = (self.selected_class_index - 1) % 3
                        classes = [PlayerClass.SCOUT, PlayerClass.MAGE, PlayerClass.BOMBER]
                        self.selected_class = classes[self.selected_class_index]
                    elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                        self.selected_class_index = (self.selected_class_index + 1) % 3
                        classes = [PlayerClass.SCOUT, PlayerClass.MAGE, PlayerClass.BOMBER]
                        self.selected_class = classes[self.selected_class_index]
                    elif event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                        # Class selected - create player and start game
                        start_room = self.dungeon.rooms[0]
                        spawn_pos = Vec2(
                            start_room.center_x * TILE_SIZE + TILE_SIZE // 2,
                            start_room.center_y * TILE_SIZE + TILE_SIZE // 2
                        )
                        self.player = Player(spawn_pos, self.selected_class)
                        
                        # Initialize game entities
                        self.enemies.clear()
                        self.projectiles.clear()
                        self.items.clear()
                        self.blackholes.clear()
                        self.mines.clear()
                        self.spell_zones.clear()
                        self.particles = ParticleSystem()
                        
                        # Spawn enemies and items
                        self._spawn_enemies()
                        self._spawn_items()
                        
                        # Reset camera
                        self.camera.offset = Vec2(
                            self.player.pos.x - SCREEN_WIDTH / 2,
                            self.player.pos.y - SCREEN_HEIGHT / 2
                        )
                        
                        self.state = GameState.PLAYING
                
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.PAUSED
                    elif event.key == pygame.K_p:
                        # Regenerate room with 5 second cooldown
                        if self.room_regen_cooldown == 0:
                            self.new_floor()
                            self.room_regen_cooldown = 5.0
                    elif event.key == pygame.K_SPACE:
                        # Use class-specific ability
                        if self.player.player_class == PlayerClass.SCOUT:
                            if self.player.use_ability():
                                # Dash in movement direction or towards mouse
                                keys = pygame.key.get_pressed()
                                move_x = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - \
                                       (keys[pygame.K_a] or keys[pygame.K_LEFT])
                                move_y = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - \
                                       (keys[pygame.K_w] or keys[pygame.K_UP])
                                
                                if move_x == 0 and move_y == 0:
                                    # Dash towards mouse
                                    mouse_pos = Vec2(*pygame.mouse.get_pos())
                                    world_mouse = mouse_pos + self.camera.offset
                                    direction = (world_mouse - self.player.pos).normalize()
                                    self.player.velocity = direction * 300
                        
                        elif self.player.player_class == PlayerClass.MAGE:
                            mana_cost = self.player.use_ability()
                            if mana_cost > 0:  # Spell was cast successfully
                                # Cast current spell
                                mouse_pos = Vec2(*pygame.mouse.get_pos())
                                world_mouse = mouse_pos + self.camera.offset
                                direction = (world_mouse - self.player.pos).normalize()
                                base_damage = self.player.stats.damage * self.player.spell_damage_mult * 2.0
                                
                                # Debug: Print which spell is being cast and mana cost
                                if self.player.current_spell:
                                    print(f"Casting {self.player.current_spell.value} (Cost: {mana_cost:.1f} mana, Remaining: {self.player.mana:.1f})")
                                
                                # Different behavior per spell type
                                if self.player.current_spell == SpellType.FIREBALL:
                                    # Explosive fireball
                                    proj = Projectile(self.player.pos.copy(), direction, 400, base_damage,
                                                    (255, 100, 50), True, 10 * self.player.spell_size_mult, True)
                                    proj.explosion_radius = 60 * self.player.spell_size_mult
                                    proj.explosion_damage_mult = 1.2
                                    self.projectiles.append(proj)
                                    self.particles.emit(self.player.pos, (255, 100, 50), 20, 200)
                                
                                elif self.player.current_spell == SpellType.ICE_SHARD:
                                    # Freezing shard (implement as slower projectile)
                                    proj = Projectile(self.player.pos.copy(), direction, 500, base_damage * 0.8,
                                                    (100, 200, 255), True, 8 * self.player.spell_size_mult, True)
                                    self.projectiles.append(proj)
                                    self.particles.emit(self.player.pos, (100, 200, 255), 15, 150)
                                
                                elif self.player.current_spell == SpellType.ARCANE_MISSILES:
                                    # 5 homing missiles
                                    for i in range(5):
                                        angle_offset = (i - 2) * 0.2
                                        proj_dir = Vec2(
                                            math.cos(math.atan2(direction.y, direction.x) + angle_offset),
                                            math.sin(math.atan2(direction.y, direction.x) + angle_offset)
                                        )
                                        proj = Projectile(self.player.pos.copy(), proj_dir, 450, base_damage * 0.5,
                                                        (200, 100, 255), True, 6 * self.player.spell_size_mult, False)
                                        proj.homing_strength = 0.8
                                        self.projectiles.append(proj)
                                    self.particles.emit(self.player.pos, (200, 100, 255), 30, 200)
                                
                                elif self.player.current_spell == SpellType.FLAME_WAVE:
                                    # Wide spread of fire
                                    for i in range(7):
                                        angle_offset = (i - 3) * 0.3
                                        proj_dir = Vec2(
                                            math.cos(math.atan2(direction.y, direction.x) + angle_offset),
                                            math.sin(math.atan2(direction.y, direction.x) + angle_offset)
                                        )
                                        proj = Projectile(self.player.pos.copy(), proj_dir, 350, base_damage * 0.6,
                                                        (255, 150, 100), True, 8 * self.player.spell_size_mult, True)
                                        self.projectiles.append(proj)
                                    self.particles.emit(self.player.pos, (255, 150, 50), 40, 250)
                                
                                elif self.player.current_spell == SpellType.LIGHTNING_BOLT:
                                    # Instant strike on 3 closest enemies
                                    if self.enemies:
                                        enemies_by_dist = sorted(self.enemies, key=lambda e: e.pos.distance_to(self.player.pos))
                                        for enemy in enemies_by_dist[:3]:
                                            damage = enemy.take_damage(base_damage * 1.5, self.particles, self.player.pos)
                                            self.player.damage_dealt += damage
                                            if not enemy.alive:
                                                self._handle_enemy_death(enemy)
                                            # Lightning visual
                                            self.particles.emit(enemy.pos, (255, 255, 100), 30, 300)
                                    self.particles.emit(self.player.pos, (255, 255, 150), 25, 200)
                                
                                elif self.player.current_spell == SpellType.CHAIN_LIGHTNING:
                                    # Chain between 5 enemies
                                    if self.enemies:
                                        hit_enemies = []
                                        current_pos = self.player.pos
                                        for _ in range(5):
                                            closest = None
                                            min_dist = float('inf')
                                            for enemy in self.enemies:
                                                if enemy not in hit_enemies:
                                                    dist = enemy.pos.distance_to(current_pos)
                                                    if dist < min_dist and dist < 300:
                                                        min_dist = dist
                                                        closest = enemy
                                            if closest:
                                                hit_enemies.append(closest)
                                                damage = closest.take_damage(base_damage * 0.8, self.particles, current_pos)
                                                self.player.damage_dealt += damage
                                                if not closest.alive:
                                                    self._handle_enemy_death(closest)
                                                self.particles.emit(closest.pos, (200, 200, 255), 20, 200)
                                                current_pos = closest.pos
                                            else:
                                                break
                                
                                elif self.player.current_spell == SpellType.METEOR:
                                    # Create delayed explosion at mouse position
                                    zone_data = {
                                        'pos': world_mouse,
                                        'timer': 1.5,
                                        'damage': base_damage * 3.0,
                                        'radius': 100 * self.player.spell_size_mult,
                                        'color': (255, 150, 50)
                                    }
                                    self.spell_zones.append(zone_data)
                                    self.particles.emit(world_mouse, (255, 150, 50), 10, 100)
                                
                                elif self.player.current_spell == SpellType.FROST_NOVA:
                                    # Freeze all enemies in radius
                                    for enemy in self.enemies:
                                        dist = enemy.pos.distance_to(self.player.pos)
                                        if dist < 150 * self.player.spell_size_mult:
                                            damage = enemy.take_damage(base_damage, self.particles, self.player.pos)
                                            self.player.damage_dealt += damage
                                            if not enemy.alive:
                                                self._handle_enemy_death(enemy)
                                            self.particles.emit(enemy.pos, (150, 220, 255), 25, 200)
                                    self.particles.emit(self.player.pos, (100, 200, 255), 50, 300)
                                
                                elif self.player.current_spell == SpellType.DEATH_RAY:
                                    # Continuous beam (multiple projectiles in line)
                                    for i in range(10):
                                        proj = Projectile(
                                            self.player.pos + direction * (i * 30),
                                            direction, 800, base_damage * 0.3,
                                            (200, 50, 200), True, 12 * self.player.spell_size_mult, True
                                        )
                                        proj.lifetime = 0.3
                                        self.projectiles.append(proj)
                                    self.particles.emit(self.player.pos, (200, 50, 200), 40, 250)
                                
                                elif self.player.current_spell == SpellType.TELEPORT:
                                    # Blink to mouse position
                                    tile_x = int(world_mouse.x // TILE_SIZE)
                                    tile_y = int(world_mouse.y // TILE_SIZE)
                                    if not self.dungeon.is_wall(tile_x, tile_y):
                                        self.particles.emit(self.player.pos, (150, 100, 255), 30, 200)
                                        self.player.pos = world_mouse
                                        self.particles.emit(self.player.pos, (150, 100, 255), 30, 200)
                                
                                elif self.player.current_spell == SpellType.TIME_STOP:
                                    # Freeze enemies in large radius (stop their movement temporarily)
                                    # Implement as instant damage + stun effect
                                    for enemy in self.enemies:
                                        dist = enemy.pos.distance_to(self.player.pos)
                                        if dist < 200 * self.player.spell_size_mult:
                                            damage = enemy.take_damage(base_damage * 0.5, self.particles, self.player.pos)
                                            self.player.damage_dealt += damage
                                            if not enemy.alive:
                                                self._handle_enemy_death(enemy)
                                            self.particles.emit(enemy.pos, (100, 100, 200), 20, 150)
                                    self.particles.emit(self.player.pos, (100, 100, 200), 60, 350)
                                
                                elif self.player.current_spell == SpellType.POISON_CLOUD:
                                    # Create toxic cloud at mouse position (delayed damage zone)
                                    zone_data = {
                                        'pos': world_mouse,
                                        'timer': 3.0,  # Lasts 3 seconds
                                        'damage': base_damage * 0.5,  # DoT per second
                                        'radius': 80 * self.player.spell_size_mult,
                                        'color': (100, 255, 100)
                                    }
                                    self.spell_zones.append(zone_data)
                                    self.particles.emit(world_mouse, (100, 255, 100), 30, 200)
                                
                                elif self.player.current_spell == SpellType.VOID_ZONE:
                                    # Dark energy zone at mouse position
                                    zone_data = {
                                        'pos': world_mouse,
                                        'timer': 4.0,
                                        'damage': base_damage * 0.8,
                                        'radius': 90 * self.player.spell_size_mult,
                                        'color': (100, 50, 150)
                                    }
                                    self.spell_zones.append(zone_data)
                                    self.particles.emit(world_mouse, (100, 50, 150), 40, 250)
                                
                                elif self.player.current_spell == SpellType.HEAL:
                                    # Heal player
                                    heal_amount = self.player.stats.max_health * 0.3
                                    self.player.stats.heal(heal_amount)
                                    self.particles.emit(self.player.pos, (255, 220, 150), 50, 300)
                                
                                elif self.player.current_spell == SpellType.WIND_BLAST:
                                    # Push enemies away from player
                                    for enemy in self.enemies:
                                        dist = enemy.pos.distance_to(self.player.pos)
                                        if dist < 180 * self.player.spell_size_mult and dist > 0:
                                            # Push away
                                            push_dir = (enemy.pos - self.player.pos).normalize()
                                            enemy.pos = enemy.pos + push_dir * 100
                                            damage = enemy.take_damage(base_damage * 0.4, self.particles, self.player.pos)
                                            self.player.damage_dealt += damage
                                            if not enemy.alive:
                                                self._handle_enemy_death(enemy)
                                            self.particles.emit(enemy.pos, (200, 230, 255), 15, 150)
                                    self.particles.emit(self.player.pos, (200, 230, 255), 40, 250)
                                
                                elif self.player.current_spell == SpellType.GRAVITY_WELL:
                                    # Pull enemies toward a point
                                    for enemy in self.enemies:
                                        dist = enemy.pos.distance_to(world_mouse)
                                        if dist < 250 * self.player.spell_size_mult and dist > 20:
                                            # Pull toward mouse position
                                            pull_dir = (world_mouse - enemy.pos).normalize()
                                            enemy.pos = enemy.pos + pull_dir * 80
                                            damage = enemy.take_damage(base_damage * 0.6, self.particles, world_mouse)
                                            self.player.damage_dealt += damage
                                            if not enemy.alive:
                                                self._handle_enemy_death(enemy)
                                            self.particles.emit(enemy.pos, (150, 100, 200), 12, 120)
                                    self.particles.emit(world_mouse, (150, 100, 200), 50, 300)
                                
                                elif self.player.current_spell == SpellType.ARCANE_EXPLOSION:
                                    # Massive explosion at mouse position
                                    for enemy in self.enemies:
                                        dist = enemy.pos.distance_to(world_mouse)
                                        if dist < 120 * self.player.spell_size_mult:
                                            damage = enemy.take_damage(base_damage * 2.0, self.particles, world_mouse)
                                            self.player.damage_dealt += damage
                                            if not enemy.alive:
                                                self._handle_enemy_death(enemy)
                                            self.particles.emit(enemy.pos, (220, 150, 255), 30, 250)
                                    self.particles.emit(world_mouse, (220, 150, 255), 70, 400)
                                    self.camera.shake(8, 0.3)
                                
                                elif self.player.current_spell == SpellType.METEOR_SHOWER:
                                    # Multiple meteors at random positions around mouse
                                    for i in range(5):
                                        offset = Vec2(random.uniform(-100, 100), random.uniform(-100, 100))
                                        meteor_pos = world_mouse + offset
                                        zone_data = {
                                            'pos': meteor_pos,
                                            'timer': 1.0 + i * 0.2,  # Staggered timing
                                            'damage': base_damage * 1.5,
                                            'radius': 70 * self.player.spell_size_mult,
                                            'color': (255, 180, 100)
                                        }
                                        self.spell_zones.append(zone_data)
                                        self.particles.emit(meteor_pos, (255, 180, 100), 8, 80)
                                
                                elif self.player.current_spell == SpellType.THUNDER_STORM:
                                    # Continuous lightning strikes in area
                                    for i in range(8):
                                        if self.enemies:
                                            target = random.choice(self.enemies)
                                            damage = target.take_damage(base_damage * 0.7, self.particles, self.player.pos)
                                            self.player.damage_dealt += damage
                                            if not target.alive:
                                                self._handle_enemy_death(target)
                                            self.particles.emit(target.pos, (230, 230, 150), 25, 200)
                                    self.particles.emit(self.player.pos, (230, 230, 150), 50, 300)
                                
                                elif self.player.current_spell == SpellType.INFERNO:
                                    # Massive fire zone
                                    zone_data = {
                                        'pos': world_mouse,
                                        'timer': 5.0,  # Long duration
                                        'damage': base_damage * 1.2,
                                        'radius': 120 * self.player.spell_size_mult,
                                        'color': (255, 100, 50)
                                    }
                                    self.spell_zones.append(zone_data)
                                    self.particles.emit(world_mouse, (255, 100, 50), 60, 350)
                                
                                elif self.player.current_spell == SpellType.BLIZZARD:
                                    # Freezing storm
                                    zone_data = {
                                        'pos': world_mouse,
                                        'timer': 4.0,
                                        'damage': base_damage * 0.9,
                                        'radius': 110 * self.player.spell_size_mult,
                                        'color': (180, 220, 255)
                                    }
                                    self.spell_zones.append(zone_data)
                                    self.particles.emit(world_mouse, (180, 220, 255), 55, 330)
                                
                                else:
                                    # Default spell (should never happen now)
                                    proj = Projectile(self.player.pos.copy(), direction, 400, base_damage,
                                                    (200, 100, 255), True, 10 * self.player.spell_size_mult, True)
                                    proj.explosion_radius = 50 * self.player.spell_size_mult
                                    self.projectiles.append(proj)
                                    self.particles.emit(self.player.pos, (200, 100, 255), 20, 200)
                        
                        elif self.player.player_class == PlayerClass.BOMBER:
                            if self.player.use_ability():
                                # Place mine at player position
                                for i in range(self.player.mine_cluster_count):
                                    if self.player.mine_cluster_count == 1:
                                        mine_pos = self.player.pos.copy()
                                    else:
                                        # Cluster pattern
                                        angle = (2 * math.pi * i) / self.player.mine_cluster_count
                                        offset = Vec2(math.cos(angle) * 30, math.sin(angle) * 30)
                                        mine_pos = self.player.pos + offset
                                    
                                    # Create mine as a delayed explosion
                                    mine_data = {
                                        'pos': mine_pos,
                                        'timer': self.player.mine_trigger_time,
                                        'damage': self.player.mine_damage,
                                        'radius': self.player.mine_radius
                                    }
                                    # Store in a mines list (we'll need to add this)
                                    if not hasattr(self, 'mines'):
                                        self.mines = []
                                    self.mines.append(mine_data)
                                    self.particles.emit(mine_pos, (255, 150, 50), 10, 100)
                
                elif self.state == GameState.PAUSED:
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        self.state = GameState.MENU
                
                elif self.state == GameState.UPGRADE_CHOICE:
                    if event.key == pygame.K_1:
                        self.selected_upgrade_index = 0
                    elif event.key == pygame.K_2:
                        self.selected_upgrade_index = 1
                    elif event.key == pygame.K_3:
                        self.selected_upgrade_index = 2
                    elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        # Apply selected upgrade
                        upgrade = self.available_upgrades[self.selected_upgrade_index]
                        upgrade.apply_to_player(self.player)
                        self.player.upgrades.append(upgrade)
                        
                        # Advance to next floor
                        self.floor_number += 1
                        if self.floor_number > MAX_FLOORS:
                            self.state = GameState.VICTORY
                        else:
                            self.new_floor()
                            self.state = GameState.PLAYING
                
                elif self.state == GameState.DEATH:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.MENU
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.state == GameState.PLAYING and event.button == 1:  # Left click
                    mouse_pos = Vec2(*pygame.mouse.get_pos())
                    world_mouse = mouse_pos + self.camera.offset
                    projectiles = self.player.attack(world_mouse)
                    self.projectiles.extend(projectiles)
                
                elif self.state == GameState.UPGRADE_CHOICE and event.button == 1:
                    # Check if clicking on an upgrade card
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    
                    card_width = 350
                    card_height = 200
                    spacing = 30
                    total_width = card_width * 3 + spacing * 2
                    start_x = (SCREEN_WIDTH - total_width) // 2
                    card_y = SCREEN_HEIGHT // 2 - 50
                    
                    for i in range(3):
                        card_x = start_x + i * (card_width + spacing)
                        if (card_x <= mouse_x <= card_x + card_width and
                            card_y <= mouse_y <= card_y + card_height):
                            # Clicked on this upgrade
                            upgrade = self.available_upgrades[i]
                            upgrade.apply_to_player(self.player)
                            self.player.upgrades.append(upgrade)
                            
                            # Advance to next floor
                            self.floor_number += 1
                            if self.floor_number > MAX_FLOORS:
                                self.state = GameState.VICTORY
                            else:
                                self.new_floor()
                                self.state = GameState.PLAYING
                            break
    
    def update(self, dt: float):
        """Update game state"""
        if self.state != GameState.PLAYING:
            return
        
        # If player doesn't exist yet (just entered PLAYING from class selection), do nothing
        # The player will be created on next frame when new_floor is called
        if self.player is None:
            return
        
        # Update room regeneration cooldown
        self.room_regen_cooldown = max(0, self.room_regen_cooldown - dt)
        
        # Player movement
        keys = pygame.key.get_pressed()
        move_x = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - \
                (keys[pygame.K_a] or keys[pygame.K_LEFT])
        move_y = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - \
                (keys[pygame.K_w] or keys[pygame.K_UP])
        
        if move_x != 0 or move_y != 0:
            direction = Vec2(move_x, move_y)
            self.player.move(direction, dt, self.dungeon)
        
        # Update player
        self.player.update(dt, self.dungeon)
        
        # Update fog of war
        self.dungeon.update_fog(self.player.pos)
        
        # Update enemies
        for enemy in self.enemies[:]:
            enemy.update(dt, self.dungeon)
            
            # Check if enemy is visible
            enemy_tile_x = int(enemy.pos.x // TILE_SIZE)
            enemy_tile_y = int(enemy.pos.y // TILE_SIZE)
            
            if self.dungeon.fog[enemy_tile_y][enemy_tile_x] == 2:
                # Update AI if visible
                projectile = enemy.update_ai(self.player, dt, self.dungeon)
                if projectile:
                    self.projectiles.append(projectile)
                
                # Check collision with player
                if enemy.pos.distance_to(self.player.pos) < enemy.size + self.player.size:
                    # Dash damage (player dashing through enemy)
                    if self.player.dash_duration > 0 and self.player.dash_damage > 0:
                        damage = enemy.take_damage(self.player.dash_damage, self.particles, 
                                                  self.player.pos)
                        self.player.damage_dealt += damage
                        self.camera.shake(3, 0.15)
                        
                        if not enemy.alive:
                            self._handle_enemy_death(enemy)
                            continue
                    
                    # Melee attack (enemy hits player)
                    damage = self.player.take_damage(enemy.stats.damage, self.particles, enemy)
                    if damage > 0:
                        self.camera.shake(5, 0.2)
                
                # Special abilities for visible enemies
                # Teleporter
                if enemy.enemy_type == EnemyType.TELEPORTER and enemy.teleport_cooldown == 0:
                    # Teleport to random position near player
                    angle = random.uniform(0, 2 * math.pi)
                    distance = random.uniform(150, 250)
                    new_pos = self.player.pos + Vec2(math.cos(angle), math.sin(angle)) * distance
                    
                    # Make sure it's not in a wall
                    tile_x = int(new_pos.x // TILE_SIZE)
                    tile_y = int(new_pos.y // TILE_SIZE)
                    if not self.dungeon.is_wall(tile_x, tile_y):
                        self.particles.emit(enemy.pos, (100, 255, 255), 30, 200)
                        enemy.pos = new_pos
                        self.particles.emit(enemy.pos, (100, 255, 255), 30, 200)
                        enemy.teleport_cooldown = 3.0
                
                # Summoner
                if enemy.enemy_type == EnemyType.SUMMONER and enemy.summon_cooldown == 0:
                    # Summon a basic enemy
                    if len(self.enemies) < 50:  # Cap total enemies
                        offset = Vec2(random.uniform(-50, 50), random.uniform(-50, 50))
                        summon_pos = enemy.pos + offset
                        self.enemies.append(Enemy(summon_pos, EnemyType.BASIC, self.floor_number))
                        self.particles.emit(summon_pos, (150, 255, 150), 25, 180)
                        enemy.summon_cooldown = 5.0
        
        # Update projectiles
        for projectile in self.projectiles[:]:
            # Apply homing to player projectiles
            if projectile.owner_is_player and projectile.homing_strength > 0 and self.enemies:
                # Find closest enemy
                closest_enemy = min(self.enemies, key=lambda e: projectile.pos.distance_to(e.pos))
                if projectile.pos.distance_to(closest_enemy.pos) < 400:
                    projectile.apply_homing(closest_enemy.pos, dt)
            
            projectile.update(dt, self.dungeon)
            
            if not projectile.alive:
                self.projectiles.remove(projectile)
                continue
            
            # Check collisions
            if projectile.owner_is_player:
                # Player projectile hits enemies
                hit_this_frame = False
                hit_enemy = None
                
                for enemy in self.enemies[:]:
                    # Skip if we've already hit this enemy (for pierce)
                    if id(enemy) in projectile.hit_entities:
                        continue
                    
                    if projectile.collides_with(enemy):
                        damage = enemy.take_damage(projectile.damage, self.particles, 
                                                  projectile.pos)
                        self.player.damage_dealt += damage
                        hit_this_frame = True
                        hit_enemy = enemy
                        
                        # Lifesteal
                        if self.player.lifesteal > 0:
                            heal_amount = damage * self.player.lifesteal
                            self.player.stats.heal(heal_amount)
                        
                        # Mark as hit
                        projectile.hit_entities.add(id(enemy))
                        
                        # Destroy projectile if not piercing
                        if not projectile.pierce:
                            projectile.alive = False
                        
                        self.camera.shake(2, 0.1)
                        
                        # Handle death
                        enemy_died = not enemy.alive
                        if enemy_died:
                            self._handle_enemy_death(enemy)
                            
                            # Heal on kill
                            if self.player.heal_on_kill > 0:
                                self.player.stats.heal(self.player.heal_on_kill)
                                self.particles.emit(self.player.pos, (100, 255, 100), 15, 120)
                            
                            # Drop item chance (nerfed from 30% to 10%)
                            if random.random() < 0.1:
                                item = ItemGenerator.generate_item(self.floor_number)
                                self.items.append(ItemDrop(enemy.pos.copy(), item))
                        
                        if not projectile.alive:
                            break
                
                # Explosion on hit
                if hit_this_frame and projectile.explosion_radius > 0:
                    explosion_pos = hit_enemy.pos if hit_enemy else projectile.pos
                    explosion_damage = projectile.damage * projectile.explosion_damage_mult
                    
                    # Damage all nearby enemies
                    for enemy in self.enemies[:]:
                        dist = enemy.pos.distance_to(explosion_pos)
                        if dist < projectile.explosion_radius:
                            damage = enemy.take_damage(explosion_damage, self.particles, explosion_pos)
                            self.player.damage_dealt += damage
                            
                            if not enemy.alive:
                                self._handle_enemy_death(enemy)
                    
                    # Explosion particles
                    self.particles.emit(explosion_pos, (255, 150, 50), 40, 250)
                    self.camera.shake(4, 0.15)
                
                # Black hole creation on hit
                if hit_this_frame and projectile.creates_blackhole:
                    blackhole_pos = hit_enemy.pos if hit_enemy else projectile.pos
                    blackhole = BlackHole(blackhole_pos.copy(), projectile.blackhole_radius, duration=4.0)
                    self.blackholes.append(blackhole)
                    # Purple particle burst
                    self.particles.emit(blackhole_pos, (100, 50, 150), 50, 300)
                    self.camera.shake(5, 0.2)
                
                # Chain lightning on hit
                if hit_this_frame and hit_enemy and projectile.chain_count > 0:
                    chained = [hit_enemy]
                    current_pos = hit_enemy.pos
                    chain_damage = projectile.damage * projectile.chain_damage_mult
                    
                    for _ in range(projectile.chain_count):
                        # Find nearest unchained enemy within range
                        candidates = [e for e in self.enemies 
                                    if e not in chained and current_pos.distance_to(e.pos) < 200]
                        
                        if not candidates:
                            break
                        
                        next_enemy = min(candidates, key=lambda e: current_pos.distance_to(e.pos))
                        chained.append(next_enemy)
                        
                        # Deal damage
                        damage = next_enemy.take_damage(chain_damage, self.particles, current_pos)
                        self.player.damage_dealt += damage
                        
                        # Visual effect
                        self.particles.emit(next_enemy.pos, (150, 200, 255), 20, 150)
                        
                        if not next_enemy.alive:
                            self._handle_enemy_death(next_enemy)
                        
                        current_pos = next_enemy.pos
            else:
                # Enemy projectile hits player
                if projectile.collides_with(self.player):
                    damage = self.player.take_damage(projectile.damage, self.particles, None)
                    if damage > 0:
                        self.camera.shake(5, 0.2)
                    projectile.alive = False
        
        # Update items
        for item in self.items[:]:
            item.update(dt, self.dungeon)
            
            # Check pickup
            if item.pos.distance_to(self.player.pos) < item.size + self.player.size:
                self.player.pickup_item(item.item)
                self.items.remove(item)
                self.particles.emit(item.pos, item.color, 20, 200)
        
        # Update spell zones (Mage zones like meteor, poison cloud, etc.)
        for zone in self.spell_zones[:]:
            zone['timer'] -= dt
            if zone['timer'] <= 0:
                # Zone expires/explodes
                self.spell_zones.remove(zone)
                
                # Damage all enemies in radius
                for enemy in self.enemies[:]:
                    dist = enemy.pos.distance_to(zone['pos'])
                    if dist < zone['radius']:
                        damage = enemy.take_damage(zone['damage'], self.particles, zone['pos'])
                        self.player.damage_dealt += damage
                        
                        if not enemy.alive:
                            self._handle_enemy_death(enemy)
                
                # Visual effects
                self.particles.emit(zone['pos'], zone.get('color', (200, 100, 255)), 40, 300)
                self.camera.shake(5, 0.15)
        
        # Update mines (Bomber)
        for mine in self.mines[:]:
            mine['timer'] -= dt
            if mine['timer'] <= 0:
                # Mine explodes!
                self.mines.remove(mine)
                
                # Damage all enemies in radius
                for enemy in self.enemies[:]:
                    dist = enemy.pos.distance_to(mine['pos'])
                    if dist < mine['radius']:
                        damage = enemy.take_damage(mine['damage'], self.particles, mine['pos'])
                        self.player.damage_dealt += damage
                        
                        if not enemy.alive:
                            self._handle_enemy_death(enemy)
                
                # Visual effects
                self.particles.emit(mine['pos'], (255, 150, 50), 40, 300)
                self.camera.shake(6, 0.2)
        
        # Update black holes and apply gravitational pull
        for blackhole in self.blackholes[:]:
            blackhole.update(dt)
            
            if not blackhole.alive:
                self.blackholes.remove(blackhole)
                continue
            
            # Pull all enemies towards black hole
            for enemy in self.enemies:
                blackhole.pull_enemy(enemy, dt)
                
                # Damage enemies very close to center
                if enemy.pos.distance_to(blackhole.pos) < blackhole.size:
                    damage = enemy.take_damage(blackhole.damage_per_second * dt, 
                                              self.particles, blackhole.pos)
                    self.player.damage_dealt += damage
                    
                    if not enemy.alive:
                        self._handle_enemy_death(enemy)
        
        # Update particles
        self.particles.update(dt)
        
        # Update camera
        self.camera.update(self.player.pos, dt)
        
        # Check exit
        if self.player.pos.distance_to(self.dungeon.exit_pos) < 30:
            # Show upgrade choices
            self.available_upgrades = UpgradeGenerator.generate_upgrades(self.floor_number, self.player)
            self.selected_upgrade_index = 0
            self.state = GameState.UPGRADE_CHOICE
        
        # Check death
        if self.player.stats.health <= 0:
            self.state = GameState.DEATH
    
    def draw(self):
        """Render game"""
        # Draw to render surface first
        self.render_surface.fill(COLOR_BG)
        
        if self.state == GameState.MENU:
            self.ui.draw_menu(self.render_surface)
        
        elif self.state == GameState.CLASS_SELECTION:
            self.ui.draw_class_selection(self.render_surface, self.selected_class_index)
        
        elif self.state in [GameState.PLAYING, GameState.PAUSED]:
            # Draw dungeon
            self.dungeon.draw(self.render_surface, self.camera.offset)
            
            # Draw items (only visible ones)
            for item in self.items:
                tile_x = int(item.pos.x // TILE_SIZE)
                tile_y = int(item.pos.y // TILE_SIZE)
                if self.dungeon.fog[tile_y][tile_x] == 2:
                    item.draw(self.render_surface, self.camera.offset)
            
            # Draw enemies (only visible ones)
            for enemy in self.enemies:
                tile_x = int(enemy.pos.x // TILE_SIZE)
                tile_y = int(enemy.pos.y // TILE_SIZE)
                if self.dungeon.fog[tile_y][tile_x] == 2:
                    enemy.draw(self.render_surface, self.camera.offset)
            
            # Draw projectiles
            for projectile in self.projectiles:
                projectile.draw(self.render_surface, self.camera.offset)
            
            # Draw spell zones (Mage zones)
            for zone in self.spell_zones:
                screen_pos = zone['pos'] - self.camera.offset
                # Pulsing zone indicator
                pulse = abs(math.sin(zone['timer'] * 3)) * 0.3 + 0.7
                size = int(10 * pulse)
                color = zone.get('color', (200, 100, 255))
                pygame.draw.circle(self.render_surface, color, 
                                 (int(screen_pos.x), int(screen_pos.y)), size)
                # Draw zone radius
                alpha = int(pulse * 60)
                radius_surface = pygame.Surface((int(zone['radius'] * 2), int(zone['radius'] * 2)), pygame.SRCALPHA)
                pygame.draw.circle(radius_surface, (*color, alpha),
                                 (int(zone['radius']), int(zone['radius'])), int(zone['radius']), 3)
                self.render_surface.blit(radius_surface,
                                       (int(screen_pos.x - zone['radius']), int(screen_pos.y - zone['radius'])))
            
            # Draw mines (Bomber)
            for mine in self.mines:
                screen_pos = mine['pos'] - self.camera.offset
                # Pulsing mine indicator
                pulse = abs(math.sin(mine['timer'] * 5)) * 0.3 + 0.7
                size = int(8 * pulse)
                # Color shifts from orange to red as it gets closer to exploding
                urgency = 1.0 - (mine['timer'] / self.player.mine_trigger_time) if self.player else 0.5
                r = int(200 + urgency * 55)
                g = int(100 - urgency * 50)
                color = (r, g, 50)
                pygame.draw.circle(self.render_surface, color, 
                                 (int(screen_pos.x), int(screen_pos.y)), size)
                # Draw danger radius when close to exploding
                if mine['timer'] < 1.0:
                    alpha = int(pulse * 80)
                    radius_surface = pygame.Surface((int(mine['radius'] * 2), int(mine['radius'] * 2)), pygame.SRCALPHA)
                    pygame.draw.circle(radius_surface, (*color, alpha),
                                     (int(mine['radius']), int(mine['radius'])), int(mine['radius']), 2)
                    self.render_surface.blit(radius_surface,
                                           (int(screen_pos.x - mine['radius']), int(screen_pos.y - mine['radius'])))
            
            # Draw black holes
            for blackhole in self.blackholes:
                blackhole.draw(self.render_surface, self.camera.offset)
            
            # Draw player
            self.player.draw(self.render_surface, self.camera.offset)
            
            # Draw particles
            self.particles.draw(self.render_surface, self.camera.offset)
            
            # Draw HUD
            self.ui.draw_hud(self.render_surface, self.player, self.floor_number)
            
            # Debug overlay
            if self.debug_mode:
                self.draw_debug()
            
            # Pause overlay
            if self.state == GameState.PAUSED:
                self.ui.draw_pause(self.render_surface)
        
        elif self.state == GameState.DEATH:
            self.ui.draw_death(self.render_surface, self.player, self.floor_number)
        
        elif self.state == GameState.UPGRADE_CHOICE:
            self.ui.draw_upgrade_choice(self.render_surface, self.available_upgrades, self.floor_number)
        
        # Apply CRT effects and blit to actual screen
        final_surface = self.crt_shader.apply_all_effects(self.render_surface)
        self.screen.blit(final_surface, (0, 0))
        
        pygame.display.flip()
    
    def draw_debug(self):
        """Draw debug information"""
        debug_texts = [
            f"FPS: {int(self.clock.get_fps())}",
            f"Player: ({int(self.player.pos.x)}, {int(self.player.pos.y)})",
            f"Enemies: {len(self.enemies)}",
            f"Projectiles: {len(self.projectiles)}",
            f"Particles: {len(self.particles.particles)}",
            f"Items: {len(self.items)}"
        ]
        
        y = SCREEN_HEIGHT - 20 * len(debug_texts) - 10
        for text in debug_texts:
            self.ui.draw_text(self.screen, text, (10, y), 
                            self.ui.font_small, (255, 255, 0))
            y += 20
    
    def run(self):
        """Main game loop"""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # Delta time in seconds
            dt = min(dt, 0.05)  # Cap dt to prevent large jumps
            
            self.handle_events()
            self.update(dt)
            self.draw()
        
        pygame.quit()

# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point"""
    game = Game()
    game.run()

if __name__ == "__main__":
    main()
