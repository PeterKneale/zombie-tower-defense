import math
import random

from panda3d.core import Vec3

from . import config as C
from .goblins import KINDS, Goblin
from .rig import Rig
from .voxels import BoxMesh

WOOD = (0.5, 0.32, 0.15, 1)
DARK_WOOD = (0.32, 0.2, 0.1, 1)
IRON = (0.35, 0.35, 0.38, 1)
ROCK = (0.45, 0.42, 0.4, 1)
EMBER = (1.0, 0.45, 0.1, 1)
REST_PITCH = 15
FLING_TIME = 0.35
SPLASH_RADIUS = 1.6


def boulder_model():
    m = BoxMesh()
    m.box((-0.25, -0.25, -0.25), (0.5, 0.5, 0.5), ROCK)
    m.box((-0.2, -0.27, -0.1), (0.25, 0.02, 0.2), EMBER)
    m.box((0.05, 0.25, -0.15), (0.15, 0.02, 0.25), EMBER)
    return m.node_path("boulder")


def catapult_model():
    r = Rig("catapult")
    b = r.body
    b.box((-0.75, -1.2, 0.35), (0.2, 2.4, 0.2), WOOD)
    b.box((0.55, -1.2, 0.35), (0.2, 2.4, 0.2), WOOD)
    for y in (-1.0, 0.0, 0.9):
        b.box((-0.75, y, 0.4), (1.5, 0.2, 0.15), DARK_WOOD)
    for x in (-0.95, 0.75):
        for y in (-0.95, 0.75):
            b.box((x, y, 0), (0.2, 0.55, 0.55), DARK_WOOD)
            b.box((x - 0.01, y + 0.2, 0.2), (0.22, 0.15, 0.15), IRON)
    for x in (-0.6, 0.45):
        b.box((x, -0.1, 0.5), (0.15, 0.2, 1.0), WOOD)
    b.box((-0.6, -0.1, 1.45), (1.2, 0.2, 0.15), DARK_WOOD)
    b.box((-0.45, 0.75, 0.55), (0.9, 0.3, 0.25), DARK_WOOD)
    r.limb(
        "arm",
        (0, 0, 1.4),
        [
            ((-0.08, -1.7, -0.08), (0.16, 1.9, 0.16), WOOD),
            ((-0.25, -1.95, -0.05), (0.5, 0.45, 0.12), DARK_WOOD),
            ((-0.25, 0.1, -0.35), (0.5, 0.35, 0.45), IRON),
        ],
    )
    rig = r.finish()
    ball = boulder_model()
    ball.reparentTo(r.limbs["arm"])
    ball.setPos(0, -1.72, 0.3)
    return rig


KINDS["catapult"] = {
    "model": catapult_model,
    "hp": C.CATAPULT_HP,
    "speed": C.CATAPULT_SPEED,
    "height": 2.0,
    "radius": 1.1,
    "reward": C.CATAPULT_REWARD,
    "damage": 0,
    "attack_every": C.CATAPULT_RELOAD,
    "reach": 0,
    "smash": C.CATAPULT_SMASH_PER_SEC,
    "aggro": 0,
}


