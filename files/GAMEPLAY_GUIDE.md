# DEPTHS OF DECAY - Complete Gameplay Guide

## 🎮 Welcome to the Depths

You are a lone warrior descending into an ever-changing dungeon filled with hostile creatures. Each floor brings new challenges, better loot, and deadlier enemies. Death is permanent—but each run makes you better.

---

## 🎯 Getting Started

### Installation
```bash
# Install required library
pip install pygame

# Run the game
python depths_of_decay.py
```

### First Launch
1. Game opens to main menu
2. Press **SPACE** to begin
3. You spawn in a randomly generated dungeon
4. Explore, fight, collect, survive

---

## 🕹️ Controls Reference

### Movement & Combat
| Action | Key/Mouse | Cooldown |
|--------|-----------|----------|
| Move | WASD or Arrows | None |
| Aim | Mouse | None |
| Shoot | Left Click | 0.3s |
| Dash | Space | 2.0s |

### System
| Action | Key | Description |
|--------|-----|-------------|
| Pause | ESC | Pause game |
| Resume | ESC (in pause) | Continue |
| Quit to Menu | Q (in pause) | End run |
| Debug Info | F3 | Toggle overlay |

---

## 🎲 Core Mechanics

### The Roguelike Loop

```
Enter Floor → Explore → Fight Enemies → Collect Items → Find Exit → Next Floor
                ↓
           Death (Permadeath)
                ↓
         View Stats → Main Menu → Start New Run
```

### Permadeath
- **One life per run**
- No continues or checkpoints
- Death returns you to main menu
- Statistics are displayed on death screen

### Fog of War
- **Dark areas**: Unexplored
- **Gray areas**: Explored but not visible
- **Full color**: Currently visible
- Enemies only move when visible (performance optimization)

---

## ⚔️ Combat Guide

### Attack System
- **Projectile-based combat**: Click mouse to shoot
- **Aim with mouse**: Projectile flies toward cursor
- **Attack cooldown**: 0.3 seconds between shots
- **Infinite ammo**: No resource management

### Damage Calculation
```
Actual Damage = max(1, Raw Damage - Defense)
```
- Defense reduces damage but never below 1
- Stack defense for significant damage reduction
- Boss enemies have high defense

### Defensive Mechanics

#### Invulnerability Frames (I-Frames)
- **Duration**: 0.5 seconds after taking damage
- **Visual indicator**: Character flashes white
- **Use**: Creates window to reposition safely

#### Dash Ability
- **Cooldown**: 2 seconds
- **Duration**: 0.2 seconds of invulnerability
- **Speed boost**: 3x normal movement
- **Strategy**: 
  - Dodge projectiles
  - Escape when surrounded
  - Close distance quickly

### Combat Tips

1. **Keep Moving**: Standing still = death
2. **Kite Enemies**: Attack while backing away
3. **Use Cover**: Walls block projectiles
4. **Prioritize Targets**:
   - Kill ranged enemies first (orange)
   - Elite enemies (purple) are dangerous close-up
   - Basic enemies (red) are manageable
5. **Save Your Dash**: Use for emergencies, not mobility

---

## 👾 Enemy Bestiary

### Basic Enemy (Red)
- **Type**: Melee
- **Behavior**: Charges directly at player
- **Threat**: Low (individually)
- **Counter**: Kite and shoot, use corridors
- **Spawn Rate**: 3-5 per floor + floor number

### Ranged Enemy (Orange)
- **Type**: Ranged
- **Behavior**: Maintains ~250 unit distance, shoots periodically
- **Threat**: High (can attack from safety)
- **Counter**: Close distance with dash, use walls for cover
- **Spawn Rate**: 1-2 per floor + floor/2

### Elite Enemy (Purple)
- **Type**: Aggressive melee
- **Behavior**: Alternates between chase and charge states
- **Threat**: Very High (fast, unpredictable)
- **Counter**: Stay mobile, watch for charge telegraph
- **Spawn Rate**: 0-1 per floor (appears after floor 3)

### Boss Enemy (Gold)
- **Type**: Mixed
- **Behavior**: Three-phase AI (chase, shoot, circle)
- **Threat**: Extreme (high health, multiple attacks)
- **Counter**: Learn patterns, use entire arena
- **Spawn Rate**: Every 5th floor (5, 10, 15, 20)

### Enemy Scaling
```python
Health = Base * (1 + (Floor - 1) * 0.3)
Damage = Base * (1 + (Floor - 1) * 0.3)

# Example: Basic enemy on floor 10
# Health = 30 * (1 + 9 * 0.3) = 30 * 3.7 = 111 HP
```

---

## 💎 Items & Loot

### Item Types

#### Weapons
- **Stat**: Increases damage
- **Bonus**: May modify attack speed
- **Effect**: Higher DPS = faster kills

#### Passive Items
- **Health**: Increases max HP (fully heals on pickup)
- **Defense**: Reduces damage taken
- **Speed**: Increases movement speed

### Rarity System

