import math
import random

from panda3d.core import TransparencyAttrib, Vec3

from . import config as C
from .rig import HealthBar, Rig
from .voxels import box_model
from .world import coin_stack_model, in_castle, in_map

SKIN = (0.35, 0.75, 0.25, 1)
TUNIC = (0.5, 0.32, 0.18, 1)
DARK = (0.15, 0.3, 0.1, 1)
EYE = (0.95, 0.2, 0.1, 1)

ZOMBIE_SKIN = (0.55, 0.68, 0.5, 1)
SHIRT = (0.3, 0.45, 0.55, 1)
TROUSERS = (0.25, 0.22, 0.4, 1)
ZOMBIE_EYE = (0.1, 0.1, 0.1, 1)
BOSS_EYE = (1.0, 0.15, 0.1, 1)
GOLD = (1.0, 0.8, 0.2, 1)
CAPE = (0.55, 0.08, 0.12, 1)
BOSS_SCALE = 2.2
WOOD = (0.42, 0.28, 0.14, 1)
MOUTH = (0.2, 0.05, 0.05, 1)

KNOCK_EVERY = 0.45
HIT_FLASH = 0.15
PLAYER_RADIUS = 0.3


def goblin_model():
    r = Rig("goblin")
    b = r.body
    b.box((-0.25, -0.15, 0.4), (0.5, 0.3, 0.45), TUNIC)
    b.box((-0.26, -0.16, 0.4), (0.52, 0.32, 0.08), DARK)
    b.box((-0.22, -0.2, 0.85), (0.44, 0.4, 0.35), SKIN)
    b.box((-0.38, -0.05, 1.0), (0.16, 0.08, 0.14), SKIN)
    b.box((0.22, -0.05, 1.0), (0.16, 0.08, 0.14), SKIN)
    b.box((-0.15, 0.2, 1.02), (0.09, 0.02, 0.08), EYE)
    b.box((0.06, 0.2, 1.02), (0.09, 0.02, 0.08), EYE)
    b.box((-0.1, 0.2, 0.9), (0.2, 0.02, 0.04), MOUTH)
    for side in (-1, 1):
        r.limb(
            f"leg_{'l' if side < 0 else 'r'}",
            (0.125 * side, 0, 0.4),
            [((-0.075, -0.1, -0.4), (0.15, 0.2, 0.4), DARK)],
        )
    r.limb(
        "arm_l", (-0.315, 0, 0.83), [((-0.065, -0.08, -0.38), (0.13, 0.16, 0.38), SKIN)]
    )
    r.limb(
        "arm_r",
        (0.315, 0, 0.83),
        [
            ((-0.065, -0.08, -0.38), (0.13, 0.16, 0.38), SKIN),
            ((-0.07, -0.05, -0.46), (0.14, 0.55, 0.14), WOOD),
        ],
    )
    return r.finish()


def zombie_model(boss=False):
    r = Rig("boss" if boss else "zombie")
    b = r.body
    b.box((-0.28, -0.15, 0.75), (0.56, 0.3, 0.55), SHIRT)
    b.box((-0.1, -0.16, 0.8), (0.15, 0.02, 0.2), ZOMBIE_SKIN)
    b.box((0.08, -0.16, 1.05), (0.12, 0.02, 0.12), ZOMBIE_SKIN)
    b.box((-0.22, -0.2, 1.3), (0.44, 0.42, 0.42), ZOMBIE_SKIN)
    b.box((-0.23, -0.21, 1.62), (0.46, 0.44, 0.1), (0.3, 0.38, 0.28, 1))
    eye = BOSS_EYE if boss else ZOMBIE_EYE
    b.box((-0.15, 0.22, 1.48), (0.1, 0.02, 0.08), eye)
    b.box((0.05, 0.22, 1.48), (0.1, 0.02, 0.08), eye)
    if boss:
        b.box((-0.24, -0.22, 1.72), (0.48, 0.46, 0.08), GOLD)
        for cx in (-0.24, -0.04, 0.16):
            b.box((cx, -0.22, 1.8), (0.08, 0.46, 0.12), GOLD)
        b.box((-0.04, 0.2, 1.76), (0.08, 0.04, 0.06), (0.9, 0.1, 0.2, 1))
        b.box((-0.3, -0.2, 0.6), (0.6, 0.05, 0.75), CAPE)
    b.box((-0.12, 0.22, 1.36), (0.24, 0.02, 0.04), ZOMBIE_EYE)
    for side in (-1, 1):
        name = "l" if side < 0 else "r"
        r.limb(
            f"leg_{name}",
            (0.13 * side, 0, 0.75),
            [((-0.09, -0.11, -0.75), (0.18, 0.22, 0.75), TROUSERS)],
        )
        r.limb(
            f"arm_{name}",
            (0.35 * side, 0, 1.26),
            [((-0.07, -0.08, -0.07), (0.14, 0.65, 0.14), ZOMBIE_SKIN)],
        )
    rig = r.finish()
    if boss:
        rig.root.setScale(BOSS_SCALE)
    return rig