class Catapult(Goblin):
    """Rolls towards the castle with its driver and crew, then lobs flaming boulders at it."""

    def __init__(self, parent, x, y):
        super().__init__(parent, x, y, "catapult")
        self.arm = self.rig.limbs["arm"]
        self.ball = self.arm.find("boulder")
        self.arm.setP(REST_PITCH)
        self.reload = C.CATAPULT_RELOAD * 0.5
        self.fling = 0.0
        self.released = False
        self.driver = Goblin(parent, x, y, "zombie", hp=C.CATAPULT_DRIVER_HP)
        self.crew = [Goblin(parent, x, y, "goblin") for _ in range(C.CATAPULT_CREW)]
        for g in [self.driver] + self.crew:
            g.pushing = True
        self.stopped = False
        self.wheel_phase = 0.0
        self._place_crew(moving=False)

    def update(self, dt, world, events, players):
        """Appends ('throw', (self, start)), ('stopped', self), ('knock', self) and ('smashed', cell) events."""
        if self.flash > 0:
            self.flash -= dt
            if self.flash <= 0:
                self.node.clearColorScale()
        self._swing_arm(dt, events)
        if self.stopped:
            return
        if not self.driver.alive:
            self.stopped = True
            self._free_crew()
            events.append(("stopped", self))
            return

        centre = Vec3(
            (C.CASTLE_MIN + C.CASTLE_MAX + 1) / 2,
            (C.CASTLE_MIN + C.CASTLE_MAX + 1) / 2,
            0,
        )
        to_castle = centre - self.pos
        to_castle.z = 0
        if to_castle.length() <= C.CATAPULT_RANGE:
            self._face(to_castle)
            self.reload -= dt
            if self.reload <= 0 and self.fling <= 0:
                self.fling = FLING_TIME
                self.released = False
                self.reload = C.CATAPULT_RELOAD
            self._place_crew(moving=False)
            return

        step = world.next_step(*self.cell())
        if step is None:
            self._place_crew(moving=False)
            return
        to = Vec3(step[0] + 0.5, step[1] + 0.5, 0) - self.pos
        dist = to.length()
        if step in world.items and dist <= 1.3:
            self._smash(dt, world, step, to, events)
            self._place_crew(moving=False)
            return
        move = min(dist, self.speed * dt)
        if dist > 1e-4:
            self.pos += to / dist * move
            self._face(to)
        self.wheel_phase += move * 4
        self.node.setPos(self.pos.x, self.pos.y, 0.03 * abs(math.sin(self.wheel_phase)))
        self.node.setR(1.5 * math.sin(self.wheel_phase * 0.7))
        self._place_crew(moving=True)

    def _smash_pose(self):
        pass

    def _swing_arm(self, dt, events):
        if self.fling > 0:
            self.fling = max(0.0, self.fling - dt)
            t = 1 - self.fling / FLING_TIME
            self.arm.setP(REST_PITCH - 125 * t * t)
            if t >= 0.6 and not self.released:
                self.released = True
                start = self.ball.getPos(self.node.getParent())
                self.ball.hide()
                events.append(("throw", (self, start)))
        elif self.arm.getP() < REST_PITCH:
            self.arm.setP(min(REST_PITCH, self.arm.getP() + 60 * dt))
            if self.arm.getP() >= REST_PITCH:
                self.ball.show()

    def _place_crew(self, moving):
        h = math.radians(self.node.getH())
        fwd = Vec3(-math.sin(h), math.cos(h), 0)
        side = Vec3(math.cos(h), math.sin(h), 0)
        spots = [(self.driver, fwd * 1.9)]
        for k, g in enumerate(self.crew):
            row, col = divmod(k, 4)
            spots.append((g, -fwd * (1.75 + row * 0.6) + side * ((col - 1.5) * 0.55)))
        for g, offset in spots:
            if not g.alive or not g.pushing:
                continue
            g.pos = self.pos + offset
            g.node.setPos(g.pos)
            g.node.setH(self.node.getH())
            if moving:
                g._phase += 0.12
                g.rig.walk(g._phase)
            else:
                g.rig.stand()
            if g.kind == "goblin":
                for arm in ("arm_l", "arm_r"):
                    g.rig.limbs[arm].setP(75)

    def _free_crew(self):
        for g in [self.driver] + self.crew:
            g.pushing = False
            if g.alive and g.kind == "goblin":
                g.rig.stand()

    def remove(self):
        self._free_crew()
        super().remove()


class Boulder:
    """A flaming boulder on its way to the castle."""

    FLIGHT = 2.0

    def __init__(self, parent, start, target):
        self.start = Vec3(start)
        self.target = Vec3(target)
        self.age = 0.0
        self.node = boulder_model()
        self.node.reparentTo(parent)
        self.node.setScale(1.3)
        self.spin = Vec3(random.uniform(200, 400), random.uniform(100, 300), 0)
        self.pos = Vec3(start)

    def update(self, dt):
        """Returns True once it has landed."""
        self.age += dt
        t = min(1.0, self.age / self.FLIGHT)
        self.pos = self.start + (self.target - self.start) * t
        self.pos.z += 10 * t * (1 - t)
        self.node.setPos(self.pos)
        self.node.setHpr(self.node.getHpr() + self.spin * dt)
        return t >= 1.0

    def remove(self):
        self.node.removeNode()