| Rarity | Color | Multiplier | Drop Rate | Description |
|--------|-------|------------|-----------|-------------|
| Common | White | 1.0x | ~50% | Small, consistent upgrades |
| Rare | Blue | 1.5x | ~35% | Significant power boost |
| Legendary | Gold | 2.0x | ~15% | Game-changing items |

### Item Generation

Items are procedurally generated:
```
Name = [Prefix] + [Base Name]
Stats = Base * Rarity * (1 + Floor * 0.1)

Examples:
- "Sharp Blade" (Common): +8 damage
- "Deadly Sword" (Rare): +18 damage  
- "Ancient Staff" (Legendary): +35 damage
```

### Drop Mechanics
- **Enemy kills**: 30% chance to drop item
- **Floor spawns**: 2-3 items placed per floor
- **Boss kills**: Guaranteed rare+ item

### Build Strategy

#### Glass Cannon Build
- Focus: Damage and attack speed
- Ignore: Defense
- Style: High risk, high reward
- Best for: Skilled players

#### Tank Build
- Focus: Health and defense
- Secondary: Modest damage
- Style: Survive everything
- Best for: New players

#### Speed Build
- Focus: Movement speed
- Secondary: Balanced stats
- Style: Hit-and-run
- Best for: Kiting playstyle

---

## 🗺️ Dungeon Navigation

### Map Structure
- **Generation**: Binary Space Partitioning (BSP)
- **Size**: 80 x 60 tiles (2560 x 1920 pixels)
- **Rooms**: 8-15 per floor
- **Corridors**: L-shaped connections

### Key Locations

#### Spawn Room (First room)
- Always safe (no enemies)
- Starting position
- Guaranteed to have exit path

#### Exit Portal (Last room)
- Green pulsing circle
- Visible on minimap (when revealed)
- Advances to next floor

#### Enemy Rooms
- Contain 1-3 enemies
- More enemies = better loot chance
- Can be avoided with careful routing

### Exploration Strategy

1. **Systematic Clearing**
   - Clear rooms one by one
   - Check all corners for items
   - Note enemy positions before engaging

2. **Speedrun Route**
   - Beeline to exit
   - Only fight what's necessary
   - Risk: Fewer items, harder later floors

3. **Full Clear**
   - Explore every room
   - Maximize items collected
   - Best for power gaming

---

## 📊 Progression System

### Short-Term (Within Run)

**Floor 1-5**: Early Game
- Focus on survival
- Collect any items
- Learn enemy patterns

**Floor 6-10**: Mid Game
- Build specialization emerges
- Boss fight at floor 10
- Power level matters

**Floor 11-15**: Late Game
- Strong build required
- Multiple elite enemies
- Boss at floor 15

**Floor 16-20**: End Game
- Maximum difficulty
- Elite enemies common
- Final boss at floor 20

### Difficulty Scaling

```
Floor 1:  Easy   (100% base stats)
Floor 5:  Medium (220% stats, first boss)
Floor 10: Hard   (370% stats, second boss)
Floor 15: Expert (520% stats, third boss)
Floor 20: Master (670% stats, final boss)
```

### Statistics Tracked
- Floors reached
- Enemies killed
- Items collected
- Damage dealt
- Damage taken

---

## 🎯 Advanced Strategies

### Combat Techniques

#### Circle Strafing
- Constantly move in circles around enemies
- Makes you harder to hit
- Effective vs. melee enemies
```
   Enemy
     ↑
  ← You →
     ↓
```

#### Projectile Weaving
- Move perpendicular to enemy projectiles
- Don't back away (less time to react)
- Practice timing
```
Enemy →→→ Projectile
You: Step left/right at last second
```

#### Door Combat
- Use doorways as chokepoints
- Limits enemy approach angles
- Forces 1v1 fights
```
[Room full of enemies]
    [Door]    ← Fight here
[You in corridor]
```

#### Dash Canceling
- Start an aggressive push
- Dash out when damaged
- Resets positioning
```
1. Attack enemies
2. Take damage
3. Dash away immediately
4. Heal via I-frames
```

### Item Synergies

#### Multiplicative Scaling
More damage = more value from attack speed
```
15 damage @ 0.3s = 50 DPS
30 damage @ 0.3s = 100 DPS
30 damage @ 0.15s = 200 DPS ← Best
```

#### Effective Health (EHP)
```
EHP = Health * (1 + Defense/100)

100 HP, 0 Def = 100 EHP
100 HP, 50 Def = 150 EHP
200 HP, 50 Def = 300 EHP ← Tank build
```

### Risk vs. Reward

#### High Risk
- Fight in open rooms (get surrounded)
- Engage multiple elite enemies
- Speedrun without items

#### High Reward
- Better loot from more enemies
- Faster progression
- Skill expression

#### Low Risk
- Fight in corridors (control space)
- Pull enemies one at a time
- Full clear for items

#### Low Reward
- Slower progression
- Fewer enemies killed
- Less loot

---

## 🏆 Challenges & Goals