KINDS = {
    "goblin": {
        "model": goblin_model,
        "hp": 2,
        "speed": C.GOBLIN_SPEED,
        "height": 1.2,
        "radius": 0.45,
        "reward": C.GOBLIN_REWARD,
        "damage": 1,
        "attack_every": 1.0,
        "reach": 0.75,
        "smash": C.GOBLIN_SMASH_PER_SEC,
        "aggro": C.GOBLIN_AGGRO,
    },
    "zombie": {
        "model": zombie_model,
        "hp": 3,
        "speed": C.ZOMBIE_SPEED,
        "height": 1.75,
        "radius": 0.45,
        "reward": C.ZOMBIE_REWARD,
        "damage": 1,
        "attack_every": 1.0,
        "reach": 0.8,
        "smash": C.GOBLIN_SMASH_PER_SEC,
        "aggro": C.ZOMBIE_AGGRO,
    },
    "boss": {
        "model": lambda: zombie_model(boss=True),
        "hp": C.BOSS_HP,
        "speed": C.BOSS_SPEED,
        "height": 1.75 * BOSS_SCALE,
        "radius": 1.0,
        "reward": C.BOSS_REWARD,
        "damage": C.BOSS_DAMAGE,
        "attack_every": C.BOSS_ATTACK_EVERY,
        "reach": 1.4,
        "smash": C.BOSS_SMASH_PER_SEC,
        "aggro": C.BOSS_CHASE,
    },
}


