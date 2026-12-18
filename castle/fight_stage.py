import math
import random

from direct.gui.DirectGui import DirectWaitBar
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import BitMask32, Vec3

from . import config as C
from .baddies import make_baddie
from .catapult import SPLASH_RADIUS, Boulder, Catapult
from .chest import Chest
from .goblins import FallingLimb, Goblin, Poof
from .horse import Horse
from .hud import BossBar, PlayerHud
from .minimap import MiniMap
from .powerups import KINDS as POWERUPS
from .powerups import PowerUp
from .rig import Rig
from .sfx import player_balance
from .voxels import BoxMesh, box_model

RADIUS = 0.3
GREY_SMOKE = (0.7, 0.7, 0.7, 1)
GREEN_SMOKE = (0.4, 0.9, 0.3, 1)
ZOMBIE_SMOKE = (0.55, 0.7, 0.6, 1)
POPUP_LIFE = 0.9
SWING_TIME = 0.28
DRAW_TIME = 0.25
THRUST_TIME = 0.3
SIDES = ["north", "east", "south", "west"]


def _from_sides(sides):
    if len(sides) == 4:
        return "From every side!"
    names = [s for s in SIDES if s in sides]
    if len(names) == 1:
        return f"From the {names[0]}!"
    return "From the " + ", ".join(names[:-1]) + f" and {names[-1]}!"


WEAPON_NAMES = {"crossbow": "Crossbow", "sword": "Sword", "spear": "Spear"}


def player_model(color, armour=None):
    r = Rig("player")
    dark = (color[0] * 0.5, color[1] * 0.5, color[2] * 0.5, 1)
    skin = (0.95, 0.8, 0.65, 1)
    b = r.body
    b.box((-0.3, -0.15, 0.8), (0.6, 0.3, 0.7), color)
    b.box((-0.31, -0.16, 0.8), (0.62, 0.32, 0.1), (0.3, 0.2, 0.1, 1))
    b.box((-0.22, -0.22, 1.5), (0.44, 0.44, 0.44), skin)
    b.box((-0.23, -0.23, 1.82), (0.46, 0.46, 0.14), (0.35, 0.22, 0.1, 1))
    b.box((-0.14, 0.22, 1.66), (0.08, 0.02, 0.08), (0.1, 0.1, 0.2, 1))
    b.box((0.06, 0.22, 1.66), (0.08, 0.02, 0.08), (0.1, 0.1, 0.2, 1))
    legs, arms = [], []
    if armour:
        trim = (armour[0] * 0.7, armour[1] * 0.7, armour[2] * 0.7, 1)
        b.box((-0.25, -0.25, 1.84), (0.5, 0.5, 0.15), armour)
        b.box((-0.25, 0.2, 1.78), (0.5, 0.05, 0.06), trim)
        b.box((-0.25, -0.25, 1.5), (0.5, 0.05, 0.34), armour)
        b.box((-0.25, -0.25, 1.56), (0.05, 0.5, 0.28), armour)
        b.box((0.2, -0.25, 1.56), (0.05, 0.5, 0.28), armour)
        b.box((-0.33, -0.18, 0.92), (0.66, 0.36, 0.56), armour)
        # team colour badge front and back, so you can still tell who's who
        b.box((-0.1, 0.18, 1.1), (0.2, 0.02, 0.22), color)
        b.box((-0.1, -0.2, 1.1), (0.2, 0.02, 0.22), color)
        legs = [
            ((-0.13, -0.14, -0.6), (0.26, 0.28, 0.45), armour),
            ((-0.13, -0.15, -0.8), (0.26, 0.3, 0.2), trim),
        ]
        arms = [((-0.11, -0.11, -0.28), (0.22, 0.22, 0.32), armour)]
    for side in (-1, 1):
        name = "l" if side < 0 else "r"
        r.limb(
            f"leg_{name}",
            (0.14 * side, 0, 0.8),
            [((-0.11, -0.12, -0.8), (0.22, 0.24, 0.8), dark)] + legs,
        )
        r.limb(
            f"arm_{name}",
            (0.38 * side, 0, 1.45),
            [((-0.08, -0.08, -0.62), (0.16, 0.16, 0.62), color)] + arms,
        )
    return r.finish()


def crossbow_model():
    m = BoxMesh()
    wood = (0.45, 0.28, 0.12, 1)
    m.box((-0.04, -0.1, -0.04), (0.08, 0.6, 0.08), wood)
    m.box((-0.3, 0.4, -0.02), (0.6, 0.05, 0.05), wood)
    m.box((-0.3, 0.38, -0.01), (0.6, 0.02, 0.02), (0.9, 0.9, 0.9, 1))
    return m.node_path("crossbow")


def sword_model(steel=(0.85, 0.87, 0.92, 1)):
    m = BoxMesh()
    edge = (steel[0] * 0.75, steel[1] * 0.75, steel[2] * 0.8, 1)
    m.box((-0.035, -0.012, 0.12), (0.07, 0.024, 0.62), steel)
    m.box((-0.02, -0.016, 0.12), (0.04, 0.032, 0.6), edge)
    m.box((-0.022, -0.01, 0.74), (0.044, 0.02, 0.05), steel)
    m.box((-0.13, -0.04, 0.08), (0.26, 0.08, 0.05), (0.95, 0.75, 0.2, 1))
    m.box((-0.025, -0.025, -0.06), (0.05, 0.05, 0.15), (0.35, 0.2, 0.1, 1))
    m.box((-0.04, -0.04, -0.1), (0.08, 0.08, 0.05), (0.95, 0.75, 0.2, 1))
    return m.node_path("sword")


def spear_model(colour):
    m = BoxMesh()
    m.box((-0.025, -0.7, -0.025), (0.05, 1.9, 0.05), (0.5, 0.33, 0.16, 1))
    m.box((-0.05, 1.2, -0.05), (0.1, 0.12, 0.1), (0.6, 0.62, 0.68, 1))
    m.box((-0.035, 1.32, -0.035), (0.07, 0.2, 0.07), (0.85, 0.87, 0.92, 1))
    m.box((0.025, 0.85, -0.01), (0.02, 0.25, 0.16), colour)
    return m.node_path("spear")


