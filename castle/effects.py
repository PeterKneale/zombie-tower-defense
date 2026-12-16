"""Particles, fire, shockwaves, butterflies, pollen and the screen vignette."""

import math
import random

from panda3d.core import (
    CardMaker,
    NodePath,
    PNMImage,
    SamplerState,
    Texture,
    TransparencyAttrib,
    Vec3,
)

from .scenery import SHADOW_MASK
from .voxels import box_model

FIRE = [
    (1.0, 0.95, 0.5, 1),
    (1.0, 0.6, 0.15, 1),
    (0.85, 0.2, 0.05, 0.8),
    (0.3, 0.3, 0.3, 0.0),
]


def _lerp_colour(stops, t):
    t = max(0.0, min(1.0, t)) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    f = t - i
    a, b = stops[i], stops[i + 1]
    return tuple(a[k] + (b[k] - a[k]) * f for k in range(4))


class Particle:
    __slots__ = (
        "age",
        "bounce",
        "colours",
        "gravity",
        "grow",
        "life",
        "node",
        "size",
        "spin",
        "vel",
    )


class Particles:
    """A pool of little glowing cubes: fire, dust, sparks and debris all come from here."""

    def __init__(self, render, limit=700):
        self.root = render.attachNewNode("particles")
        self.root.setLightOff(1)
        self.root.setShaderOff(1)
        self.root.setTransparency(TransparencyAttrib.MAlpha)
        self.root.hide(SHADOW_MASK)
        self.root.setDepthWrite(False)
        self.root.setBin("fixed", 0)
        self._proto = box_model((1, 1, 1), (1, 1, 1, 1))
        self._free = []
        self._live = []
        self.limit = limit

    def emit(
        self,
        pos,
        vel,
        life,
        colours,
        size=0.15,
        grow=1.0,
        gravity=0.0,
        spin=0.0,
        bounce=False,
    ):
        if len(self._live) >= self.limit:
            return
        if self._free:
            p = self._free.pop()
            p.node.show()
        else:
            p = Particle()
            p.node = self._proto.copyTo(self.root)
        p.node.setPos(pos)
        p.node.setHpr(random.uniform(0, 360), random.uniform(0, 360), 0)
        p.vel = Vec3(vel)
        p.life = life
        p.age = 0.0
        p.gravity = gravity
        p.size = size
        p.grow = grow
        p.colours = colours
        p.spin = spin
        p.bounce = bounce
        p.node.setScale(size)
        p.node.setColor(*colours[0])
        self._live.append(p)

    def burst(
        self,
        pos,
        count,
        speed,
        life,
        colours,
        size=0.12,
        gravity=0.0,
        up=0.5,
        grow=1.0,
        spin=0.0,
        bounce=False,
    ):
        for _ in range(count):
            d = Vec3(
                random.uniform(-1, 1),
                random.uniform(-1, 1),
                random.uniform(-0.2, 1) + up,
            )
            if d.length() > 1e-4:
                d.normalize()
            self.emit(
                pos,
                d * speed * random.uniform(0.5, 1.0),
                life * random.uniform(0.7, 1.2),
                colours,
                size * random.uniform(0.7, 1.3),
                grow,
                gravity,
                spin,
                bounce,
            )

    def update(self, dt):
        keep = []
        for p in self._live:
            p.age += dt
            t = p.age / p.life
            if t >= 1:
                p.node.hide()
                self._free.append(p)
                continue
            p.vel.z -= p.gravity * dt
            pos = p.node.getPos() + p.vel * dt
            if p.bounce and pos.z < 0.05:
                pos.z = 0.05
                p.vel = Vec3(p.vel.x * 0.6, p.vel.y * 0.6, -p.vel.z * 0.35)
            p.node.setPos(pos)
            if p.spin:
                p.node.setH(p.node.getH() + p.spin * dt)
                p.node.setP(p.node.getP() + p.spin * 0.7 * dt)
            p.node.setScale(p.size * (1 + (p.grow - 1) * t))
            p.node.setColor(*_lerp_colour(p.colours, t))
            keep.append(p)
        self._live = keep

    # ready-made effects

    def dust(self, pos):
        self.burst(
            pos + Vec3(0, 0, 0.05),
            3,
            0.6,
            0.6,
            [(0.75, 0.65, 0.5, 0.6), (0.75, 0.65, 0.5, 0.0)],
            0.12,
            up=0.3,
            grow=2.2,
        )

    def sparks(self, pos):
        self.burst(
            pos,
            7,
            4.0,
            0.35,
            [(1, 1, 0.7, 1), (1, 0.6, 0.1, 1), (0.6, 0.2, 0.05, 0)],
            0.05,
            gravity=12,
        )

    def debris(self, pos, colour):
        dark = tuple(c * 0.7 for c in colour[:3]) + (1,)
        for _ in range(16):
            self.emit(
                pos
                + Vec3(
                    random.uniform(-0.4, 0.4),
                    random.uniform(-0.4, 0.4),
                    random.uniform(0, 2),
                ),
                Vec3(
                    random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(2, 6)
                ),
                random.uniform(1.2, 1.8),
                [colour, dark, dark, (dark[0], dark[1], dark[2], 0)],
                random.uniform(0.15, 0.3),
                gravity=15,
                spin=random.uniform(-400, 400),
                bounce=True,
            )

    def flame(self, pos, strength=1.0):
        self.emit(
            pos + Vec3(random.uniform(-0.08, 0.08), random.uniform(-0.08, 0.08), 0),
            Vec3(
                random.uniform(-0.15, 0.15),
                random.uniform(-0.15, 0.15),
                random.uniform(0.8, 1.4) * strength,
            ),
            random.uniform(0.45, 0.8),
            FIRE,
            random.uniform(0.08, 0.14) * strength,
            grow=0.3,
        )

    def trail(self, pos, colour):
        self.emit(
            pos,
            Vec3(0, 0, 0),
            0.18,
            [(colour[0], colour[1], colour[2], 0.7), (1, 1, 1, 0)],
            0.05,
            grow=0.2,
        )


