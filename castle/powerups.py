"""Glowing power-up orbs that pop up during a fight: run through one to grab it."""

import math
import random

from panda3d.core import Vec3

from .voxels import BoxMesh

# kind -> (label shown while it lasts, orb colour, icon colour)
KINDS = {
    "heart": ("Hearts refilled!", (1.0, 0.3, 0.35, 1), (1, 1, 1, 1)),
    "speed": ("SUPER SPEED", (0.4, 1.0, 0.4, 1), (1, 1, 0.6, 1)),
    "power": ("TRIPLE POWER", (1.0, 0.55, 0.1, 1), (1, 0.95, 0.5, 1)),
}


def orb_model(kind):
    _, colour, icon = KINDS[kind]
    m = BoxMesh()
    m.box((-0.2, -0.2, -0.2), (0.4, 0.4, 0.4), colour)
    m.box((-0.25, -0.12, -0.12), (0.5, 0.24, 0.24), colour)
    m.box((-0.12, -0.25, -0.12), (0.24, 0.5, 0.24), colour)
    m.box((-0.12, -0.12, -0.25), (0.24, 0.24, 0.5), colour)
    if kind == "heart":
        for x, z, w, h in (
            (-0.1, 0.0, 0.08, 0.1),
            (0.02, 0.0, 0.08, 0.1),
            (-0.06, -0.08, 0.12, 0.1),
        ):
            for y in (-0.27, 0.25):
                m.box((x, y, z), (w, 0.02, h), icon)
    elif kind == "speed":
        for y in (-0.27, 0.25):
            m.box((-0.02, y, 0.0), (0.12, 0.02, 0.12), icon)
            m.box((-0.1, y, -0.12), (0.12, 0.02, 0.12), icon)
    else:
        for y in (-0.27, 0.25):
            m.box((-0.06, y, -0.12), (0.12, 0.02, 0.24), icon)
            m.box((-0.12, y, 0.04), (0.24, 0.02, 0.08), icon)
    return m.node_path(f"orb-{kind}")


class PowerUp:
    def __init__(self, parent, x, y, kind):
        self.kind = kind
        self.pos = Vec3(x + 0.5, y + 0.5, 0)
        self.node = orb_model(kind)
        self.node.reparentTo(parent)
        self.node.setLightOff(1)
        self.clock = random.uniform(0, 6)
        self.update(0)

    def update(self, dt):
        self.clock += dt
        self.node.setPos(self.pos + Vec3(0, 0, 0.7 + 0.15 * math.sin(self.clock * 3)))
        self.node.setH(self.clock * 90)
        self.node.setScale(1 + 0.08 * math.sin(self.clock * 6))

    def remove(self):
        self.node.removeNode()
