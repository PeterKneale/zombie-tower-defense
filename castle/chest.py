"""Gold treasure chests that turn up each fight: bash one open for a pile of coins."""

import math
import random

from panda3d.core import Vec3

from . import config as C
from .voxels import BoxMesh

GOLD = (1.0, 0.78, 0.15, 1)
GOLD_DARK = (0.78, 0.52, 0.08, 1)
WOOD = (0.45, 0.26, 0.1, 1)
LOCK = (0.25, 0.25, 0.28, 1)
SIZE = (0.8, 0.55, 0.45)


def _chest_parts():
    w, d, h = SIZE
    body = BoxMesh()
    body.box((-w / 2, -d / 2, 0), (w, d, h), WOOD)
    for x in (-w / 2 - 0.01, w / 2 - 0.09):
        body.box((x, -d / 2 - 0.01, 0), (0.1, d + 0.02, h), GOLD)
    body.box(
        (-w / 2 - 0.01, -d / 2 - 0.01, h - 0.08), (w + 0.02, d + 0.02, 0.08), GOLD_DARK
    )
    body.box((-0.07, d / 2, h - 0.2), (0.14, 0.03, 0.16), LOCK)
    lid = BoxMesh()
    # hinged along the back edge
    lid.box((-w / 2, 0, 0), (w, d, 0.2), GOLD)
    lid.box((-w / 2 + 0.05, 0.05, 0.2), (w - 0.1, d - 0.1, 0.08), GOLD_DARK)
    lid.box((-0.07, d, -0.02), (0.14, 0.03, 0.1), LOCK)
    return body, lid


class Chest:
    def __init__(self, parent, x, y):
        self.pos = Vec3(x + 0.5, y + 0.5, 0)
        self.hp = C.CHEST_HP
        self.coins = random.randint(*C.CHEST_COINS)
        self.node = parent.attachNewNode("chest")
        self.node.setPos(self.pos)
        self.node.setH(random.choice((0, 90, 180, 270)))
        body, lid = _chest_parts()
        body.node_path("chest-body").reparentTo(self.node)
        self.lid = lid.node_path("chest-lid")
        self.lid.reparentTo(self.node)
        self.lid.setPos(0, -SIZE[1] / 2, SIZE[2])
        self.shake = 0.0
        self.clock = random.uniform(0, 6)

    def hit_by(self, p):
        dx, dy = p.x - self.pos.x, p.y - self.pos.y
        return dx * dx + dy * dy < 0.45 * 0.45 and 0 <= p.z <= SIZE[2] + 0.3

    def hit(self, damage):
        """Returns True when it bursts open."""
        self.hp -= damage
        self.shake = 0.3
        return self.hp <= 0

    def update(self, dt):
        self.clock += dt
        self.shake = max(0.0, self.shake - dt)
        self.node.setR(15 * self.shake * math.sin(self.clock * 60))
        # the lid peeks open now and then, as if something inside wants out
        peek = max(0.0, math.sin(self.clock * 1.3)) ** 12
        self.lid.setP(25 * peek)

    def remove(self):
        self.node.removeNode()
