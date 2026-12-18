import math

from panda3d.core import Vec3

from . import config as C
from .rig import HealthBar, Rig

MANE = (0.18, 0.12, 0.08, 1)
SADDLE = (0.4, 0.22, 0.1, 1)
HOOF = (0.15, 0.13, 0.12, 1)
EYE = (0.05, 0.05, 0.08, 1)
LEGS = ("front_l", "front_r", "back_l", "back_r")
HURT_FLASH = 0.15


def horse_model(colour):
    dark = (colour[0] * 0.6, colour[1] * 0.6, colour[2] * 0.6, 1)
    r = Rig("horse")
    b = r.body
    b.box((-0.28, -0.75, 0.75), (0.56, 1.5, 0.6), colour)
    b.box((-0.18, 0.55, 1.1), (0.36, 0.35, 0.6), colour)
    b.box((-0.16, 0.75, 1.5), (0.32, 0.6, 0.3), colour)
    b.box((-0.12, 1.3, 1.5), (0.24, 0.1, 0.2), dark)
    b.box((-0.17, 0.95, 1.65), (0.02, 0.08, 0.08), EYE)
    b.box((0.15, 0.95, 1.65), (0.02, 0.08, 0.08), EYE)
    b.box((-0.06, 0.5, 1.2), (0.12, 0.45, 0.68), MANE)
    b.box((-0.12, 0.8, 1.8), (0.08, 0.06, 0.15), dark)
    b.box((0.04, 0.8, 1.8), (0.08, 0.06, 0.15), dark)
    b.box((-0.07, -0.85, 0.75), (0.14, 0.12, 0.5), MANE)
    b.box((-0.3, -0.35, 1.33), (0.6, 0.6, 0.08), SADDLE)
    b.box((-0.32, -0.15, 0.95), (0.04, 0.2, 0.4), SADDLE)
    b.box((0.28, -0.15, 0.95), (0.04, 0.2, 0.4), SADDLE)
    for name, (x, y) in zip(
        LEGS, ((-0.17, 0.6), (0.17, 0.6), (-0.17, -0.6), (0.17, -0.6))
    ):
        r.limb(
            name,
            (x, y, 0.8),
            [
                ((-0.08, -0.08, -0.8), (0.16, 0.16, 0.8), dark),
                ((-0.09, -0.09, -0.8), (0.18, 0.18, 0.14), HOOF),
            ],
        )
    return r.finish()


class Horse:
    """A player's horse: stands at its home cell, carries its owner and takes the hits while ridden."""

    def __init__(self, parent, x, y, owner):
        self.home = (x, y)
        self.owner = owner
        self.index = owner
        self.rig = horse_model(C.PLAYER_COLORS[owner])
        self.node = self.rig.root
        self.node.reparentTo(parent)
        self.bar = None
        self.flash = 0.0
        self.phase = 0.0
        self.go_home()

    @property
    def alive(self):
        return self.here

    def go_home(self):
        """Back at its spot with full hearts, ready for the next fight."""
        self.pos = Vec3(self.home[0] + 0.5, self.home[1] + 0.5, 0)
        self.hearts = C.HORSE_HEARTS
        self.here = True
        self.rider = None
        self.node.show()
        self.node.setPos(self.pos)
        self.node.setH(0)
        self.node.clearColorScale()
        if self.bar is not None:
            self.bar.root.removeNode()
            self.bar = None
        for leg in LEGS:
            self.rig.limbs[leg].setP(0)

    def hurt(self, amount):
        """Returns True if that hit made it run off."""
        self.hearts = max(0, self.hearts - amount)
        self.flash = HURT_FLASH
        self.node.setColorScale(2.0, 0.6, 0.6, 1)
        if self.hearts == 0:
            self.here = False
            self.node.hide()
            return True
        return False

    def update(self, dt):
        if self.flash > 0:
            self.flash -= dt
            if self.flash <= 0:
                self.node.clearColorScale()
        if not self.here:
            return
        rider = self.rider
        if rider is None:
            if self.hearts < C.HORSE_HEARTS:
                if self.bar is None:
                    self.bar = HealthBar(self.node, 1.9)
                self.bar.root.show()
                self.bar.set(self.hearts / C.HORSE_HEARTS)
            return
        if self.bar is not None:
            self.bar.root.hide()
        moved = (rider.pos - self.pos).length()
        self.pos = Vec3(rider.pos)
        self.node.setPos(self.pos)
        self.node.setH(rider.yaw)
        if moved > 1e-4:
            self.phase += moved * 2.2
            swing = 35 * math.sin(self.phase)
            for leg, sign in zip(LEGS, (1, -1, -1, 1)):
                self.rig.limbs[leg].setP(sign * swing)
        else:
            for leg in LEGS:
                self.rig.limbs[leg].setP(0)

    def remove(self):
        self.node.removeNode()