def _ring_texture():
    img = PNMImage(128, 128, 4)
    for y in range(128):
        for x in range(128):
            r = math.hypot(x - 63.5, y - 63.5) / 63.5
            a = max(0.0, 1 - abs(r - 0.85) / 0.15)
            img.setXelA(x, y, 1, 0.95, 0.8, a)
    tex = Texture("ring")
    tex.load(img)
    return tex


class Shockwaves:
    """Expanding rings on the ground, for the Zombie King's stomps."""

    def __init__(self, render):
        self.root = render.attachNewNode("shockwaves")
        self.root.setLightOff(1)
        self.root.setShaderOff(1)
        self.root.hide(SHADOW_MASK)
        self.tex = _ring_texture()
        self.rings = []

    def spawn(self, pos, size=6.0, life=0.6):
        cm = CardMaker("ring")
        cm.setFrame(-0.5, 0.5, -0.5, 0.5)
        node = self.root.attachNewNode(cm.generate())
        node.setP(-90)
        node.setPos(pos.x, pos.y, 0.08)
        node.setTexture(self.tex)
        node.setTransparency(TransparencyAttrib.MAlpha)
        node.setDepthWrite(False)
        node.setTwoSided(True)
        self.rings.append([node, 0.0, life, size])

    def update(self, dt):
        keep = []
        for ring in self.rings:
            node, age, life, size = ring
            age += dt
            if age >= life:
                node.removeNode()
                continue
            t = age / life
            node.setScale(0.5 + size * t)
            node.setAlphaScale(1 - t)
            ring[1] = age
            keep.append(ring)
        self.rings = keep


