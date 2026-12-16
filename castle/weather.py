"""The Zombie King's storm: the sky darkens, lightning flashes and thunder rolls."""

import math
import random

from panda3d.core import Vec4

from . import config as C
from .scenery import HORIZON
from .voxels import BoxMesh

STORM_SKY = (0.42, 0.32, 0.55)
STORM_FOG = (0.28, 0.22, 0.36)
STORM_CLOUDS = (0.32, 0.3, 0.38)
STORM_AMBIENT = (0.3, 0.26, 0.42)
FLASH = (1.6, 1.6, 2.0)


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _lightning_bolt(rng):
    m = BoxMesh()
    angle = rng.uniform(0, math.tau)
    dist = rng.uniform(110, 170)
    x = C.MAP_SIZE / 2 + math.cos(angle) * dist
    y = C.MAP_SIZE / 2 + math.sin(angle) * dist
    z = 130.0
    while z > 0:
        step = rng.uniform(8, 16)
        nx, ny = x + rng.uniform(-6, 6), y + rng.uniform(-6, 6)
        for i in range(6):
            t = i / 6
            m.box(
                (x + (nx - x) * t - 0.9, y + (ny - y) * t - 0.9, z - step * t - 2.0),
                (1.8, 1.8, 2.8),
                (0.95, 0.9, 1.0, 1),
            )
        x, y, z = nx, ny, z - step
    node = m.node_path("lightning")
    node.setLightOff(1)
    node.setFogOff(1)
    node.setShaderOff(1)
    return node


class Storm:
    def __init__(self, game):
        self.game = game
        self.level = 0.0
        self.flash = 0.0
        self.strike_in = 2.0
        self.thunder_in = None
        self.bolt = None
        self.rng = random.Random()
        self.dirty = False
        self.sun_colour = game.sun.node().getColor()
        self.ambient_colour = game.ambient.node().getColor()

    def update(self, dt, active):
        target = 1.0 if active else 0.0
        self.level += max(-dt * 0.6, min(dt * 0.6, target - self.level))
        self._lightning(dt)
        s, f = self.level, self.flash
        if s <= 0 and f <= 0 and self.bolt is None:
            if self.dirty:
                self.clear()
            return
        self.dirty = True
        scenery = self.game.scenery
        sky = _mix(_mix((1, 1, 1), STORM_SKY, s), FLASH, f * 0.6)
        scenery.sky.setColorScale(*sky, 1)
        for sun in scenery.suns:
            sun.setAlphaScale(1 - s)
        clouds = _mix(_mix((1, 1, 1), STORM_CLOUDS, s), FLASH, f * 0.5)
        for cloud in scenery.clouds:
            cloud.setColorScale(*clouds, 1)
        dim = 1 - 0.6 * s
        sun = self.sun_colour
        self.game.sun.node().setColor(
            Vec4(sun[0] * dim, sun[1] * dim * 0.9, sun[2] * dim, 1)
        )
        amb = _mix(
            _mix(tuple(self.ambient_colour)[:3], STORM_AMBIENT, s), (1.3, 1.3, 1.5), f
        )
        self.game.ambient.node().setColor(Vec4(*amb, 1))
        fog = _mix(_mix(HORIZON, STORM_FOG, s), (0.8, 0.8, 0.95), f * 0.7)
        self.game.set_haze(fog)

    def _lightning(self, dt):
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 5)
        if self.bolt is not None and self.flash < 0.35:
            self.bolt.removeNode()
            self.bolt = None
        if self.thunder_in is not None:
            self.thunder_in -= dt
            if self.thunder_in <= 0:
                self.thunder_in = None
                self.game.sfx.play("boom", volume=0.8, rate=0.45, vary=0.15)
        if self.level < 0.6:
            return
        self.strike_in -= dt
        if self.strike_in > 0:
            return
        self.strike_in = self.rng.uniform(3.0, 7.0)
        self.flash = 1.0
        if self.bolt is not None:
            self.bolt.removeNode()
        self.bolt = _lightning_bolt(self.rng)
        self.bolt.reparentTo(self.game.render)
        self.thunder_in = self.rng.uniform(0.3, 0.9)

    def clear(self):
        self.level = 0.0
        self.flash = 0.0
        if self.bolt is not None:
            self.bolt.removeNode()
            self.bolt = None
        self.dirty = False
        self.thunder_in = None
        scenery = self.game.scenery
        scenery.sky.clearColorScale()
        for node in [*scenery.suns, *scenery.clouds]:
            node.clearColorScale()
        self.game.sun.node().setColor(self.sun_colour)
        self.game.ambient.node().setColor(self.ambient_colour)
        self.game.set_haze(HORIZON)