class Goblin:
    """A baddie: a goblin, a zombie or the Zombie King boss."""

    solid = True  # False while weapons pass straight through it

    def __init__(self, parent, x, y, kind="goblin", hp=None):
        self.kind = kind
        self.spec = KINDS[kind]
        self.boss = kind == "boss"
        self.big = self.boss or self.spec.get(
            "big", False
        )  # pounds the castle, reaches high
        self.hp = self.max_hp = hp or self.spec["hp"]
        self.speed = self.spec["speed"]
        self.height = self.spec["height"]
        self.radius = self.spec["radius"]
        self.reward = self.spec["reward"]
        self.rig = self.spec["model"]()
        self.node = self.rig.root
        self.node.reparentTo(parent)
        self.bar = None
        self.pos = Vec3(x + 0.5, y + 0.5, 0)
        self.smash_timer = 0.0
        self.attack_timer = 0.0
        self.attacking = False
        self.prey = None
        self.flash = 0.0
        self.coins = 0
        self.bag = None
        self.shed = []
        self.pushing = False  # on a catapult crew, which moves it
        self.sink = 0.0
        self.lean = 0.0
        self.alive = True
        self.burning = 0.0
        self.burn_owner = 0
        self._phase = random.uniform(0, 6.28)
        self.node.setPos(self.pos)

    def hit(self, damage=1):
        """Returns True if this hit finished it off."""
        self.hp -= damage
        if self.hp > 0:
            if self.boss:
                self._lose_limbs()
            if self.bar is None:
                self.bar = HealthBar(self.node, self.height / self.node.getScale().z)
            self.bar.set(self.hp / self.max_hp)
            self.flash = HIT_FLASH
            self.node.setColorScale(2.5, 0.6, 0.6, 1)
            return False
        return True

    def _lose_limbs(self):
        """Drops limbs into self.shed as the King's health passes each BOSS_LIMBS share."""
        legs_before = self._legs()
        for share, name in C.BOSS_LIMBS:
            if self.hp <= self.max_hp * share and name in self.rig.limbs:
                limb = self.rig.limbs.pop(name)
                limb.clearColorScale()
                limb.wrtReparentTo(self.node.getParent())
                self.shed.append(limb)
        legs = self._legs()
        if legs == legs_before:
            return
        factors = {2: 1.0, 1: C.BOSS_LIMP_SPEED, 0: C.BOSS_CRAWL_SPEED}
        self.speed *= factors[legs] / factors[legs_before]
        if legs == 1:
            self.lean = 10 if "leg_l" in self.rig.limbs else -10
        else:
            self.lean = 0.0
            # no legs: the body drops to the ground and drags itself along
            self.sink = 0.75 * BOSS_SCALE
            self.height = self.spec["height"] - self.sink
        self.node.setZ(-self.sink)
        self.node.setR(self.lean)

    def _legs(self):
        return sum(leg in self.rig.limbs for leg in ("leg_l", "leg_r"))

    def cell(self):
        return int(self.pos.x // 1), int(self.pos.y // 1)

    def carry(self, coins):
        self.coins += coins
        if self.bag is None:
            self.bag = coin_stack_model()
            arm = self.rig.limbs.get("arm_l")
            if arm is None:
                # nothing to hold it with: it rides on top
                self.bag.reparentTo(self.node)
                self.bag.setPos(0, 0, self.height / self.node.getScale().z + 0.05)
            elif self.kind == "goblin":
                self.bag.reparentTo(arm)
                self.bag.setPos(0, 0.05, -0.5)
            else:
                self.bag.reparentTo(arm)
                self.bag.setPos(0, 0.6, -0.3)

    def empty_hands(self):
        self.coins = 0
        if self.bag is not None:
            self.bag.removeNode()
            self.bag = None

    def update(self, dt, world, events, players):
        """Appends events: ('castle', self), ('castle_hit', self), ('hurt', (player, self)), ('knock', self), ('smashed', cell), ('spotted', (player, self)), ('grabbed', self), ('build', (player, self))."""
        if self.flash > 0:
            self.flash -= dt
            if self.flash <= 0:
                self.node.clearColorScale()

        if self.pushing:
            return
        victim = self._player_in_reach(players)
        if victim:
            if self.coins:
                events.append(("build", (victim, self)))
            self._attack(dt, victim, events)
            return
        self.attacking = False

        prey = self._prey(players)
        if prey is not self.prey and prey is not None:
            events.append(("spotted", (prey, self)))
        self.prey = prey
        if prey and self.coins:
            events.append(("build", (prey, self)))
        if prey:
            self._chase(dt, world, prey.pos, events)
            return

        pile = self._pile(world)
        if pile:
            to = pile.pos - self.pos
            to.z = 0
            if to.length() < C.PICKUP_RADIUS:
                self.carry(world.take_pile(pile))
                events.append(("grabbed", self))
            else:
                self._chase(dt, world, pile.pos, events)
            return

        self._to_castle(dt, world, events)

    def _to_castle(self, dt, world, events):
        step = world.next_step(*self.cell())
        if step is None:
            if not in_map(*self.cell()):
                # freed off the edge of the map (a catapult crew): walk back on
                to = Vec3(C.MAP_SIZE / 2, C.MAP_SIZE / 2, 0) - self.pos
                to.z = 0
                self._walk(dt, to, to.length())
            return
        to = Vec3(step[0] + 0.5, step[1] + 0.5, 0) - self.pos
        dist = to.length()
        if in_castle(*step) and dist <= 1.05 + (self.radius - 0.45 if self.big else 0):
            if not self.big:
                events.append(("castle", self))
                return
            self._face(to)
            self._pound(dt, events, ("castle_hit", self), C.BOSS_CASTLE_EVERY)
            return
        if step in world.items and dist <= 0.95:
            self._smash(dt, world, step, to, events)
            return
        self._walk(dt, to, dist)

    def _player_in_reach(self, players):
        vertical = 4.5 if self.big else 1.2
        for p in players:
            if not p.alive:
                continue
            d = p.pos - self.pos
            flat = math.hypot(d.x, d.y)
            if (
                flat <= self.radius + PLAYER_RADIUS + self.spec["reach"] - 0.45
                and -0.5 < d.z < vertical
            ):
                return p
        return None

    def _prey(self, players):
        best, best_d = None, None
        for p in players:
            if not p.alive or p.pos.z > C.SAFE_HEIGHT:
                continue
            d = (p.pos - self.pos).length()
            limit = self.spec["aggro"]
            if p is self.prey:
                limit += C.GIVE_UP_EXTRA
            if d < limit and (best_d is None or d < best_d):
                best, best_d = p, d
        return best

    def _pile(self, world):
        """The nearest pile of coins on the ground it can see, if it's free to grab one."""
        if self.big or self.coins:
            return None
        near = [
            p
            for p in world.piles
            if p.pos.z < 0.5 and (p.pos - self.pos).length() < self.spec["aggro"]
        ]
        return min(near, key=lambda p: (p.pos - self.pos).length(), default=None)

    def _attack(self, dt, victim, events):
        if not self.attacking:
            self.attacking = True
            self.attack_timer = self.spec["attack_every"] - 0.4
        self._face(victim.pos - self.pos)
        self._pound(dt, events, ("hurt", (victim, self)), self.spec["attack_every"])

    def _pound(self, dt, events, event, every):
        before = self.attack_timer
        self.attack_timer += dt
        if int(self.attack_timer / every) != int(before / every):
            events.append(event)
        self.smash_timer += dt
        self._smash_pose()

    def _chase(self, dt, world, target, events):
        to = target - self.pos
        to.z = 0
        dist = to.length()
        if dist < 1e-4:
            return
        ahead = self.pos + to / dist * (self.radius + 0.1)
        cell = (int(ahead.x // 1), int(ahead.y // 1))
        if world.height(*cell) > 0:
            if cell in world.items and world.items[cell].owner != C.BADDIE:
                self._smash(dt, world, cell, to, events)
                return
            # slide along the castle (or a baddie tower) rather than stand stuck against it
            for along in sorted(
                (Vec3(to.x, 0, 0), Vec3(0, to.y, 0)), key=lambda v: -v.length()
            ):
                if along.length() < 0.05:
                    continue
                side = self.pos + along / along.length() * (self.radius + 0.1)
                if world.height(int(side.x // 1), int(side.y // 1)) == 0:
                    self._walk(dt, along, along.length())
                    return
            return
        self._walk(dt, to, dist)

    def _smash(self, dt, world, cell, to, events):
        if world.items[cell].owner == C.BADDIE:
            return
        if int((self.smash_timer + dt) / KNOCK_EVERY) != int(
            self.smash_timer / KNOCK_EVERY
        ):
            events.append(("knock", self))
        self.smash_timer += dt
        self._face(to)
        self._smash_pose()
        if world.damage(cell[0], cell[1], self.spec["smash"] * dt):
            events.append(("smashed", cell))

    def _walk(self, dt, to, dist):
        move = min(dist, self.speed * dt)
        if dist > 1e-4:
            self.pos += to / dist * move
            self._face(to)
        self._phase += dt * self.speed * 5 / (BOSS_SCALE if self.boss else 1)
        if self.kind == "goblin":
            self.rig.walk(self._phase)
        else:
            self.rig.walk(self._phase, legs=22, arms=0)
            for arm in ("arm_l", "arm_r"):
                if arm in self.rig.limbs:
                    self.rig.limbs[arm].setP(6 * math.sin(self._phase * 0.5))
            wobble = 12 if self.lean else 4
            self.node.setR(self.lean + wobble * math.sin(self._phase))
        bob = abs(math.sin(self._phase)) * (0.25 if self.lean else 0.06)
        self.node.setPos(self.pos.x, self.pos.y, bob - self.sink)

    def _smash_pose(self):
        t = self.smash_timer * (7 if self.boss else 12)
        if self.kind == "goblin":
            self.rig.limbs["arm_r"].setP(70 + 60 * math.sin(t))
        else:
            for arm in ("arm_l", "arm_r"):
                if arm in self.rig.limbs:
                    self.rig.limbs[arm].setP(
                        -25 * abs(math.sin(t)) + (20 if self.boss else 0)
                    )
        for leg in ("leg_l", "leg_r"):
            if leg in self.rig.limbs:
                self.rig.limbs[leg].setP(0)

    def _face(self, direction):
        self.node.setH(math.degrees(math.atan2(-direction.x, direction.y)))

    def hit_by(self, p):
        dx, dy = p.x - self.pos.x, p.y - self.pos.y
        return (
            self.solid
            and dx * dx + dy * dy < self.radius * self.radius
            and self.pos.z <= p.z <= self.pos.z + self.height
        )

    def remove(self):
        self.alive = False
        self.node.removeNode()


class FallingLimb:
    """A limb knocked off the Zombie King: it tumbles, lies on the ground a while, then sinks away."""

    LIE = 8.0
    SINK = 1.5

    def __init__(self, node, centre):
        self.node = node
        away = node.getPos() - centre
        away.z = 0
        if away.length() > 1e-4:
            away.normalize()
        self.vel = away * 2.5 + Vec3(0, 0, 4)
        self.spin = Vec3(
            random.uniform(-200, 200),
            random.uniform(-300, 300),
            random.uniform(-200, 200),
        )
        self.arm = node.getName().startswith("arm")
        # half the thickness of the lying limb, at the King's scale
        self.rest = 0.16 if self.arm else 0.25
        self.age = 0.0
        self.landed = None

    def update(self, dt, world):
        """Returns 'landed' the frame it hits the ground and 'gone' once it has sunk away."""
        self.age += dt
        n = self.node
        if self.landed is None:
            self.vel.z -= C.GRAVITY * dt
            n.setPos(n.getPos() + self.vel * dt)
            n.setHpr(n.getHpr() + self.spin * dt)
            ground = world.height_at(n.getX(), n.getY()) + self.rest
            if n.getZ() <= ground and self.vel.z < 0:
                n.setZ(ground)
                n.setHpr(n.getH(), 0 if self.arm else 90, 0)
                self.landed = self.age
                return "landed"
            return None
        lying = self.age - self.landed
        if lying > self.LIE:
            n.setZ(n.getZ() - dt * 0.8)
            if lying > self.LIE + self.SINK:
                n.removeNode()
                return "gone"
        return None


class Poof:
    """A puff of cubes that drift out and fade."""

    LIFE = 0.6

    def __init__(self, parent, pos, color, count=8):
        self.age = 0.0
        self.bits = []
        for _ in range(count):
            n = box_model((0.25, 0.25, 0.25), color)
            n.reparentTo(parent)
            n.setTransparency(TransparencyAttrib.MAlpha)
            n.setLightOff()
            n.setPos(
                pos
                + Vec3(
                    random.uniform(-0.3, 0.3),
                    random.uniform(-0.3, 0.3),
                    random.uniform(0.2, 1.0),
                )
            )
            vel = Vec3(
                random.uniform(-1.5, 1.5),
                random.uniform(-1.5, 1.5),
                random.uniform(0.5, 2.0),
            )
            self.bits.append((n, vel))

    def update(self, dt):
        self.age += dt
        t = self.age / self.LIFE
        for n, vel in self.bits:
            n.setPos(n.getPos() + vel * dt)
            n.setScale(1 + t * 1.5)
            n.setAlphaScale(max(0.0, 1 - t))
        if t >= 1:
            for n, _ in self.bits:
                n.removeNode()
            return False
        return True
