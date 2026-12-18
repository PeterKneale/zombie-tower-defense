MAP_SIZE = 32
CASTLE_MIN, CASTLE_MAX = 14, 17  # castle covers these cells inclusive, on both axes
CASTLE_HEIGHT = 4
CASTLE_HP = 100

START_COINS = 100
ITEMS = {
    "wall": {"name": "Wall", "cost": 5, "height": 1, "hp": 6, "smash_cost": 10},
    "tower": {"name": "Tower", "cost": 30, "height": 3, "hp": 15, "smash_cost": 25},
    # a tower set on fire in the build stage: cost is the total, refunded on removal
    "fire tower": {
        "name": "Fire tower",
        "cost": 55,
        "height": 3,
        "hp": 15,
        "smash_cost": 25,
    },
    # built by a baddie carrying dropped coins: one per "cost" coins, which go to whoever breaks it
    "baddie tower": {
        "name": "Baddie tower",
        "cost": 30,
        "height": 3,
        "hp": 6,
        "smash_cost": 1000,
    },
}
GOLEM_COST = 40
GOLEM_KILLS = (
    10  # each kill wears it a little: it cracks on the way and crumbles after this many
)
GOLEM_DAMAGE = 3
GOLEM_PUNCH_EVERY = 0.9
GOLEM_SPEED = 2.0
GOLEM_SIGHT = 8.0
HORSE_COST = 50  # comes with a spear, which only works while riding
HORSE_HEARTS = 5  # takes the hits while ridden; runs off at 0 and is back next wave
HORSE_SPEED = 1.8  # walking speed share while riding
SADDLE_HEIGHT = 0.65
MOUNT_REACH = 1.8
SPEAR_DAMAGE = 3
SPEAR_REACH = 3.0
SPEAR_ARC = 25  # degrees either side of where you're looking
SPEAR_COOLDOWN = 0.6
BADDIE_TOWERS_MAX = 3
BADDIE_TOWER_RANGE = 6.0
BADDIE_TOWER_RELOAD = 2.0
BADDIE_TOWER_DAMAGE = 1
PICKUP_RADIUS = 0.8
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
# each limb falls off once the King's health drops to that share of full
BOSS_LIMBS = [(0.8, "arm_l"), (0.6, "arm_r"), (0.4, "leg_l"), (0.2, "leg_r")]
BOSS_LIMP_SPEED = 0.7  # speed share on one leg
BOSS_CRAWL_SPEED = 0.5  # speed share with no legs
SIDES_FIRST = 1  # sides of the map baddies come from on wave 1
SIDES_EVERY = 1  # one more side every this many waves, up to all 4
ZOMBIE_SHARE_GROWTH = 0.04  # per wave
ZOMBIE_SHARE_MAX = 0.6
CATAPULT_FROM_WAVE = 1
CATAPULTS_EVERY = 2  # one more catapult every this many waves
CATAPULTS_MAX = 4
CATAPULT_HP = 25
CATAPULT_SPEED = 0.7
CATAPULT_RANGE = 9.0  # stops this far from the castle's middle and starts throwing
CATAPULT_RELOAD = 5.0
CATAPULT_DAMAGE = 8  # castle damage per boulder
CATAPULT_SPLASH = 2  # hearts lost by players near where a boulder lands
CATAPULT_REWARD = 40
CATAPULT_SMASH_PER_SEC = 2.0
CATAPULT_CREW = 12
CATAPULT_DRIVER_HP = 6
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
# extra baddies (castle/baddies.py) picked at random for this share of spawns
SPECIALS = ["spider", "slime", "ghost", "troll"]
SPECIAL_SHARE = 0.3
SPIDER_SPEED = 2.2
SPIDER_REWARD = 8
SLIME_SPEED = 1.3
SLIME_REWARD = 6  # small slimes are worth half
GHOST_SPEED = 1.2
GHOST_REWARD = 10
GHOST_SEEN = 3.0  # seconds a ghost can be hit
GHOST_HIDDEN = 2.0  # seconds it is see-through and can't be
TROLL_HP = 10
TROLL_SPEED = 0.8
TROLL_DAMAGE = 2
TROLL_REWARD = 20
TROLL_SMASH_PER_SEC = 4.0  # a goblin's is 1
FIRE_UPGRADE_COST = 25  # press X on your own tower
BURN_TIME = 3.0  # seconds a fire tower's bolt sets a baddie burning
BURN_DAMAGE = 1.0  # per second while burning
POWERUP_EVERY = 12.0  # seconds between power-ups popping up in a fight
POWERUPS_MAX = 3
POWERUP_TIME = 10.0  # seconds speed and power last
POWER_SPEED = 1.8
POWER_DAMAGE = 3
CHESTS_PER_WAVE = 3
CHEST_HP = 3
CHEST_COINS = (15, 40)  # coins inside, at random
PIGGY_EVERY_WAVE = True
PIGGY_AT = 0.2  # the Piggy Piggy comes when this share of the wave is left to spawn
PIGGY_HP = 60
PIGGY_HP_GROWTH = 10  # more each wave
PIGGY_SPEED = 0.9
PIGGY_DAMAGE = 5  # hearts per sword swing
PIGGY_CASTLE_DAMAGE = 15
PIGGY_REWARD = 60
RIDERS_PER_WAVE = 2  # skeleton archers riding giant spiders
RIDER_HP = 20
RIDER_SPEED = 1.5
RIDER_BITE_DAMAGE = 3
RIDER_ARROW_DAMAGE = 2
RIDER_RANGE = 9.0
RIDER_RELOAD = 2.5
RIDER_COINS = 35  # dropped as a pile where it falls
GOBLIN_CASTLE_DAMAGE = 10
GOBLIN_SMASH_PER_SEC = 1.0

