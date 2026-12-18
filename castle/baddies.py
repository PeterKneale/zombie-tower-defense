"""Extra baddies that turn up at random in the waves, each with its own look, sound and trick."""

import math

from panda3d.core import TransparencyAttrib, Vec3

from . import config as C
from .goblins import KINDS, Goblin
from .rig import Rig
from .world import in_castle

SPIDER_BODY = (0.2, 0.12, 0.26, 1)
SPIDER_BACK = (0.55, 0.2, 0.6, 1)
SPIDER_EYE = (1.0, 0.25, 0.2, 1)
FANG = (0.92, 0.9, 0.8, 1)
CLIMB_SPEED = 2.5
CASTLE_CENTRE = Vec3(
    (C.CASTLE_MIN + C.CASTLE_MAX + 1) / 2, (C.CASTLE_MIN + C.CASTLE_MAX + 1) / 2, 0
)


def spider_model(body=SPIDER_BODY, back=SPIDER_BACK):
    r = Rig("spider")
    b = r.body
    b.box((-0.32, -0.6, 0.22), (0.64, 0.62, 0.42), body)
    b.box((-0.18, -0.5, 0.64), (0.36, 0.4, 0.04), back)
    b.box((-0.05, -0.62, 0.35), (0.1, 0.02, 0.2), back)
    b.box((-0.22, 0.02, 0.24), (0.44, 0.4, 0.3), body)
    for x, z in (
        (-0.16, 0.44),
        (-0.06, 0.47),
        (0.02, 0.47),
        (0.12, 0.44),
        (-0.1, 0.38),
        (0.06, 0.38),
    ):
        b.box((x, 0.42, z), (0.05, 0.02, 0.05), SPIDER_EYE)
    b.box((-0.12, 0.4, 0.14), (0.06, 0.06, 0.14), FANG)
    b.box((0.06, 0.4, 0.14), (0.06, 0.06, 0.14), FANG)
    for k, y in enumerate((0.32, 0.18, 0.02, -0.16)):
        for side in (-1, 1):
            out = 0.0 if side > 0 else -0.5
            r.limb(
                f"leg{k}{'l' if side < 0 else 'r'}",
                (0.2 * side, y, 0.42),
                [
                    ((out, -0.03, 0.0), (0.5, 0.06, 0.06), body),
                    ((0.46 * side - 0.03, -0.03, -0.42), (0.06, 0.06, 0.46), body),
                ],
            )
    return r.finish()


KINDS["spider"] = {
    "model": spider_model,
    "hp": 2,
    "speed": C.SPIDER_SPEED,
    "height": 0.7,
    "radius": 0.5,
    "reward": C.SPIDER_REWARD,
    "damage": 1,
    "attack_every": 0.8,
    "reach": 0.8,
    "smash": 0,
    "aggro": C.GOBLIN_AGGRO,
    "smoke": SPIDER_BACK,
    "arrive": ("skitter", 1.0),
    "spotted": ("hiss", 1.0),
}