class Butterfly:
    def __init__(self, parent, rng, colour):
        self.root = parent.attachNewNode("butterfly")
        self.wings = []
        for side in (-1, 1):
            pivot = self.root.attachNewNode("wing")
            wing = box_model((0.18, 0.14, 0.01), colour, centred=False)
            wing.reparentTo(pivot)
            wing.setPos(0 if side > 0 else -0.18, -0.07, 0)
            self.wings.append((pivot, side))
        body = box_model((0.03, 0.14, 0.03), (0.15, 0.1, 0.1, 1))
        body.reparentTo(self.root)
        self.pos = Vec3(rng.uniform(2, 30), rng.uniform(2, 30), rng.uniform(1.5, 4))
        self.heading = rng.uniform(0, 360)
        self.turn = 0.0
        self.phase = rng.uniform(0, 10)
        self.rng = rng

    def update(self, dt):
        self.phase += dt
        self.turn += self.rng.uniform(-200, 200) * dt
        self.turn *= 0.97
        self.heading += self.turn * dt
        h = math.radians(self.heading)
        self.pos += Vec3(-math.sin(h), math.cos(h), 0) * 1.4 * dt
        self.pos.z = 2.2 + math.sin(self.phase * 1.3) * 1.2
        centre = Vec3(16, 16, self.pos.z)
        if (self.pos - centre).length() > 18:
            to = centre - self.pos
            self.heading = math.degrees(math.atan2(-to.x, to.y))
        self.root.setPos(self.pos)
        self.root.setH(self.heading)
        flap = 60 * math.sin(self.phase * 18)
        for pivot, side in self.wings:
            pivot.setR(flap * side)


class Ambience:
    """Butterflies over the meadow and pollen drifting in the sunlight."""

    def __init__(self, render):
        self.root = render.attachNewNode("ambience")
        self.root.setLightOff(1)
        self.root.hide(SHADOW_MASK)
        rng = random.Random(21)
        colours = [
            (1.0, 0.6, 0.1, 1),
            (0.3, 0.6, 1.0, 1),
            (1.0, 1.0, 0.95, 1),
            (0.95, 0.4, 0.8, 1),
        ]
        self.butterflies = [
            Butterfly(self.root, rng, colours[i % len(colours)]) for i in range(8)
        ]
        self.motes = []
        pollen = self.root.attachNewNode("pollen")
        pollen.setTransparency(TransparencyAttrib.MAlpha)
        for _ in range(90):
            node = box_model((0.05, 0.05, 0.05), (1, 0.95, 0.6, 0.7))
            node.reparentTo(pollen)
            base = Vec3(rng.uniform(-4, 36), rng.uniform(-4, 36), rng.uniform(0.5, 8))
            self.motes.append((node, base, rng.uniform(0, 10), rng.uniform(0.3, 0.8)))
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        for b in self.butterflies:
            b.update(dt)
        t = self.time
        for node, base, phase, speed in self.motes:
            node.setPos(
                base.x + math.sin(t * speed + phase) * 1.5,
                base.y + math.cos(t * speed * 0.8 + phase) * 1.5,
                base.z + math.sin(t * speed * 1.7 + phase * 2) * 0.6,
            )


def _vignette_texture():
    img = PNMImage(256, 256, 4)
    for y in range(256):
        for x in range(256):
            dx, dy = (x - 127.5) / 127.5, (y - 127.5) / 127.5
            r = math.sqrt(dx * dx * 0.8 + dy * dy)
            img.setXelA(x, y, 0.02, 0.01, 0.03, max(0.0, min(0.55, (r - 0.55) * 1.1)))
    tex = Texture("vignette")
    tex.load(img)
    tex.setWrapU(SamplerState.WM_clamp)
    tex.setWrapV(SamplerState.WM_clamp)
    return tex


class Vignette:
    """Darkened screen edges: one over the whole window, or one per half in split screen."""

    def __init__(self, render2d):
        tex = _vignette_texture()
        self.cards = {}
        for name, (x0, x1) in (("full", (-1, 1)), ("left", (-1, 0)), ("right", (0, 1))):
            cm = CardMaker(f"vignette-{name}")
            cm.setFrame(x0, x1, -1, 1)
            node = NodePath(cm.generate())
            node.reparentTo(render2d)
            node.setTexture(tex)
            node.setTransparency(TransparencyAttrib.MAlpha)
            node.setBin("background", 50)
            node.setDepthWrite(False)
            self.cards[name] = node
        self.set_split(False)

    def set_split(self, on):
        for name, card in self.cards.items():
            if (name == "full") != on:
                card.show()
            else:
                card.hide()