### Beginner Goals
- [ ] Reach floor 5
- [ ] Kill 50 enemies in one run
- [ ] Collect 10 items in one run
- [ ] Defeat your first boss

### Intermediate Goals
- [ ] Reach floor 10
- [ ] Complete a floor without taking damage
- [ ] Kill 100 enemies in one run
- [ ] Defeat two bosses in one run

### Advanced Goals
- [ ] Reach floor 15
- [ ] Kill 200 enemies in one run
- [ ] Defeat three bosses in one run
- [ ] Complete floor 10+ without dash

### Master Goals
- [ ] Reach floor 20 (Victory!)
- [ ] Kill 300+ enemies in one run
- [ ] Defeat final boss
- [ ] Win with only common items

---

## 🐛 Troubleshooting

### Common Issues

**Q: Game feels too hard**
A: Focus on:
- Keep moving constantly
- Prioritize health items early
- Fight enemies one at a time
- Use dash to escape

**Q: Can't find exit**
A: 
- Exit is in the last room generated
- Explore all rooms systematically
- Green portal is visible from distance

**Q: Enemies are too fast**
A:
- Collect speed items
- Use corridors to control spacing
- Dash away when overwhelmed

**Q: Taking too much damage**
A:
- Prioritize defense/health items
- Use invulnerability frames
- Don't face-tank enemies

### Performance Issues

**Low FPS**
1. Press F3 to check actual FPS
2. Close other applications
3. Reduce particle count (edit source)
4. Lower resolution (edit source)

**Input Lag**
1. Ensure game window is focused
2. Check for background processes
3. Update pygame: `pip install pygame --upgrade`

---

## 🎨 Customization

### Modifying Game Constants

Edit the constants section in `depths_of_decay.py`:

```python
# Make game easier
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
FOV_RADIUS = 12  # Increase to see more

# Player starting stats (in Player.__init__)
max_health=100,  # Increase for more HP
damage=15,       # Increase for more damage
speed=200,       # Increase for faster movement
```

### Color Themes

Change color constants to customize visuals:
```python
COLOR_PLAYER = (100, 200, 255)  # Light blue
COLOR_BG = (15, 15, 20)         # Dark background
# Edit these to your preference
```

---

## 📈 Meta Progression (Future Feature)

Current game has no meta-progression. To add:

```python
# Unlockable perks
- Extra starting health
- Better starting weapon
- Increased item drop rate
- Special abilities

# Implementation
def load_meta_progression():
    with open('save.json') as f:
        return json.load(f)
```

---

## 🎓 Learning Resources

### Improving at Roguelikes
1. **Pattern Recognition**: Learn enemy behaviors
2. **Resource Management**: When to use dash
3. **Risk Assessment**: Is this fight worth it?
4. **Build Planning**: Synergize your items

### Speedrunning
- Optimal path finding
- Item prioritization
- Combat optimization
- Boss strategies

---

## 🌟 Tips from the Pros

1. **"Keep moving!"** - Movement is life
2. **"Dash is defense"** - Save it for emergencies
3. **"Kill ranged first"** - They're the real threat
4. **"Health before damage"** - Dead DPS = 0 DPS
5. **"Corridor combat"** - Control the battlefield
6. **"Know when to run"** - Survival > Kills
7. **"Every run teaches"** - Learn from deaths
8. **"Build synergy matters"** - Stack related stats

---

## 📝 Final Words

**Depths of Decay** is designed to be challenging but fair. Every death is a learning opportunity. Every run is unique. The dungeon is unforgiving, but with skill, strategy, and a bit of luck, you can conquer all 20 floors.

**Remember:**
- Permadeath means every decision matters
- Items make or break runs
- Enemy AI is predictable once learned
- Practice makes perfect

**Good luck, warrior. The depths await.**

---

### Quick Reference Card

```
╔══════════════════════════════════════╗
║       DEPTHS OF DECAY CHEAT SHEET   ║
╠══════════════════════════════════════╣
║ MOVE: WASD/Arrows                   ║
║ SHOOT: Left Click                   ║
║ DASH: Space (2s cooldown)           ║
║ PAUSE: ESC                          ║
╠══════════════════════════════════════╣
║ ENEMIES:                            ║
║ 🔴 Red = Melee (easy)              ║
║ 🟠 Orange = Ranged (priority)      ║
║ 🟣 Purple = Elite (dangerous)      ║
║ 🟡 Gold = Boss (every 5th floor)   ║
╠══════════════════════════════════════╣
║ ITEMS:                              ║
║ ⚪ White = Common (1.0x)           ║
║ 🔵 Blue = Rare (1.5x)              ║
║ 🟡 Gold = Legendary (2.0x)         ║
╠══════════════════════════════════════╣
║ STRATEGY:                           ║
║ • Stay mobile                       ║
║ • Prioritize ranged enemies         ║
║ • Use dash for escapes              ║
║ • Build synergies                   ║
║ • Learn patterns                    ║
╚══════════════════════════════════════╝
```

**Now go forth and conquer the depths!**