class Spider(Goblin):
    """Climbs straight over walls and towers instead of smashing them."""

    def __init__(self, parent, x, y, kind="spider"):
        super().__init__(parent, x, y, kind)

    def _to_castle(self, dt, world, events):
        self._climb(dt, world, CASTLE_CENTRE - self.pos, events, castle=True)

    def _chase(self, dt, world, target, events):
        self._climb(dt, world, target - self.pos, events, castle=False)

    def _climb(self, dt, world, to, events, castle):
        to.z = 0
        dist = to.length()
        if dist < 1e-4:
            return
        ahead = self.pos + to / dist * (self.radius + 0.1)
        cell = (int(ahead.x // 1), int(ahead.y // 1))
        if in_castle(*cell):
            if castle:
                events.append(("castle", self))
                return
            # slide along the castle wall towards a player
            for along in sorted(
                (Vec3(to.x, 0, 0), Vec3(0, to.y, 0)), key=lambda v: -v.length()
            ):
                if along.length() < 0.05:
                    continue
                side = self.pos + along / along.length() * (self.radius + 0.1)
                if not in_castle(int(side.x // 1), int(side.y // 1)):
                    self._walk(dt, along, along.length())
                    return
            return
        if world.height(*cell) > self.pos.z + 0.05:
            # up the face of the wall first, then over the top
            self._face(to)
            self.pos.z = min(world.height(*cell), self.pos.z + CLIMB_SPEED * dt)
            self._phase += dt * 10
            self._pose(climbing=True)
            self.node.setPos(self.pos)
            return
        self._walk(dt, to, dist)
        under = world.height(*self.cell())
        if self.pos.z > under:
            self.pos.z = max(under, self.pos.z - 5 * dt)
        self.node.setZ(self.pos.z)

    def _walk(self, dt, to, dist):
        move = min(dist, self.speed * dt)
        self.pos += to / dist * move
        self._face(to)
        self._phase += dt * self.speed * 6
        self._pose()
        self.node.setPos(
            self.pos.x, self.pos.y, self.pos.z + 0.03 * abs(math.sin(self._phase * 2))
        )

    def _pose(self, climbing=False):
        for name, leg in self.rig.limbs.items():
            k, side = int(name[3]), (1 if name[4] == "r" else -1)
            swing = math.sin(
                self._phase + k * math.pi / 2 + (math.pi if side > 0 else 0)
            )
            leg.setH(18 * swing)
            leg.setR(side * (25 if climbing else 8) * max(0.0, swing))
        self.node.setP(50 if climbing else 0)

    def _smash_pose(self):
        t = self.smash_timer * 10
        for k in (0, 1):
            for side, s in (("l", -1), ("r", 1)):
                self.rig.limbs[f"leg{k}{side}"].setR(s * (30 + 20 * math.sin(t)))


SLIME = (1.0, 0.45, 0.72, 1)
SLIME_SHINE = (1.0, 0.75, 0.88, 1)
SLIME_DARK = (0.7, 0.2, 0.45, 1)
SLIME_EYE = (0.12, 0.05, 0.1, 1)
SMALL_SLIME = 0.55
HOP = 0.45


def slime_model():
    r = Rig("slime")
    r.limb(
        "jelly",
        (0, 0, 0),
        [
            ((-0.4, -0.4, 0.0), (0.8, 0.8, 0.75), SLIME),
            ((-0.3, -0.3, 0.75), (0.6, 0.6, 0.06), SLIME),
            ((-0.28, -0.42, 0.55), (0.16, 0.02, 0.12), SLIME_SHINE),
            ((-0.25, 0.4, 0.4), (0.14, 0.02, 0.16), SLIME_EYE),
            ((0.11, 0.4, 0.4), (0.14, 0.02, 0.16), SLIME_EYE),
            ((-0.2, 0.41, 0.5), (0.05, 0.02, 0.05), SLIME_SHINE),
            ((0.16, 0.41, 0.5), (0.05, 0.02, 0.05), SLIME_SHINE),
            ((-0.12, 0.4, 0.2), (0.24, 0.02, 0.08), SLIME_DARK),
        ],
    )
    return r.finish()


def _slime(small):
    return {
        "model": slime_model,
        "hp": 1 if small else 3,
        "speed": C.SLIME_SPEED * (1.5 if small else 1.0),
        "height": 0.8 * (SMALL_SLIME if small else 1.0),
        "radius": 0.45 * (SMALL_SLIME if small else 1.0),
        "reward": C.SLIME_REWARD // (2 if small else 1),
        "damage": 1,
        "attack_every": 1.0,
        "reach": 0.75,
        "smash": C.GOBLIN_SMASH_PER_SEC,
        "aggro": C.GOBLIN_AGGRO,
        "smoke": SLIME,
        "arrive": ("boing", 1.4 if small else 1.0),
        "spotted": ("boing", 1.8 if small else 1.3),
        "splits": None if small else ("small slime", 2),
    }


KINDS["slime"] = _slime(False)
KINDS["small slime"] = _slime(True)


class Slime(Goblin):
    """Hops along squashing and stretching. A big one splits into two small ones."""

    def __init__(self, parent, x, y, kind="slime"):
        super().__init__(parent, x, y, kind)
        if kind == "small slime":
            self.node.setScale(SMALL_SLIME)
        self.jelly = self.rig.limbs["jelly"]

    def _walk(self, dt, to, dist):
        move = min(dist, self.speed * dt)
        self.pos += to / dist * move
        self._face(to)
        self._phase += dt * self.speed * 3.5
        self._squish(abs(math.sin(self._phase)))

    def _squish(self, up):
        # squashed flat on landing, stretched tall in the air
        stretch = 0.8 + 0.35 * up
        self.jelly.setScale(1 / math.sqrt(stretch), 1 / math.sqrt(stretch), stretch)
        self.node.setPos(self.pos.x, self.pos.y, self.pos.z + HOP * up)

    def _smash_pose(self):
        self._squish(abs(math.sin(self.smash_timer * 6)) * 0.4)


RIDER_SPIDER = (0.4, 0.15, 0.55, 1)
RIDER_BACK = (0.78, 0.4, 0.95, 1)
BONE = (0.92, 0.9, 0.82, 1)
HOLLOW = (0.08, 0.06, 0.08, 1)
BOW = (0.45, 0.25, 0.1, 1)
STRING = (0.85, 0.85, 0.85, 1)
RIDER_SCALE = 1.5
SADDLE = 0.66  # top of the spider's back, before scaling


def skeleton_model():
    r = Rig("skeleton")
    b = r.body
    b.box((-0.18, -0.1, 0.0), (0.36, 0.2, 0.12), BONE)
    b.box((-0.04, -0.04, 0.12), (0.08, 0.08, 0.4), BONE)
    for z in (0.22, 0.32, 0.42):
        b.box((-0.18, -0.09, z), (0.36, 0.18, 0.05), BONE)
    b.box((-0.24, -0.06, 0.5), (0.48, 0.12, 0.06), BONE)
    b.box((-0.15, -0.15, 0.58), (0.3, 0.3, 0.28), BONE)
    b.box((-0.1, 0.151, 0.7), (0.08, 0.01, 0.08), HOLLOW)
    b.box((0.02, 0.151, 0.7), (0.08, 0.01, 0.08), HOLLOW)
    b.box((-0.02, 0.151, 0.64), (0.04, 0.01, 0.04), HOLLOW)
    b.box((-0.09, 0.151, 0.6), (0.18, 0.01, 0.02), HOLLOW)
    for side in (-1, 1):
        b.box((0.2 * side - 0.03, -0.03, -0.3), (0.06, 0.06, 0.34), BONE)
    r.limb(
        "arm_l",
        (-0.24, 0, 0.5),
        [
            ((-0.03, 0.0, -0.03), (0.06, 0.42, 0.06), BONE),
            ((-0.03, 0.42, -0.36), (0.06, 0.05, 0.72), BOW),
            ((-0.03, 0.36, 0.32), (0.06, 0.08, 0.06), BOW),
            ((-0.03, 0.36, -0.36), (0.06, 0.08, 0.06), BOW),
            ((-0.01, 0.35, -0.32), (0.02, 0.01, 0.64), STRING),
        ],
    )
    r.limb("arm_r", (0.24, 0, 0.5), [((-0.03, 0.0, -0.03), (0.06, 0.32, 0.06), BONE)])
    return r.finish()


KINDS["rider"] = {
    "model": lambda: spider_model(RIDER_SPIDER, RIDER_BACK),
    "hp": C.RIDER_HP,
    "speed": C.RIDER_SPEED,
    "height": (SADDLE + 0.9) * RIDER_SCALE,
    "radius": 0.5 * RIDER_SCALE,
    "reward": 0,
    "drops": C.RIDER_COINS,
    "damage": C.RIDER_BITE_DAMAGE,
    "attack_every": 1.2,
    "reach": 1.0,
    "smash": 0,
    "aggro": C.ZOMBIE_AGGRO,
    "smoke": RIDER_BACK,
    "arrive": ("rattle", 1.0),
    "spotted": ("hiss", 0.7),
}


class Rider(Spider):
    """A skeleton archer on a big purple spider: the spider bites, the skeleton shoots."""

    def __init__(self, parent, x, y, kind="rider"):
        super().__init__(parent, x, y, kind)
        self.node.setScale(RIDER_SCALE)
        self.skeleton = skeleton_model()
        self.skeleton.root.reparentTo(self.node)
        self.skeleton.root.setPos(0, -0.25, SADDLE)
        self.reload = C.RIDER_RELOAD * 0.5
        self.draw = 0.0

    def bow(self):
        """Where arrows leave from, in world space."""
        return self.skeleton.limbs["arm_l"].getPos(self.node.getParent()) + Vec3(
            0, 0, 0.1
        )

    def aim(self, target):
        to = target - self.pos
        heading = math.degrees(math.atan2(-to.x, to.y))
        self.skeleton.root.setH(heading - self.node.getH())
        self.draw = 1.0

    def update(self, dt, world, events, players):
        super().update(dt, world, events, players)
        self.reload -= dt
        self.draw = max(0.0, self.draw - dt * 1.5)
        self.skeleton.limbs["arm_r"].setY(-0.18 * self.draw)
        if self.draw == 0:
            self.skeleton.root.setH(self.skeleton.root.getH() * max(0.0, 1 - 3 * dt))


GHOST = (0.86, 0.93, 1.0, 1)
GHOST_SHADE = (0.7, 0.8, 0.95, 1)
GHOST_EYE = (0.05, 0.05, 0.12, 1)
FADED = 0.12
HOVER = 0.35


def ghost_model():
    r = Rig("ghost")
    b = r.body
    b.box((-0.32, -0.28, 0.25), (0.64, 0.56, 0.75), GHOST)
    b.box((-0.25, -0.22, 1.0), (0.5, 0.44, 0.15), GHOST)
    for k, x in enumerate((-0.32, -0.16, 0.0, 0.16)):
        drop = 0.18 if k % 2 == 0 else 0.08
        b.box((x, -0.28, 0.25 - drop), (0.16, 0.56, drop), GHOST_SHADE)
    b.box((-0.2, 0.28, 0.7), (0.14, 0.02, 0.2), GHOST_EYE)
    b.box((0.06, 0.28, 0.7), (0.14, 0.02, 0.2), GHOST_EYE)
    b.box((-0.08, 0.28, 0.45), (0.16, 0.02, 0.16), GHOST_EYE)
    for side in (-1, 1):
        r.limb(
            f"arm_{'l' if side < 0 else 'r'}",
            (0.32 * side, 0, 0.75),
            [
                (
                    (-0.06 if side < 0 else -0.04, 0.0, -0.06),
                    (0.1, 0.35, 0.12),
                    GHOST_SHADE,
                )
            ],
        )
    return r.finish()


KINDS["ghost"] = {
    "model": ghost_model,
    "hp": 3,
    "speed": C.GHOST_SPEED,
    "height": 1.15 + HOVER,
    "radius": 0.45,
    "reward": C.GHOST_REWARD,
    "damage": 1,
    "attack_every": 1.0,
    "reach": 0.8,
    "smash": 0,
    "aggro": C.ZOMBIE_AGGRO,
    "smoke": GHOST,
    "arrive": ("wooo", 1.0),
    "spotted": ("wooo", 1.3),
}


class Ghost(Goblin):
    """Drifts straight through walls, and fades out every few seconds so weapons pass through it."""

    def __init__(self, parent, x, y, kind="ghost"):
        super().__init__(parent, x, y, kind)
        self.node.setTransparency(TransparencyAttrib.MAlpha)
        self.node.setDepthWrite(False)
        self.clock = C.GHOST_SEEN * 0.5
        self.alpha = 1.0

    @property
    def solid(self):
        return self.alpha > 0.5

    def update(self, dt, world, events, players):
        self.clock = (self.clock + dt) % (C.GHOST_SEEN + C.GHOST_HIDDEN)
        goal = 1.0 if self.clock < C.GHOST_SEEN else FADED
        self.alpha += max(-dt * 2.5, min(dt * 2.5, goal - self.alpha))
        self.node.setAlphaScale(self.alpha)
        super().update(dt, world, events, players)

    def _to_castle(self, dt, world, events):
        self._drift(dt, CASTLE_CENTRE - self.pos, events, castle=True)

    def _chase(self, dt, world, target, events):
        self._drift(dt, target - self.pos, events, castle=False)

    def _drift(self, dt, to, events, castle):
        to.z = 0
        dist = to.length()
        if dist < 1e-4:
            return
        ahead = self.pos + to / dist * (self.radius + 0.1)
        if in_castle(int(ahead.x // 1), int(ahead.y // 1)):
            if castle:
                events.append(("castle", self))
            return
        self._walk(dt, to, dist)

    def _walk(self, dt, to, dist):
        move = min(dist, self.speed * dt)
        self.pos += to / dist * move
        self._face(to)
        self._phase += dt * 3
        for name, sign in (("arm_l", 1), ("arm_r", -1)):
            self.rig.limbs[name].setP(10 + 12 * math.sin(self._phase + sign))
        self.node.setPos(
            self.pos.x, self.pos.y, self.pos.z + HOVER + 0.1 * math.sin(self._phase)
        )

    def _smash_pose(self):
        t = self.smash_timer * 8
        for name in ("arm_l", "arm_r"):
            self.rig.limbs[name].setP(40 + 30 * math.sin(t))


TROLL_SKIN = (0.52, 0.6, 0.48, 1)
TROLL_DARK = (0.38, 0.45, 0.35, 1)
LOINCLOTH = (0.45, 0.3, 0.15, 1)
TUSK = (0.95, 0.92, 0.8, 1)
TROLL_EYE = (1.0, 0.85, 0.1, 1)
CLUB = (0.4, 0.26, 0.12, 1)


def troll_model():
    r = Rig("troll")
    b = r.body
    b.box((-0.45, -0.3, 0.8), (0.9, 0.6, 0.9), TROLL_SKIN)
    b.box((-0.35, 0.28, 0.85), (0.7, 0.06, 0.5), TROLL_DARK)
    b.box((-0.47, -0.32, 0.75), (0.94, 0.64, 0.25), LOINCLOTH)
    b.box((-0.25, -0.15, 1.65), (0.5, 0.45, 0.4), TROLL_SKIN)
    b.box((-0.27, -0.17, 1.95), (0.54, 0.49, 0.12), TROLL_DARK)
    b.box((-0.18, 0.3, 1.85), (0.1, 0.02, 0.07), TROLL_EYE)
    b.box((0.08, 0.3, 1.85), (0.1, 0.02, 0.07), TROLL_EYE)
    b.box((-0.06, 0.3, 1.72), (0.12, 0.12, 0.1), TROLL_DARK)
    b.box((-0.2, 0.28, 1.62), (0.06, 0.06, 0.14), TUSK)
    b.box((0.14, 0.28, 1.62), (0.06, 0.06, 0.14), TUSK)
    for side in (-1, 1):
        r.limb(
            f"leg_{'l' if side < 0 else 'r'}",
            (0.22 * side, 0, 0.8),
            [
                ((-0.14, -0.15, -0.8), (0.28, 0.3, 0.8), TROLL_DARK),
                ((-0.16, -0.1, -0.8), (0.32, 0.4, 0.12), TROLL_SKIN),
            ],
        )
    r.limb(
        "arm_l",
        (-0.55, 0, 1.55),
        [((-0.12, -0.12, -0.95), (0.24, 0.24, 0.95), TROLL_SKIN)],
    )
    r.limb(
        "arm_r",
        (0.55, 0, 1.55),
        [
            ((-0.12, -0.12, -0.95), (0.24, 0.24, 0.95), TROLL_SKIN),
            ((-0.08, -0.08, -1.0), (0.16, 0.9, 0.16), CLUB),
            ((-0.14, 0.6, -1.06), (0.28, 0.45, 0.28), CLUB),
        ],
    )
    return r.finish()


KINDS["troll"] = {
    "model": troll_model,
    "hp": C.TROLL_HP,
    "speed": C.TROLL_SPEED,
    "height": 2.1,
    "radius": 0.7,
    "reward": C.TROLL_REWARD,
    "damage": C.TROLL_DAMAGE,
    "attack_every": 1.6,
    "reach": 1.1,
    "smash": C.TROLL_SMASH_PER_SEC,
    "aggro": C.ZOMBIE_AGGRO,
    "smoke": TROLL_SKIN,
    "arrive": ("grunt", 1.0),
    "spotted": ("grunt", 1.2),
}


class Troll(Goblin):
    """Big, slow and tough. Its club smashes walls fast."""

    def _walk(self, dt, to, dist):
        move = min(dist, self.speed * dt)
        self.pos += to / dist * move
        self._face(to)
        self._phase += dt * self.speed * 4
        self.rig.walk(self._phase, legs=25, arms=15)
        self.node.setR(5 * math.sin(self._phase))
        bob = abs(math.sin(self._phase)) * 0.1
        self.node.setPos(self.pos.x, self.pos.y, self.pos.z + bob)

    def _smash_pose(self):
        # club up over the head, then down
        t = self.smash_timer * 5
        self.rig.limbs["arm_r"].setP(110 * max(0.0, math.sin(t)) + 20)
        self.rig.limbs["arm_l"].setP(30)


PIG = (1.0, 0.66, 0.72, 1)
PIG_DARK = (0.88, 0.48, 0.58, 1)
PIG_BELLY = (1.0, 0.78, 0.82, 1)
NOSTRIL = (0.55, 0.2, 0.3, 1)
HOOF = (0.3, 0.2, 0.2, 1)
HELMET = (1.0, 0.8, 0.15, 1)
HELMET_DARK = (0.8, 0.55, 0.05, 1)
PLUME = (0.85, 0.1, 0.15, 1)
BELT = (0.4, 0.25, 0.12, 1)
PIGGY_SCALE = 2.6


def piggy_model():
    r = Rig("piggy")
    b = r.body
    b.box((-0.45, -0.32, 0.6), (0.9, 0.64, 0.8), PIG)
    b.box((-0.32, 0.31, 0.65), (0.64, 0.04, 0.55), PIG_BELLY)
    b.box((-0.47, -0.34, 0.62), (0.94, 0.68, 0.12), BELT)
    b.box((-0.08, 0.33, 0.62), (0.16, 0.04, 0.12), HELMET)
    b.box((-0.35, -0.3, 1.38), (0.7, 0.62, 0.55), PIG)
    b.box((-0.17, 0.31, 1.42), (0.34, 0.14, 0.22), PIG_DARK)
    b.box((-0.11, 0.45, 1.48), (0.07, 0.01, 0.09), NOSTRIL)
    b.box((0.04, 0.45, 1.48), (0.07, 0.01, 0.09), NOSTRIL)
    b.box((-0.26, 0.32, 1.66), (0.12, 0.01, 0.1), (1, 1, 1, 1))
    b.box((0.14, 0.32, 1.66), (0.12, 0.01, 0.1), (1, 1, 1, 1))
    b.box((-0.22, 0.33, 1.66), (0.06, 0.01, 0.08), (0.05, 0.05, 0.05, 1))
    b.box((0.16, 0.33, 1.66), (0.06, 0.01, 0.08), (0.05, 0.05, 0.05, 1))
    for side in (-1, 1):
        b.box((0.3 * side - 0.1, -0.1, 1.85), (0.2, 0.08, 0.22), PIG_DARK)
    # the gold helmet, with a nose guard and a red plume
    b.box((-0.38, -0.33, 1.78), (0.76, 0.68, 0.22), HELMET)
    b.box((-0.32, -0.28, 2.0), (0.64, 0.58, 0.1), HELMET)
    b.box((-0.39, -0.34, 1.76), (0.78, 0.7, 0.05), HELMET_DARK)
    b.box((-0.04, 0.33, 1.56), (0.08, 0.04, 0.26), HELMET)
    b.box((-0.05, -0.25, 2.1), (0.1, 0.5, 0.18), PLUME)
    b.box((-0.05, -0.32, 1.95), (0.1, 0.1, 0.25), PLUME)
    b.box((-0.06, -0.37, 0.95), (0.12, 0.06, 0.06), PIG_DARK)
    for side in (-1, 1):
        r.limb(
            f"leg_{'l' if side < 0 else 'r'}",
            (0.22 * side, 0, 0.62),
            [
                ((-0.15, -0.15, -0.62), (0.3, 0.3, 0.62), PIG),
                ((-0.16, -0.12, -0.62), (0.32, 0.36, 0.12), HOOF),
            ],
        )
    r.limb("arm_l", (-0.58, 0, 1.25), [((-0.12, -0.12, -0.7), (0.24, 0.24, 0.7), PIG)])
    r.limb(
        "arm_r",
        (0.58, 0, 1.25),
        [
            ((-0.12, -0.12, -0.7), (0.24, 0.24, 0.7), PIG),
            ((-0.1, -0.1, -0.82), (0.2, 0.2, 0.14), HOOF),
            # the massive gold sword, held pointing forward
            ((-0.06, -0.06, -0.8), (0.12, 0.3, 0.12), HELMET_DARK),
            ((-0.28, 0.22, -0.82), (0.56, 0.1, 0.16), HELMET),
            ((-0.1, 0.3, -0.8), (0.2, 1.7, 0.08), HELMET),
            ((-0.04, 0.3, -0.84), (0.08, 1.7, 0.16), HELMET_DARK),
            ((-0.06, 2.0, -0.8), (0.12, 0.15, 0.08), HELMET),
        ],
    )
    return r.finish()


KINDS["piggy"] = {
    "model": piggy_model,
    "hp": C.PIGGY_HP,
    "speed": C.PIGGY_SPEED,
    "height": 2.2 * PIGGY_SCALE,
    "radius": 0.5 * PIGGY_SCALE,
    "reward": C.PIGGY_REWARD,
    "damage": C.PIGGY_DAMAGE,
    "castle_damage": C.PIGGY_CASTLE_DAMAGE,
    "attack_every": 1.8,
    "reach": 2.4,
    "smash": C.BOSS_SMASH_PER_SEC * 1.5,
    "aggro": C.BOSS_CHASE,
    "big": True,
    "smoke": PIG,
    "arrive": ("oink", 0.6),
    "spotted": ("snort", 0.6),
}


class Piggy(Goblin):
    """The Piggy Piggy: a gigantic pig in a gold helmet swinging a massive gold sword."""

    def __init__(self, parent, x, y, kind="piggy", hp=None):
        super().__init__(parent, x, y, kind, hp)
        self.node.setScale(PIGGY_SCALE)

    def _walk(self, dt, to, dist):
        move = min(dist, self.speed * dt)
        self.pos += to / dist * move
        self._face(to)
        self._phase += dt * self.speed * 5 / PIGGY_SCALE
        self.rig.walk(self._phase, legs=25, arms=10)
        self.rig.limbs["arm_r"].setP(20)
        self.node.setR(4 * math.sin(self._phase))
        bob = abs(math.sin(self._phase)) * 0.15
        self.node.setPos(self.pos.x, self.pos.y, self.pos.z + bob)

    def _smash_pose(self):
        # the sword goes high over the helmet, then crashes down
        t = (self.smash_timer % 1.8) / 1.8
        lift = (
            math.sin(min(1.0, t / 0.7) * math.pi / 2)
            if t < 0.7
            else 1 - (t - 0.7) / 0.3
        )
        self.rig.limbs["arm_r"].setP(20 + 130 * lift)
        self.rig.limbs["arm_l"].setP(30 * lift)


SPECIAL = {
    "piggy": Piggy,
    "troll": Troll,
    "spider": Spider,
    "slime": Slime,
    "small slime": Slime,
    "rider": Rider,
    "ghost": Ghost,
}


def make_baddie(parent, x, y, kind, hp=None):
    if hp is not None:
        return SPECIAL.get(kind, Goblin)(parent, x, y, kind, hp)
    return SPECIAL.get(kind, Goblin)(parent, x, y, kind)
