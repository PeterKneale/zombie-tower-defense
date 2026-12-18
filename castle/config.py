MAP_SIZE = 32
CASTLE_MIN, CASTLE_MAX = 14, 17  # castle covers these cells inclusive, on both axes
CASTLE_HEIGHT = 4
CASTLE_HP = 100

START_COINS = 100
ITEMS = {
    "wall": {"name": "Wall", "cost": 5, "height": 3, "hp": 6, "smash_cost": 10},
    "tower": {"name": "Tower", "cost": 30, "height": 5, "hp": 15, "smash_cost": 25},
}
# worst to best; shields are extra hearts that take hits first and refill each wave and respawn
ARMOUR = [
    {"name": "No armour", "cost": 0, "shields": 0, "colour": None},
    {"name": "Leather", "cost": 10, "shields": 2, "colour": (0.55, 0.33, 0.16, 1)},
    {"name": "Gold", "cost": 20, "shields": 3, "colour": (1.0, 0.8, 0.15, 1)},
    {"name": "Stone", "cost": 35, "shields": 4, "colour": (0.5, 0.5, 0.52, 1)},
    {"name": "Iron", "cost": 50, "shields": 6, "colour": (0.86, 0.87, 0.9, 1)},
    {"name": "Diamond", "cost": 75, "shields": 8, "colour": (0.3, 0.9, 0.95, 1)},
]
TOWER_RANGE = 7.0
TOWER_RELOAD = 1.5
GOBLIN_REWARD = 5
ZOMBIE_REWARD = 10

WAVE_SIZE = 20
BOSS_HP = 25
BOSS_HP_GROWTH = 10
BOSS_SPEED = 0.9
BOSS_REWARD = 50
BOSS_DAMAGE = 2
BOSS_ATTACK_EVERY = 1.6
BOSS_CHASE = 8.0
GOBLIN_AGGRO = 3.5
ZOMBIE_AGGRO = 5.0
GIVE_UP_EXTRA = (
    3.0  # chasers drop you once you're this much further than they noticed you
)
SAFE_HEIGHT = (
    2.5  # players standing higher than this (on walls or the castle) aren't chased
)
BOSS_CASTLE_DAMAGE = 10
BOSS_CASTLE_EVERY = 2.0
BOSS_SMASH_PER_SEC = 4.0
WAVE_GROWTH = 5
SPAWN_INTERVAL = 1.5
FIRST_SPAWN_DELAY = 3.0
GOBLIN_SPEED = 1.6
ZOMBIE_SPEED = 1.1
ZOMBIE_SHARE = 0.25
GOBLIN_CASTLE_DAMAGE = 10
GOBLIN_SMASH_PER_SEC = 1.0

PLAYER_NAMES = ["Blue", "Red"]
PLAYER_COLORS = [(0.25, 0.5, 1.0, 1), (1.0, 0.3, 0.25, 1)]
EYE_HEIGHT = 1.6
PLAYER_HEARTS = 10
RESPAWN_TIME = 4.0
WALK_SPEED = 4.5
TURN_SPEED = 140.0
PITCH_SPEED = 90.0
JUMP_SPEED = 7.0
GRAVITY = 20.0
BOLT_SPEED = 30.0
FIRE_COOLDOWN = 0.35
SWORD_DAMAGE = 2
SWORD_REACH = 1.6
SWORD_ARC = 70  # degrees either side of where you're looking
SWORD_COOLDOWN = 0.5

SFX_VOLUME = 0.7

SKY = (0.55, 0.78, 1.0, 1)