class Player:
    def __init__(self, index, game, start):
        self.index = index
        self.game = game
        self.start = Vec3(start)
        self.pos = Vec3(start)
        self.vz = 0.0
        self.yaw = 0.0
        self.pitch = -5.0
        self.cooldown = 0.0
        self.cam = game.fight_cams[index]
        self.armour = C.ARMOUR[game.armour[index]]
        self.shields = self.armour["shields"]
        self.blade = C.SWORDS[game.sword[index]]
        self.rig = player_model(C.PLAYER_COLORS[index], self.armour["colour"])
        self.body = self.rig.root
        self.body.reparentTo(game.render)
        self.stride = 0.0
        self.shake = 0.0
        self.hearts = C.PLAYER_HEARTS
        self.boost = {"speed": 0.0, "power": 0.0}
        self.knocked = 0.0
        self.hurt_flash = 0.0
        self.push = Vec3(0, 0, 0)
        self.body.hide(BitMask32.bit(index + 1))
        self.weapon = "crossbow"
        self.swing = 0.0
        self.draw = 0.0
        self.held = self.cam.attachNewNode("held")
        self.crossbow = crossbow_model()
        self.crossbow.reparentTo(self.held)
        self.crossbow.setPos(0.22, 0.45, -0.22)
        self.sword = self.held.attachNewNode("sword-pivot")
        self.sword.setPos(0.3, 0.75, -0.48)
        self.sword.setScale(0.8)
        sword_model(self.blade["colour"]).reparentTo(self.sword)
        self.sword.hide()
        hand = self.rig.limbs["arm_r"]
        self.hand_crossbow = crossbow_model()
        self.hand_crossbow.reparentTo(hand)
        self.hand_crossbow.setPos(0, -0.1, -0.6)
        self.hand_sword = sword_model(self.blade["colour"])
        self.hand_sword.reparentTo(hand)
        self.hand_sword.setPos(0, 0, -0.6)
        self.hand_sword.setP(-90)
        self.hand_sword.hide()
        self.spear = spear_model(C.PLAYER_COLORS[index])
        self.spear.reparentTo(self.held)
        self.spear.setPos(0.28, 0.2, -0.38)
        self.spear.hide()
        self.hand_spear = spear_model(C.PLAYER_COLORS[index])
        self.hand_spear.reparentTo(hand)
        self.hand_spear.setPos(0, 0, -0.6)
        self.hand_spear.setP(-80)
        self.hand_spear.hide()
        self.horse = None
        self._place()

    def destroy(self):
        self.body.removeNode()
        self.held.removeNode()

    @property
    def alive(self):
        return self.knocked <= 0

    def hurt(self, amount, source, sfx):
        if not self.alive:
            return
        blocked = min(self.shields, amount)
        self.shields -= blocked
        amount -= blocked
        self.hearts = max(0, self.hearts - amount)
        if amount:
            self.hurt_flash = 0.5
        self.shake = max(self.shake, 0.15)
        away = self.pos - source
        away.z = 0
        if away.length() > 1e-4:
            away.normalize()
            self.push = away * 7
            self.vz = max(self.vz, 3.5)
        sfx.play("hurt" if amount else "clang", player_balance(self.index))
        if self.hearts == 0:
            self.knocked = C.RESPAWN_TIME
            self.body.hide()
            sfx.play("lose", player_balance(self.index), volume=0.5, rate=1.6)

    def update(self, dt, pad, world, stage):
        self.cooldown = max(0.0, self.cooldown - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        if self.knocked > 0:
            self.knocked -= dt
            if self.knocked <= 0:
                self.hearts = C.PLAYER_HEARTS
                self.shields = self.armour["shields"]
                self.pos = Vec3(self.start)
                self.vz = 0.0
                self.body.show()
                self.body.hide(BitMask32.bit(self.index + 1))
            self._place()
            return
        if self.push.length() > 0.05:
            self._try_move(world, self.push.x * dt, 0)
            self._try_move(world, 0, self.push.y * dt)
            self.push *= max(0.0, 1 - 6 * dt)
        if pad:
            rx, ry = pad.right
            self.yaw -= rx * C.TURN_SPEED * dt
            self.pitch = max(-80.0, min(80.0, self.pitch + ry * C.PITCH_SPEED * dt))

            lx, ly = pad.left
            h = math.radians(self.yaw)
            fwd = Vec3(-math.sin(h), math.cos(h), 0)
            right = Vec3(math.cos(h), math.sin(h), 0)
            speed = C.WALK_SPEED * (C.HORSE_SPEED if self.horse else 1.0)
            if self.boost["speed"] > 0:
                speed *= C.POWER_SPEED
            move = (fwd * ly + right * lx) * speed * dt
            before = Vec3(self.pos)
            self._try_move(world, move.x, 0)
            self._try_move(world, 0, move.y)
            walked = (self.pos - before).length()
            for leg, splay in (("leg_l", -40), ("leg_r", 40)):
                self.rig.limbs[leg].setR(splay if self.horse else 0)
            if self.horse:
                self.rig.stand()
            elif walked > 1e-4:
                self.stride += walked * 3.2
                self.rig.walk(self.stride, legs=40, arms=35)
            else:
                self.rig.stand()

            if pad.action_pressed("ride"):
                stage.toggle_ride(self)
            if pad.action_pressed("back to castle"):
                if self.horse:
                    stage.get_off(self)
                self.pos = Vec3(self.start)
                self.vz = 0.0
                stage.game.sfx.play("remove", player_balance(self.index))
            if pad.action_pressed("jump") and self._on_ground(world):
                self.vz = C.JUMP_SPEED
                stage.game.sfx.play("jump", player_balance(self.index))
            if pad.action_pressed("switch weapon"):
                self._switch(stage)
            if pad.action_held("fire") and self.cooldown == 0:
                if self.weapon == "sword":
                    self.cooldown = C.SWORD_COOLDOWN
                    self.swing = SWING_TIME
                    stage.slash(self)
                elif self.weapon == "spear":
                    self.cooldown = C.SPEAR_COOLDOWN
                    self.swing = THRUST_TIME
                    stage.jab(self)
                else:
                    self.cooldown = C.FIRE_COOLDOWN
                    stage.fire(self)
        self._animate_weapon(dt)

        # find the floor before falling, so a fast landing can't skip past it
        ground = self._ground(world)
        self.vz -= C.GRAVITY * dt
        self.pos.z += self.vz * dt
        if self.pos.z <= ground:
            self.pos.z = ground
            self.vz = 0.0
        if self.pos.z < -1:
            self.pos = Vec3(self.start)
            self.vz = 0.0
        self._place()

    def weapons(self):
        return list(WEAPON_NAMES) if self.horse else ["crossbow", "sword"]

    def _switch(self, stage):
        options = self.weapons()
        now = options.index(self.weapon) if self.weapon in options else -1
        self.wield(options[(now + 1) % len(options)], stage)
        stage.game.sfx.play("switch", player_balance(self.index))

    def wield(self, weapon, stage):
        self.weapon = weapon
        for name, nodes in (
            ("crossbow", (self.crossbow, self.hand_crossbow)),
            ("sword", (self.sword, self.hand_sword)),
            ("spear", (self.spear, self.hand_spear)),
        ):
            for node in nodes:
                node.show() if name == weapon else node.hide()
        self.draw = DRAW_TIME
        self.swing = 0.0
        self.cooldown = max(self.cooldown, DRAW_TIME * 0.8)
        stage.show_weapon(self)

    def _animate_weapon(self, dt):
        self.draw = max(0.0, self.draw - dt)
        self.held.setZ(-0.5 * self.draw / DRAW_TIME)
        if self.weapon == "spear":
            self.swing = max(0.0, self.swing - dt)
            jab = (
                math.sin(math.pi * (1 - self.swing / THRUST_TIME)) if self.swing else 0
            )
            self.spear.setY(0.2 + 0.6 * jab)
            self.rig.limbs["arm_r"].setP(80 + 10 * jab)
            return
        if self.weapon != "sword":
            return
        self.swing = max(0.0, self.swing - dt)
        if self.swing > 0:
            t = 1 - self.swing / SWING_TIME
            e = t * t * (3 - 2 * t)
            self.sword.setHpr(
                70 - 140 * e, -20 + 50 * math.sin(math.pi * t), 55 - 110 * e
            )
            self.rig.limbs["arm_r"].setP(70 + 40 * math.sin(math.pi * t))
            self.rig.limbs["arm_r"].setR(-40 + 80 * e)
        else:
            self.sword.setHpr(-10, -40, -25)
            self.rig.limbs["arm_r"].setR(0)

    def _place(self):
        jolt = Vec3(0, 0, 0)
        if self.shake > 0:
            self.shake = max(0.0, self.shake - 1 / 60)
            a = self.shake * 0.5
            jolt = Vec3(
                random.uniform(-a, a), random.uniform(-a, a), random.uniform(-a, a)
            )
        seat = C.SADDLE_HEIGHT if self.horse else 0.0
        eye = self.pos.z + C.EYE_HEIGHT + seat
        self.cam.setPos(Vec3(self.pos.x, self.pos.y, eye) + jolt)
        self.cam.setHpr(self.yaw, self.pitch, 0)
        self.body.setPos(self.pos + Vec3(0, 0, seat))
        self.body.setH(self.yaw)

    def _corners(self, x, y):
        return [
            (x + dx, y + dy) for dx in (-RADIUS, RADIUS) for dy in (-RADIUS, RADIUS)
        ]

    def _try_move(self, world, dx, dy):
        nx, ny = self.pos.x + dx, self.pos.y + dy
        if all(
            world.height_at(cx, cy) <= self.pos.z + 0.05
            for cx, cy in self._corners(nx, ny)
        ):
            self.pos.x, self.pos.y = nx, ny

    def _ground(self, world):
        heights = [
            world.height_at(cx, cy) for cx, cy in self._corners(self.pos.x, self.pos.y)
        ]
        return max((h for h in heights if h <= self.pos.z + 0.05), default=self.pos.z)

    def _on_ground(self, world):
        return abs(self.pos.z - self._ground(world)) < 0.01 and self.vz <= 0


class Bolt:
    LIFE = 2.0

    def __init__(
        self, parent, pos, direction, owner, ignore_cell=None, damage=1, fire=False
    ):
        self.damage = damage
        self.fire = fire
        self.pos = Vec3(pos)
        self.vel = direction * C.BOLT_SPEED
        self.owner = owner
        self.ignore_cell = ignore_cell
        self.age = 0.0
        m = BoxMesh()
        m.box((-0.025, -0.25, -0.025), (0.05, 0.5, 0.05), (0.4, 0.26, 0.12, 1))
        m.box((-0.04, 0.22, -0.04), (0.08, 0.1, 0.08), (0.75, 0.75, 0.8, 1))
        m.box((-0.07, -0.27, -0.01), (0.14, 0.12, 0.02), C.OWNER_COLORS[owner])
        m.box((-0.01, -0.27, -0.07), (0.02, 0.12, 0.14), C.OWNER_COLORS[owner])
        self.node = m.node_path("bolt")
        self.node.reparentTo(parent)
        self.node.setPos(self.pos)
        self.node.lookAt(self.pos + direction)


class FightStage:
    def __init__(self, game):
        self.game = game
        self.world = game.world
        self.goblins = []
        self.bolts = []
        self.poofs = []
        self.to_spawn = game.wave_size()
        self.earned = [0, 0]
        self.popups = []
        self.tower_timers = {}
        self.baddie_timers = {}
        self.limbs = []
        self.spawn_timer = C.FIRST_SPAWN_DELAY
        self.castle_hp = C.CASTLE_HP
        self.result = None
        count = min(4, C.SIDES_FIRST + (game.wave - 1) // C.SIDES_EVERY)
        self.sides = random.sample(SIDES, count)

        roof = C.CASTLE_HEIGHT
        starts = [
            Vec3(C.CASTLE_MIN + 1.5, C.CASTLE_MIN + 2.0, roof),
            Vec3(C.CASTLE_MAX - 0.5, C.CASTLE_MIN + 2.0, roof),
        ]
        game.set_split_screen(True)
        self.players = [Player(i, game, starts[i]) for i in range(2)]
        self.players[0].yaw = 90
        self.players[1].yaw = -90
        for p in self.players:
            p._place()

        self.ui = []
        # one anchor per player's half, kept centred on that half every frame
        self.anchors = [game.aspect2d.attachNewNode(f"half-{i}") for i in range(2)]
        self._layout()
        for i in range(2):
            self.ui.append(
                OnscreenText(
                    "+",
                    parent=self.anchors[i],
                    pos=(0, -0.03),
                    scale=0.12,
                    fg=(1, 1, 1, 1),
                    shadow=(0, 0, 0, 1),
                )
            )
            self.ui.append(
                OnscreenText(
                    C.PLAYER_NAMES[i],
                    parent=self.anchors[i],
                    pos=(0, 0.88),
                    scale=0.07,
                    fg=C.PLAYER_COLORS[i],
                    shadow=(0, 0, 0, 1),
                )
            )
        self.divider = box_model((0.01, 1, 2), (0, 0, 0, 1))
        self.divider.reparentTo(game.aspect2d)
        self.health_bar = DirectWaitBar(
            range=C.CASTLE_HP,
            value=self.castle_hp,
            pos=(0, 0, 0.93),
            scale=(0.5, 1, 0.5),
            barColor=(0.3, 0.85, 0.3, 1),
            frameColor=(0.2, 0.2, 0.2, 0.8),
        )
        self.coin_labels = []
        for i in range(2):
            label = OnscreenText(
                "",
                parent=self.anchors[i],
                pos=(0, 0.8),
                scale=0.06,
                fg=(1, 0.85, 0.25, 1),
                shadow=(0, 0, 0, 1),
                mayChange=True,
            )
            self.coin_labels.append(label)
            self.ui.append(label)
        self.ui.append(
            OnscreenText(
                f"Wave {game.wave}",
                pos=(0, -0.87),
                scale=0.055,
                fg=(1, 1, 1, 1),
                shadow=(0, 0, 0, 1),
            )
        )
        self.castle_label = OnscreenText(
            "Castle", pos=(0, 0.83), scale=0.05, fg=(1, 1, 1, 1), shadow=(0, 0, 0, 1)
        )
        self.ui.append(
            OnscreenText(
                "Left stick: walk   Right stick: look   A: jump   RT: fire or swing   X: switch weapon   B: get on or off your horse   Y: back to castle",
                pos=(0, -0.95),
                scale=0.045,
                fg=(1, 1, 1, 1),
                shadow=(0, 0, 0, 1),
            )
        )
        self.goblin_label = OnscreenText(
            "", pos=(0, 0.75), scale=0.06, fg=(1, 1, 1, 1), shadow=(0, 0, 0, 1)
        )
        self.banner = OnscreenText(
            "Here come the baddies!\n" + _from_sides(self.sides),
            pos=(0, 0.3),
            scale=0.12,
            fg=(1, 0.9, 0.3, 1),
            shadow=(0, 0, 0, 1),
        )
        self.banner_time = 2.5
        self.weapon_labels = []
        for i in range(2):
            label = OnscreenText(
                "",
                parent=self.anchors[i],
                pos=(0, -0.8),
                scale=0.06,
                fg=(1, 1, 1, 1),
                shadow=(0, 0, 0, 1),
            )
            self.weapon_labels.append(label)
            self.ui.append(label)
        for p in self.players:
            self.show_weapon(p)
        self.huds = [PlayerHud(i, game, self.anchors[i]) for i in range(2)]
        self.boost_labels = []
        for i in range(2):
            label = OnscreenText(
                "",
                parent=self.anchors[i],
                pos=(0, -0.72),
                scale=0.06,
                fg=(1, 0.85, 0.3, 1),
                shadow=(0, 0, 0, 1),
                mayChange=True,
            )
            self.boost_labels.append(label)
            self.ui.append(label)
        self.powerups = self.world.powerups = []
        self.powerup_in = C.POWERUP_EVERY / 2
        self.boss_bar = BossBar(game)
        self.piggy_bar = BossBar(
            game, "PIGGY PIGGY", z=0.47, colour=(1.0, 0.5, 0.65, 1)
        )
        self.piggy = None
        self.piggy_due = C.PIGGY_EVERY_WAVE
        self.minimap = MiniMap(game.aspect2d)
        self.boss = None
        self.boss_due = True
        if game.wave >= C.CATAPULT_FROM_WAVE:
            more = (game.wave - C.CATAPULT_FROM_WAVE) // C.CATAPULTS_EVERY
            self.catapults = min(C.CATAPULTS_MAX, 1 + more)
        else:
            self.catapults = 0
        self.catapults_due = self.catapults
        self.riders_due = C.RIDERS_PER_WAVE
        self.minimap.show_sides(self.sides)
        self.boulders = []
        free = [
            (x, y)
            for x in range(2, C.MAP_SIZE - 2)
            for y in range(2, C.MAP_SIZE - 2)
            if self.world.can_build(x, y) and abs(x - 15.5) + abs(y - 15.5) > 5
        ]
        self.world.chests = [
            Chest(game.render, *cell)
            for cell in random.sample(free, min(C.CHESTS_PER_WAVE, len(free)))
        ]
        game.sfx.play("horn", vary=0)

    def exit(self):
        for p in self.players:
            p.destroy()
        for g in self.goblins:
            g.remove()
        for b in self.bolts:
            b.node.removeNode()
        for pf in self.poofs:
            pf.update(Poof.LIFE)
        for limb in self.limbs:
            limb.node.removeNode()
        for boulder in self.boulders:
            boulder.remove()
        for chest in self.world.chests:
            chest.remove()
        self.world.chests = []
        for orb in self.powerups:
            orb.remove()
        self.world.powerups = []
        for horse in self.world.horses:
            horse.rider = None
        for t, _, _ in self.popups:
            t.destroy()
        for t in self.ui + [self.castle_label, self.goblin_label, self.banner]:
            t.destroy()
        self.health_bar.destroy()
        for hud in self.huds:
            hud.destroy()
        self.boss_bar.destroy()
        self.piggy_bar.destroy()
        self.minimap.destroy()
        self.divider.removeNode()
        for anchor in self.anchors:
            anchor.removeNode()
        self.game.set_split_screen(False)

    def fire(self, player):
        cam = player.cam
        q = cam.getQuat(self.game.render)
        direction = q.getForward()
        start = cam.getPos(self.game.render) + direction * 0.6 - q.getUp() * 0.12
        self.bolts.append(
            Bolt(
                self.game.render,
                start,
                direction,
                player.index,
                damage=self._power(player, 1),
            )
        )
        self.game.sfx.play("fire", player_balance(player.index))

    def _power(self, player, damage):
        return damage * (C.POWER_DAMAGE if player.boost["power"] > 0 else 1)

    def show_weapon(self, player):
        options = player.weapons()
        other = options[(options.index(player.weapon) + 1) % len(options)]

        def name(weapon):
            if weapon == "sword":
                return f"{player.blade['name']} sword"
            return WEAPON_NAMES[weapon]

        self.weapon_labels[player.index].setText(
            f"{name(player.weapon)}   (X: {name(other).lower()})"
        )

    def slash(self, player):
        self.game.sfx.play("swish", player_balance(player.index))
        self._melee(
            player,
            C.SWORD_REACH,
            C.SWORD_ARC,
            self._power(player, player.blade["damage"]),
        )

    def jab(self, player):
        self.game.sfx.play("swish", player_balance(player.index), rate=1.4)
        self._melee(
            player, C.SPEAR_REACH, C.SPEAR_ARC, self._power(player, C.SPEAR_DAMAGE)
        )

    def _melee(self, player, reach, arc, damage):
        h = math.radians(player.yaw)
        fwd = Vec3(-math.sin(h), math.cos(h), 0)
        for g in list(self.goblins):
            if not g.alive or not g.solid:
                continue
            d = g.pos - player.pos
            d.z = 0
            dist = d.length()
            if dist - g.radius > reach:
                continue
            if dist > 0.3:
                d /= dist
                if math.degrees(math.acos(max(-1.0, min(1.0, d.dot(fwd))))) > arc:
                    continue
            # only reaches baddies level with you: not goblins far below a wall top
            if g.pos.z + g.height < player.pos.z - 0.3 or g.pos.z > player.pos.z + 2.2:
                continue
            if g.big:
                self.game.sfx.play("clang", player_balance(player.index))
            self._damage(g, player.index, damage, g.pos + Vec3(0, 0, g.height * 0.6))
        self.goblins = [g for g in self.goblins if g.alive]
        for cell, item in list(self.world.items.items()):
            if item.owner != C.BADDIE or player.pos.z >= C.ITEMS[item.kind]["height"]:
                continue
            d = Vec3(cell[0] + 0.5, cell[1] + 0.5, 0) - player.pos
            d.z = 0
            dist = d.length()
            if dist - 0.5 > reach:
                continue
            d /= max(dist, 1e-4)
            if math.degrees(math.acos(max(-1.0, min(1.0, d.dot(fwd))))) > arc:
                continue
            self._hit_baddie_tower(
                cell,
                player.index,
                damage,
                player.pos + d * 0.6 + Vec3(0, 0, 1.2),
            )
        for chest in list(self.world.chests):
            d = chest.pos - player.pos
            d.z = 0
            dist = d.length()
            if dist - 0.4 > reach or abs(player.pos.z) > 1.0:
                continue
            d /= max(dist, 1e-4)
            if math.degrees(math.acos(max(-1.0, min(1.0, d.dot(fwd))))) <= arc:
                self._hit_chest(chest, player.index, damage)

    def _hit_chest(self, chest, owner, damage):
        self.game.particles.sparks(chest.pos + Vec3(0, 0, 0.4))
        if not chest.hit(damage):
            self.game.sfx.play("clang", player_balance(owner), rate=1.3)
            return
        self.world.chests.remove(chest)
        chest.remove()
        self.world.drop_coins(chest.pos, chest.coins)
        self.game.sfx.play("chest", player_balance(owner), vary=0)
        self.game.particles.burst(
            chest.pos + Vec3(0, 0, 0.5),
            30,
            4.0,
            0.9,
            [(1, 0.95, 0.4, 1), (1, 0.75, 0.1, 1), (0.8, 0.5, 0, 0)],
            0.08,
            gravity=9,
        )
        self._announce(
            f"{C.PLAYER_NAMES[owner]} opened a chest: {chest.coins} coins!",
            colour=(1, 0.85, 0.25, 1),
        )

    def update(self, dt):
        if self.result:
            if any(pad and pad.action_pressed("play again") for pad in self.game.pads):
                if self.result == "won":
                    self.game.next_wave()
                else:
                    self.game.retry(self.earned)
            return

        if self.banner_time > 0:
            self.banner_time -= dt
            if self.banner_time <= 0:
                self.banner.hide()

        self._layout()
        for p, pad in zip(self.players, self.game.pads):
            p.update(dt, pad, self.world, self)
        for hud, p in zip(self.huds, self.players):
            hud.update(p)
        self.minimap.update(self.world, self.players, self.goblins)

        self._spawn(dt)
        self._update_towers(dt)
        self._update_baddie_towers(dt)
        self._update_riders(dt)
        self._update_burning(dt)
        self._update_golems(dt)
        for horse in self.world.horses:
            horse.update(dt)
        self._update_goblins(dt)
        self._update_bolts(dt)
        self._pick_up_coins()
        self._update_powerups(dt)
        self._update_popups(dt)
        for i, label in enumerate(self.coin_labels):
            label.setText(f"Coins: {self.game.coins[i]}")
        self.poofs = [pf for pf in self.poofs if pf.update(dt)]
        self._update_limbs(dt)
        self._update_boulders(dt)
        for chest in self.world.chests:
            chest.update(dt)

        if self.boss and self.boss.alive:
            self.boss_bar.update(self.boss)
        elif self.boss:
            self.boss_bar.hide()
            self.boss = None
        if self.piggy and self.piggy.alive:
            self.piggy_bar.update(self.piggy)
        elif self.piggy:
            self.piggy_bar.hide()
            self.piggy = None
        alive = (
            len(self.goblins)
            + self.to_spawn
            + (1 if self.boss_due else 0)
            + (1 if self.piggy_due else 0)
            + self.catapults_due
            + self.riders_due
        )
        self.goblin_label.setText(f"Baddies left: {alive}")
        self.health_bar["value"] = self.castle_hp
        if self.castle_hp <= 0:
            self._finish(False)
        elif alive == 0:
            self._finish(True)

    def _damage(self, g, owner, amount, pos):
        self.game.particles.sparks(pos)
        killed = g.hit(amount)
        if g.shed:
            for limb in g.shed:
                self.limbs.append(FallingLimb(limb, g.pos))
                self.poofs.append(
                    Poof(self.game.render, limb.getPos(), ZOMBIE_SMOKE, count=6)
                )
            g.shed.clear()
            self.game.sfx.play("groan", volume=1.3, rate=0.5, vary=0)
        if not killed:
            self.game.sfx.play("hit", player_balance(owner))
            return
        zombie = g.kind == "zombie"
        smoke = g.spec.get("smoke", ZOMBIE_SMOKE if zombie else GREEN_SMOKE)
        self.poofs.append(Poof(self.game.render, g.pos, smoke))
        if g.boss:
            for _ in range(3):
                self.poofs.append(
                    Poof(
                        self.game.render,
                        g.pos,
                        (1.0, 0.8, 0.2, 1),
                        count=14,
                    )
                )
            self.game.sfx.play("boom", rate=0.7, vary=0)
            self._announce("The Zombie King is defeated!", colour=(0.5, 1, 0.5, 1))
        if g.kind == "piggy":
            for _ in range(3):
                self.poofs.append(
                    Poof(self.game.render, g.pos, (1.0, 0.8, 0.2, 1), count=14)
                )
            self.game.sfx.play("oink", rate=0.8, vary=0)
            self.game.sfx.play("boom", rate=0.6, vary=0)
            self._announce("The Piggy Piggy is defeated!", colour=(0.5, 1, 0.5, 1))
        if g.kind == "catapult":
            for _ in range(3):
                self.game.particles.debris(g.pos, (0.5, 0.32, 0.15, 1))
            self.game.sfx.play("crumble", rate=0.8)
            self._announce("Catapult smashed!", colour=(0.5, 1, 0.5, 1))
        self.game.particles.burst(
            g.pos + Vec3(0, 0, g.height * 0.6),
            30 if g.big else 10,
            4.0,
            0.9,
            [(1, 0.95, 0.4, 1), (1, 0.75, 0.1, 1), (0.8, 0.5, 0, 0)],
            0.08,
            gravity=9,
        )
        self._drop_carried(g)
        if g.spec.get("drops"):
            self.world.drop_coins(g.pos, g.spec["drops"])
        g.remove()
        self.game.sfx.play("poof", player_balance(owner), rate=0.7 if zombie else 1.0)
        if g.spec.get("splits"):
            kind, count = g.spec["splits"]
            for k in range(count):
                x, y = g.pos.x + (0.5 if k else -0.5), g.pos.y
                child = make_baddie(self.game.render, int(x // 1), int(y // 1), kind)
                child.pos = Vec3(x, y, g.pos.z)
                child.node.setPos(child.pos)
                self.goblins.append(child)
            self.game.sfx.play("squelch", player_balance(owner))
        if g.reward:
            self._reward(owner, g.reward)

    def _update_limbs(self, dt):
        keep = []
        for limb in self.limbs:
            state = limb.update(dt, self.world)
            if state == "landed":
                self.game.sfx.play("thunk", volume=0.8, rate=0.6)
                self.game.particles.dust(limb.node.getPos())
            if state != "gone":
                keep.append(limb)
        self.limbs = keep

    def _drop_carried(self, g):
        if g.coins:
            self.world.drop_coins(g.pos, g.coins)
            g.empty_hands()

    def toggle_ride(self, player):
        if player.horse:
            self.get_off(player)
            return
        horse = next(
            (
                h
                for h in self.world.horses
                if h.owner == player.index and h.here and h.rider is None
            ),
            None,
        )
        d = horse.pos - player.pos if horse else None
        if horse is None or math.hypot(d.x, d.y) > C.MOUNT_REACH or abs(d.z) > 1.0:
            self.game.sfx.play("nope", player_balance(player.index), vary=0)
            return
        horse.rider = player
        player.horse = horse
        player.pos = Vec3(horse.pos)
        self.game.sfx.play("jump", player_balance(player.index), rate=0.8)
        self.show_weapon(player)

    def get_off(self, player):
        horse = player.horse
        horse.rider = None
        player.horse = None
        if horse.here:
            horse.pos = Vec3(player.pos)
            horse.node.setPos(horse.pos)
            h = math.radians(player.yaw)
            side = Vec3(math.cos(h), math.sin(h), 0)
            for step in (side, -side):
                spot = player.pos + step
                if self.world.height_at(spot.x, spot.y) <= player.pos.z + 0.05:
                    player.pos = spot
                    break
        if player.weapon == "spear":
            player.wield("sword", self)
        else:
            self.show_weapon(player)
        player._place()

    def _hurt_horse(self, horse, amount, source):
        rider = horse.rider
        balance = player_balance(horse.owner)
        if rider:
            rider.shake = max(rider.shake, 0.2)
        self.game.sfx.play("hurt", balance, rate=0.6)
        if horse.hurt(amount):
            if rider:
                self.get_off(rider)
            self.poofs.append(Poof(self.game.render, horse.pos, GREY_SMOKE, count=10))
            self.game.sfx.play("poof", balance)
            self._announce(f"{C.PLAYER_NAMES[horse.owner]}'s horse ran away!")

    def _hurt_player(self, player, amount, source):
        if player.horse:
            self._hurt_horse(player.horse, amount, source)
            return
        was_alive = player.alive
        player.hurt(amount, source, self.game.sfx)
        coins = self.game.coins[player.index]
        if was_alive and not player.alive and coins:
            self.game.coins[player.index] = 0
            self.world.drop_coins(player.pos, coins)
            self._announce(f"{C.PLAYER_NAMES[player.index]} dropped {coins} coins!")

    def _update_powerups(self, dt):
        self.powerup_in -= dt
        if self.powerup_in <= 0 and len(self.powerups) < C.POWERUPS_MAX:
            self.powerup_in = C.POWERUP_EVERY
            taken = {(int(o.pos.x), int(o.pos.y)) for o in self.powerups}
            free = [
                (x, y)
                for x in range(3, C.MAP_SIZE - 3)
                for y in range(3, C.MAP_SIZE - 3)
                if self.world.can_build(x, y) and (x, y) not in taken
            ]
            if free:
                kind = random.choice(list(POWERUPS))
                self.powerups.append(
                    PowerUp(self.game.render, *random.choice(free), kind)
                )
                self.game.sfx.play("tick", rate=0.6)
        for orb in list(self.powerups):
            orb.update(dt)
            for p in self.players:
                d = orb.pos - p.pos
                if p.alive and math.hypot(d.x, d.y) < 0.8 and abs(d.z) < 1.2:
                    self._grab_powerup(p, orb)
                    break
        for p, label in zip(self.players, self.boost_labels):
            for kind in p.boost:
                p.boost[kind] = max(0.0, p.boost[kind] - dt)
            text = "   ".join(
                f"{POWERUPS[k][0]} {math.ceil(t)}" for k, t in p.boost.items() if t > 0
            )
            if label.text != text:
                label.setText(text)

    def _grab_powerup(self, player, orb):
        self.powerups.remove(orb)
        orb.remove()
        name, colour, _ = POWERUPS[orb.kind]
        if orb.kind == "heart":
            player.hearts = C.PLAYER_HEARTS
            player.shields = player.armour["shields"]
        else:
            player.boost[orb.kind] = C.POWERUP_TIME
        self.game.particles.burst(
            orb.pos + Vec3(0, 0, 0.7),
            20,
            3.0,
            0.6,
            [colour, (1, 1, 1, 0)],
            0.07,
            gravity=2,
        )
        self.game.sfx.play("ready", player_balance(player.index), rate=1.3)
        self._announce(
            f"{C.PLAYER_NAMES[player.index]}: {name}", seconds=1.5, colour=colour
        )

    def _pick_up_coins(self):
        for p in self.players:
            if not p.alive:
                continue
            for pile in list(self.world.piles):
                d = pile.pos - p.pos
                if math.hypot(d.x, d.y) < C.PICKUP_RADIUS and abs(d.z) < 1.0:
                    self._reward(p.index, self.world.take_pile(pile), earned=False)

    def _baddie_build(self, baddie, player):
        """Puts the baddie's coins into towers on free cells near it, as many as the coins pay for."""
        cost = C.ITEMS["baddie tower"]["cost"]
        count = max(1, min(C.BADDIE_TOWERS_MAX, baddie.coins // cost))
        bx, by = baddie.cell()
        busy = (
            [b.pos for b in self.goblins]
            + [p.pos for p in self.players]
            + [g.pos for g in self.world.golems]
        )
        cells = sorted(
            (
                (x, y)
                for x in range(bx - 3, bx + 4)
                for y in range(by - 3, by + 4)
                if self.world.can_build(x, y)
                and all(math.hypot(x + 0.5 - q.x, y + 0.5 - q.y) > 1.0 for q in busy)
            ),
            key=lambda c: math.hypot(c[0] - bx, c[1] - by),
        )[:count]
        if not cells:
            return
        share, extra = divmod(baddie.coins, len(cells))
        for n, (x, y) in enumerate(cells):
            self.world.place(x, y, "baddie tower", C.BADDIE)
            self.world.items[(x, y)].coins = share + (extra if n == 0 else 0)
            self.poofs.append(
                Poof(
                    self.game.render, Vec3(x + 0.5, y + 0.5, 0.5), GREEN_SMOKE, count=12
                )
            )
        baddie.empty_hands()
        self.game.sfx.play("place", player_balance(player.index))
        self.game.sfx.play("groan", player_balance(player.index), rate=1.3)
        self._announce(
            "Baddie tower!" if len(cells) == 1 else f"{len(cells)} baddie towers!",
            colour=(1, 0.4, 0.3, 1),
        )

    def _hit_baddie_tower(self, cell, owner, amount, pos):
        item = self.world.items.get(cell)
        if not item or item.owner != C.BADDIE:
            return
        self.game.particles.sparks(pos)
        if not self.world.damage(cell[0], cell[1], amount):
            self.game.sfx.play("knock", player_balance(owner))
            return
        x, y = cell
        self.game.sfx.play("crumble", player_balance(owner))
        self.game.particles.debris(Vec3(x + 0.5, y + 0.5, 0), (0.58, 0.57, 0.6, 1))
        self.poofs.append(
            Poof(self.game.render, Vec3(x + 0.5, y + 0.5, 0.5), GREY_SMOKE, count=12)
        )
        if item.coins:
            self._reward(owner, item.coins)

    def _stomp(self, boss, size):
        self.game.shockwaves.spawn(boss.pos, size)
        for _ in range(4):
            self.game.particles.dust(boss.pos)

    def _layout(self):
        a = self.game.getAspectRatio()
        fit = min(1.0, (a / 2) / 0.8)
        for i, anchor in enumerate(self.anchors):
            anchor.setX(-a / 2 if i == 0 else a / 2)
            anchor.setScale(fit)

    def _announce(self, text, seconds=2.5, colour=(1, 0.9, 0.3, 1)):
        self.banner.setText(text)
        self.banner.setFg(colour)
        self.banner.show()
        self.banner_time = seconds

    def _spawn_piggy(self):
        self.piggy_due = False
        x, y = random.choice(self._edge(margin=2))
        hp = C.PIGGY_HP + C.PIGGY_HP_GROWTH * (self.game.wave - 1)
        self.piggy = make_baddie(self.game.render, x, y, "piggy", hp=hp)
        self.goblins.append(self.piggy)
        self.piggy_bar.show(self.piggy)
        self._announce("The PIGGY PIGGY is coming!", colour=(1, 0.55, 0.7, 1))
        self.game.sfx.play("oink", rate=0.5, volume=1.5, vary=0)
        self.game.sfx.play("horn", rate=0.6, vary=0)

    def _spawn_boss(self):
        self.boss_due = False
        x, y = random.choice(self._edge(margin=1))
        hp = C.BOSS_HP + C.BOSS_HP_GROWTH * (self.game.wave - 1)
        self.boss = Goblin(self.game.render, x, y, "boss", hp=hp)
        self.goblins.append(self.boss)
        self.boss_bar.show(self.boss)
        self._announce("The ZOMBIE KING is coming!", colour=(1, 0.35, 0.3, 1))

    def _edge(self, margin=0):
        """Border cells on the sides baddies come from this wave."""
        r = range(margin, C.MAP_SIZE - margin)
        top = C.MAP_SIZE - 1
        cells = {
            "north": [(x, top) for x in r],
            "south": [(x, 0) for x in r],
            "east": [(top, y) for y in r],
            "west": [(0, y) for y in r],
        }
        return [cell for side in self.sides for cell in cells[side]]

    def _spawn_rider(self):
        self.riders_due -= 1
        x, y = random.choice(self._edge(margin=1))
        self.goblins.append(make_baddie(self.game.render, x, y, "rider"))
        self._announce("A SPIDER RIDER is coming!", colour=(0.8, 0.45, 1, 1))
        self.game.sfx.play("rattle", vary=0)
        self.game.sfx.play("hiss", rate=0.7, vary=0)

    def _update_riders(self, dt):
        for g in self.goblins:
            if g.kind != "rider" or not g.alive or g.reload > 0:
                continue
            start = g.bow()
            targets = [
                p
                for p in self.players
                if p.alive
                and p.pos.z <= C.SAFE_HEIGHT
                and (p.pos - g.pos).length() <= C.RIDER_RANGE
            ]
            if not targets:
                continue
            target = min(targets, key=lambda p: (p.pos - g.pos).length())
            aim = target.pos + Vec3(0, 0, 1.0) - start
            aim.normalize()
            g.aim(target.pos)
            g.reload = C.RIDER_RELOAD
            self.bolts.append(
                Bolt(
                    self.game.render,
                    start,
                    aim,
                    C.BADDIE,
                    ignore_cell=g.cell(),
                    damage=C.RIDER_ARROW_DAMAGE,
                )
            )
            self.game.sfx.play("twang", player_balance(target.index))

    def _spawn_catapult(self):
        self.catapults_due -= 1
        x, y = random.choice(self._edge(margin=4))
        catapult = Catapult(self.game.render, x, y)
        self.goblins += [catapult, catapult.driver] + catapult.crew
        self._announce("A CATAPULT is coming!", colour=(1, 0.6, 0.2, 1))
        self.game.sfx.play("horn", rate=0.85, vary=0)

    def _land_boulder(self, boulder):
        at = boulder.pos
        self.castle_hp = max(0, self.castle_hp - C.CATAPULT_DAMAGE)
        self.game.sfx.play("boom", rate=0.9)
        self.game.shockwaves.spawn(at, 4.0)
        self.game.particles.debris(at, (0.45, 0.42, 0.4, 1))
        self.game.particles.burst(
            at + Vec3(0, 0, 0.3),
            25,
            3.5,
            0.7,
            [(1, 0.9, 0.3, 1), (1, 0.45, 0.1, 1), (0.4, 0.1, 0, 0)],
            0.1,
            gravity=6,
        )
        for p in self.players:
            d = p.pos - at
            if p.alive and math.hypot(d.x, d.y) < SPLASH_RADIUS and abs(d.z) < 1.5:
                self._hurt_player(p, C.CATAPULT_SPLASH, at)
            p.shake = max(p.shake, 0.3)

    def _update_boulders(self, dt):
        keep = []
        for b in self.boulders:
            if b.update(dt):
                self._land_boulder(b)
                b.remove()
                continue
            self.game.particles.flame(b.pos, 1.5)
            keep.append(b)
        self.boulders = keep

    def _spawn(self, dt):
        if self.boss_due and self.to_spawn <= self.game.wave_size() // 2:
            self._spawn_boss()
        # spread a wave's catapults from a quarter of the way in to three quarters
        if self.catapults_due:
            nth = self.catapults - self.catapults_due
            share = 0.75 - 0.5 * nth / self.catapults
            if self.to_spawn <= self.game.wave_size() * share:
                self._spawn_catapult()
        # riders arrive a third and two thirds of the way through
        if self.riders_due:
            nth = C.RIDERS_PER_WAVE - self.riders_due
            if self.to_spawn <= self.game.wave_size() * (
                1 - (nth + 1) / (C.RIDERS_PER_WAVE + 1)
            ):
                self._spawn_rider()
        if self.piggy_due and self.to_spawn <= self.game.wave_size() * C.PIGGY_AT:
            self._spawn_piggy()
        if self.to_spawn <= 0:
            return
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return
        self.spawn_timer = C.SPAWN_INTERVAL
        self.to_spawn -= 1
        x, y = random.choice(self._edge())
        zombies = min(
            C.ZOMBIE_SHARE_MAX,
            C.ZOMBIE_SHARE + C.ZOMBIE_SHARE_GROWTH * (self.game.wave - 1),
        )
        kind = "zombie" if random.random() < zombies else "goblin"
        if C.SPECIALS and random.random() < C.SPECIAL_SHARE:
            kind = random.choice(C.SPECIALS)
        baddie = make_baddie(self.game.render, x, y, kind)
        self.goblins.append(baddie)
        if "arrive" in baddie.spec:
            name, rate = baddie.spec["arrive"]
            self.game.sfx.play(name, rate=rate)
        elif kind == "zombie":
            self.game.sfx.play("groan")

    def _update_towers(self, dt):
        towers = {
            cell: item
            for cell, item in self.world.items.items()
            if item.kind in ("tower", "fire tower")
        }
        for cell in list(self.tower_timers):
            if cell not in towers:
                del self.tower_timers[cell]
        for cell, item in towers.items():
            timer = self.tower_timers.get(cell, random.uniform(0, C.TOWER_RELOAD)) - dt
            self.tower_timers[cell] = timer
            if timer > 0:
                continue
            top = Vec3(cell[0] + 0.5, cell[1] + 0.5, C.ITEMS["tower"]["height"] + 0.4)
            in_range = [
                g
                for g in self.goblins
                if g.alive
                and g.solid
                and 1.0 < (g.pos - Vec3(top.x, top.y, 0)).length() <= C.TOWER_RANGE
            ]
            if not in_range:
                continue
            target = min(
                in_range, key=lambda g: (g.pos - Vec3(top.x, top.y, 0)).length()
            )
            aim = target.pos + Vec3(0, 0, target.height * 0.5) - top
            aim.normalize()
            fire = item.kind == "fire tower"
            self.bolts.append(
                Bolt(
                    self.game.render, top, aim, item.owner, ignore_cell=cell, fire=fire
                )
            )
            self.tower_timers[cell] = C.TOWER_RELOAD
            self.game.sfx.play("fire", volume=0.35, rate=0.8)

    def _set_alight(self, g, owner):
        if g.burning <= 0:
            self.game.sfx.play("fwoosh", player_balance(owner), volume=0.7)
        g.burning = C.BURN_TIME
        g.burn_owner = owner

    def _update_burning(self, dt):
        for g in list(self.goblins):
            if not g.alive or g.burning <= 0:
                continue
            before = g.burning
            g.burning -= dt
            if random.random() < dt * 25:
                self.game.particles.flame(
                    g.pos + Vec3(0, 0, g.height * random.uniform(0.3, 0.9)), 0.8
                )
            # a burn every half second
            if int(before * 2) != int(max(0.0, g.burning) * 2):
                self._damage(g, g.burn_owner, C.BURN_DAMAGE / 2, g.pos)
        self.goblins = [g for g in self.goblins if g.alive]

    def _update_golems(self, dt):
        for golem in list(self.world.golems):
            target = golem.update(dt, self.world, self.goblins)
            if target is None:
                continue
            self.game.sfx.play("clang", player_balance(golem.owner), rate=0.5)
            hit_at = target.pos + Vec3(0, 0, target.height * 0.5)
            self._damage(target, golem.owner, C.GOLEM_DAMAGE, hit_at)
            if target.boss:
                self._stomp(target, 2.0)
            if target.alive:
                continue
            stage = golem.crack_stage
            worn_out = golem.wear()
            if worn_out:
                self._crumble_golem(golem)
            elif golem.crack_stage > stage:
                self.game.sfx.play("crumble", player_balance(golem.owner), rate=1.5)
        self.goblins = [g for g in self.goblins if g.alive]

    def _crumble_golem(self, golem):
        self.world.golems.remove(golem)
        self.game.particles.debris(golem.pos, (0.72, 0.73, 0.76, 1))
        for z in (0.5, 1.5):
            self.poofs.append(
                Poof(self.game.render, golem.pos + Vec3(0, 0, z), GREY_SMOKE, count=12)
            )
        golem.remove()
        self.game.sfx.play("crumble", player_balance(golem.owner), rate=0.7)
        self._announce(f"{C.PLAYER_NAMES[golem.owner]}'s golem crumbled!")

    def _update_baddie_towers(self, dt):
        for cell, item in self.world.items.items():
            if item.owner != C.BADDIE:
                continue
            timer = self.baddie_timers.get(cell, C.BADDIE_TOWER_RELOAD) - dt
            self.baddie_timers[cell] = timer
            if timer > 0:
                continue
            top = Vec3(cell[0] + 0.5, cell[1] + 0.5, C.ITEMS[item.kind]["height"] + 0.4)
            targets = [
                p
                for p in self.players
                if p.alive
                and p.pos.z <= C.SAFE_HEIGHT
                and (p.pos - Vec3(top.x, top.y, 0)).length() <= C.BADDIE_TOWER_RANGE
            ]
            if not targets:
                continue
            target = min(targets, key=lambda p: (p.pos - top).length())
            aim = target.pos + Vec3(0, 0, 1.0) - top
            aim.normalize()
            self.bolts.append(
                Bolt(
                    self.game.render,
                    top,
                    aim,
                    C.BADDIE,
                    ignore_cell=cell,
                    damage=C.BADDIE_TOWER_DAMAGE,
                )
            )
            self.baddie_timers[cell] = C.BADDIE_TOWER_RELOAD
            self.game.sfx.play(
                "fire", player_balance(target.index), volume=0.5, rate=0.6
            )

    def _reward(self, owner, amount, earned=True):
        self.game.coins[owner] += amount
        if earned:
            self.earned[owner] += amount
        self.game.sfx.play("coin", player_balance(owner), vary=0)
        text = OnscreenText(
            f"+{amount}",
            parent=self.anchors[owner],
            pos=(0.12, 0.05),
            scale=0.09,
            fg=(1, 0.85, 0.25, 1),
            shadow=(0, 0, 0, 1),
        )
        self.popups.append((text, 0.12, 0.0))

    def _update_popups(self, dt):
        keep = []
        for text, x, age in self.popups:
            age += dt
            if age >= POPUP_LIFE:
                text.destroy()
                continue
            text.setTextPos(x, 0.05 + age * 0.3)
            text.setAlphaScale(1 - age / POPUP_LIFE)
            keep.append((text, x, age))
        self.popups = keep

    def _update_goblins(self, dt):
        events = []
        fx = self.game.particles
        # baddies go for players and for horses nobody is riding
        targets = self.players + [
            h for h in self.world.horses if h.here and h.rider is None
        ]
        for g in self.goblins:
            if not g.alive:
                continue
            before = Vec3(g.pos)
            g.update(dt, self.world, events, targets)
            if g.pos != before and random.random() < dt * (9 if g.boss else 2.5):
                fx.dust(g.pos)
        for kind, what in events:
            if kind == "spotted":
                player, baddie = what
                name, rate = baddie.spec.get(
                    "spotted", ("groan", 1.6 if baddie.kind == "goblin" else 1.0)
                )
                self.game.sfx.play(
                    name, balance=player_balance(player.index), volume=0.8, rate=rate
                )
                continue
            if kind == "grabbed":
                self.game.sfx.play("coin", rate=0.7)
                self.game.sfx.play("groan", rate=1.6, volume=0.6)
                continue
            if kind == "build":
                player, baddie = what
                self._baddie_build(baddie, player)
                continue
            if kind == "hurt":
                player, baddie = what
                if isinstance(player, Horse):
                    self._hurt_horse(player, baddie.spec["damage"], baddie.pos)
                else:
                    self._hurt_player(player, baddie.spec["damage"], baddie.pos)
                if baddie.big:
                    self.game.sfx.play("boom", rate=1.4, volume=0.6)
                    self._stomp(baddie, 5.0)
                continue
            if kind == "throw":
                _, start = what
                cx = random.uniform(C.CASTLE_MIN + 0.5, C.CASTLE_MAX + 0.5)
                cy = random.uniform(C.CASTLE_MIN + 0.5, C.CASTLE_MAX + 0.5)
                target = Vec3(cx, cy, self.world.height_at(cx, cy))
                self.boulders.append(Boulder(self.game.render, start, target))
                self.game.sfx.play("swish", rate=0.5, volume=1.2)
                continue
            if kind == "stopped":
                self._announce("The catapult stopped!", colour=(0.5, 1, 0.5, 1))
                continue
            if kind == "castle_hit":
                hit = what.spec.get("castle_damage", C.BOSS_CASTLE_DAMAGE)
                self.castle_hp = max(0, self.castle_hp - hit)
                self.game.sfx.play("boom", rate=0.8)
                self._stomp(what, 8.0)
                for p in self.players:
                    p.shake = 0.5
                continue
            if kind == "castle" and what.alive:
                self.castle_hp = max(0, self.castle_hp - C.GOBLIN_CASTLE_DAMAGE)
                self.poofs.append(Poof(self.game.render, what.pos, GREEN_SMOKE))
                self._drop_carried(what)
                what.remove()
                self.game.sfx.play("boom")
                for p in self.players:
                    p.shake = 0.4
            elif kind == "knock":
                self.game.sfx.play("knock")
            elif kind == "smashed":
                self.game.sfx.play("crumble")
                x, y = what
                fx.debris(Vec3(x + 0.5, y + 0.5, 0), (0.58, 0.57, 0.6, 1))
                self.poofs.append(
                    Poof(
                        self.game.render,
                        Vec3(x + 0.5, y + 0.5, 0.5),
                        GREY_SMOKE,
                        count=12,
                    )
                )
        self.goblins = [g for g in self.goblins if g.alive]

    def _update_bolts(self, dt):
        keep = []
        for b in self.bolts:
            b.age += dt
            hit = b.age > Bolt.LIFE
            steps = 4
            for _ in range(steps):
                if hit:
                    break
                b.pos += b.vel * (dt / steps)
                cell = (int(b.pos.x // 1), int(b.pos.y // 1))
                if b.pos.z < 0 or (
                    cell != b.ignore_cell
                    and b.pos.z < self.world.height_at(b.pos.x, b.pos.y)
                ):
                    hit = True
                    back = b.pos - b.vel * (dt / steps)
                    if b.owner == C.BADDIE:
                        self.game.particles.sparks(back)
                        break
                    item = self.world.items.get(cell)
                    if item and item.owner == C.BADDIE:
                        self._hit_baddie_tower(cell, b.owner, 1, back)
                        break
                    self.game.sfx.play("thunk", player_balance(b.owner), volume=0.5)
                    self.game.particles.sparks(back)
                    break
                if b.owner == C.BADDIE:
                    for p in self.players:
                        d = b.pos - p.pos
                        if p.alive and math.hypot(d.x, d.y) < 0.4 and 0 <= d.z <= 1.9:
                            hit = True
                            self._hurt_player(p, b.damage, b.pos - b.vel)
                            break
                    continue
                chest = next((c for c in self.world.chests if c.hit_by(b.pos)), None)
                if chest:
                    hit = True
                    self._hit_chest(chest, b.owner, 1)
                    break
                for g in self.goblins:
                    if g.alive and g.hit_by(b.pos):
                        hit = True
                        if b.fire:
                            self._set_alight(g, b.owner)
                        self._damage(g, b.owner, b.damage, b.pos)
                        break
            if hit:
                b.node.removeNode()
            else:
                b.node.setPos(b.pos)
                self.game.particles.trail(
                    b.pos, (1, 0.5, 0.1, 1) if b.fire else C.OWNER_COLORS[b.owner]
                )
                keep.append(b)
        self.bolts = keep
        self.goblins = [g for g in self.goblins if g.alive]

    def _finish(self, won):
        self.result = "won" if won else "lost"
        text = "You saved the castle!" if won else "The baddies broke in!"
        colour = (0.4, 1, 0.4, 1) if won else (1, 0.4, 0.3, 1)
        follow = (
            f"Press A for wave {self.game.wave + 1}" if won else "Press A to try again"
        )
        self.banner.setText(f"{text}\n{follow}")
        self.banner.setFg(colour)
        self.banner.show()
        self.game.sfx.play("win" if won else "lose", vary=0)