PLAYER_NAMES = ["Blue", "Red"]
PLAYER_COLORS = [(0.25, 0.5, 1.0, 1), (1.0, 0.3, 0.25, 1)]
BADDIE = 2  # owner of baddie towers and their bolts
OWNER_COLORS = PLAYER_COLORS + [(0.35, 0.75, 0.2, 1)]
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
# worst to best; cost is the total, so each step up pays the difference. Kept if the castle falls.
SWORDS = [
    {"name": "Wood", "cost": 0, "damage": 2, "colour": (0.6, 0.4, 0.2, 1)},
    {"name": "Rock", "cost": 10, "damage": 2.5, "colour": (0.5, 0.5, 0.52, 1)},
    {"name": "Copper", "cost": 20, "damage": 3, "colour": (0.85, 0.5, 0.28, 1)},
    {"name": "Metal", "cost": 30, "damage": 3.5, "colour": (0.62, 0.66, 0.72, 1)},
    {"name": "Iron", "cost": 45, "damage": 4, "colour": (0.88, 0.89, 0.92, 1)},
    {"name": "Emerald", "cost": 60, "damage": 5, "colour": (0.15, 0.85, 0.4, 1)},
    {"name": "Diamond", "cost": 80, "damage": 6, "colour": (0.3, 0.9, 0.95, 1)},
    {"name": "Netherite", "cost": 100, "damage": 8, "colour": (0.3, 0.25, 0.3, 1)},
]
SWORD_REACH = 1.6
SWORD_ARC = 70  # degrees either side of where you're looking
SWORD_COOLDOWN = 0.5

WINDOW_SIZE = (2560, 1440)
NEWS_SECONDS = 5  # the What's new card can't be closed before this

SFX_VOLUME = 0.7
MUSIC_VOLUME = 0.35
MUSIC_FADE = 1.5  # seconds for music layers to cross-fade between moods
KING_STING_GAP = 0.4  # near silence between the tune stopping and the gong
KING_HEARTBEAT_RANGE = 8.0
BIRDS_EVERY = (2.0, 6.0)  # seconds between bird chirps, at random

SKY = (0.55, 0.78, 1.0, 1)
