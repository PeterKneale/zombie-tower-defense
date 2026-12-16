"""Everything outside the play area: island hills, forests, the lake, sky, sun and clouds."""

import math
import random

from panda3d.core import (
    BitMask32,
    CardMaker,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    TextureStage,
    TransparencyAttrib,
    Vec3,
)

from . import config as C
from .textures import make_plants, plant_uv
from .voxels import BoxMesh, VoxelMesher
from .world import in_castle, is_border

EXTENT = 40
CHUNK = 16
WATER_Z = -0.4
ZENITH = (0.22, 0.45, 0.88)
HORIZON = (0.72, 0.85, 0.98)
SUNSET = (1.0, 0.72, 0.45)
SHADOW_MASK = BitMask32.bit(5)


def _hash01(seed, ix, iy):
    return random.Random((seed * 73856093) ^ (ix * 19349663) ^ (iy * 83492791)).random()


def _noise(seed, x, y, scale):
    fx, fy = x / scale, y / scale
    ix, iy = math.floor(fx), math.floor(fy)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = _hash01(seed, ix, iy)
    b = _hash01(seed, ix + 1, iy)
    c = _hash01(seed, ix, iy + 1)
    d = _hash01(seed, ix + 1, iy + 1)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def _outside(x, y):
    """How many cells outside the play area (0 inside)."""
    dx = max(0, -x, x - (C.MAP_SIZE - 1))
    dy = max(0, -y, y - (C.MAP_SIZE - 1))
    return max(dx, dy)


def terrain_height(x, y):
    d = _outside(x, y)
    if d == 0:
        return 0
    rise = max(0.0, min(1.0, (d - 3) / 12))
    shore = max(0.0, min(1.0, (EXTENT - d) / 9))
    base = _noise(1, x, y, 13) * 0.7 + _noise(2, x, y, 5) * 0.3
    h = (base * 14 - 4) * rise
    return round(-3 + (h + 3) * shore)


class Scenery:
    def __init__(self, render, atlas, water_tex, sun_direction):
        self.root = render.attachNewNode("scenery")
        self.time = 0.0
        self._heights = {}
        lo, hi = -EXTENT, C.MAP_SIZE + EXTENT
        for x in range(lo - 1, hi + 1):
            for y in range(lo - 1, hi + 1):
                self._heights[(x, y)] = terrain_height(x, y)
        self._trees = {}
        self._plant_trees(lo, hi)
        self._build_terrain(lo, hi, atlas)
        self._build_plants(lo, hi)
        self.fires = []
        self._build_campfires(lo, hi)
        self._build_water(water_tex)
        self._build_sky(sun_direction)
        self._build_clouds()

    def _h(self, x, y):
        return self._heights.get((x, y), -3)

    def solid(self, x, y, z):
        return z < self._h(x, y) or (x, y, z) in self._trees

    def _plant_trees(self, lo, hi):
        rng = random.Random(5)
        for x in range(lo + 3, hi - 3):
            for y in range(lo + 3, hi - 3):
                h = self._h(x, y)
                if _outside(x, y) < 5 or h < 1 or h > 7 or rng.random() > 0.035:
                    continue
                if any(
                    (x + dx, y + dy, h + 1) in self._trees
                    for dx in range(-3, 4)
                    for dy in range(-3, 4)
                ):
                    continue
                trunk = rng.randint(3, 5)
                for z in range(h, h + trunk):
                    self._trees[(x, y, z)] = "log"
                top = h + trunk
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        for dz in range(-2, 2):
                            r = abs(dx) + abs(dy) + max(0, dz + 1)
                            if (
                                r <= 3
                                and (x + dx, y + dy, top + dz) not in self._trees
                                and rng.random() > 0.08
                            ):
                                self._trees[(x + dx, y + dy, top + dz)] = "leaves"

    def _top_block(self, x, y, h):
        if h >= 8:
            return "stone"
        if h <= 0 and any(
            self._h(x + dx, y + dy) < 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        ):
            return "sand"
        if h < 0:
            return "sand" if h == -1 else "gravel"
        return "grass"

    def _build_terrain(self, lo, hi, atlas):
        chunks = {}
        for x in range(lo, hi):
            for y in range(lo, hi):
                if _outside(x, y) == 0:
                    continue
                h = self._h(x, y)
                low = min(
                    self._h(x + dx, y + dy)
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                top = self._top_block(x, y, h)
                for z in range(min(low, h - 1), h):
                    if z == h - 1:
                        kind = top
                    elif z >= h - 3:
                        kind = "sand" if top == "sand" else "dirt"
                    else:
                        kind = "stone"
                    chunks.setdefault((x // CHUNK, y // CHUNK), []).append(
                        (x, y, z, kind)
                    )
        for (x, y, z), kind in self._trees.items():
            chunks.setdefault((x // CHUNK, y // CHUNK), []).append((x, y, z, kind))

        for key, blocks in chunks.items():
            mesher = VoxelMesher(self.solid)
            for x, y, z, kind in blocks:
                mesher.block(x, y, z, kind)
            node = mesher.node_path(f"terrain-{key[0]}-{key[1]}")
            node.reparentTo(self.root)
            node.setTexture(atlas)

    def _build_plants(self, lo, hi):
        rng = random.Random(8)
        vdata = GeomVertexData("plants", GeomVertexFormat.getV3n3c4t2(), Geom.UHStatic)
        vw, nw = GeomVertexWriter(vdata, "vertex"), GeomVertexWriter(vdata, "normal")
        cw, tw = GeomVertexWriter(vdata, "color"), GeomVertexWriter(vdata, "texcoord")
        tris = GeomTriangles(Geom.UHStatic)
        count = 0
        for x in range(lo, hi):
            for y in range(lo, hi):
                inside = _outside(x, y) == 0
                if inside and (is_border(x, y) or in_castle(x, y)):
                    continue
                h = self._h(x, y)
                if not inside and (
                    h < 1
                    or (x, y, h) in self._trees
                    or self._top_block(x, y, h) != "grass"
                ):
                    continue
                if rng.random() > (0.3 if inside else 0.18):
                    continue
                roll = rng.random()
                name = (
                    "tuft"
                    if roll < 0.7
                    else "poppy"
                    if roll < 0.8
                    else "dandelion"
                    if roll < 0.9
                    else "cornflower"
                )
                size = 0.85 if name == "tuft" else 0.65
                cx, cy = x + rng.uniform(0.25, 0.75), y + rng.uniform(0.25, 0.75)
                u0, v0, u1, v1 = plant_uv(name)
                shade = rng.uniform(0.85, 1.05)
                for dx, dy in ((0.707, 0.707), (0.707, -0.707)):
                    hx, hy = dx * size / 2, dy * size / 2
                    for (px, py, pz), (u, v) in zip(
                        (
                            (cx - hx, cy - hy, h),
                            (cx + hx, cy + hy, h),
                            (cx + hx, cy + hy, h + size),
                            (cx - hx, cy - hy, h + size),
                        ),
                        ((u0, v0), (u1, v0), (u1, v1), (u0, v1)),
                    ):
                        vw.addData3(px, py, pz)
                        nw.addData3(0, 0, 1)
                        cw.addData4(shade, shade, shade, 1)
                        tw.addData2(u, v)
                    tris.addVertices(count, count + 1, count + 2)
                    tris.addVertices(count, count + 2, count + 3)
                    count += 4
        geom = Geom(vdata)
        geom.addPrimitive(tris)
        node = GeomNode("plants")
        node.addGeom(geom)
        plants = self.root.attachNewNode(node)
        plants.setTexture(make_plants())
        plants.setTransparency(TransparencyAttrib.MBinary)
        plants.setTwoSided(True)
        plants.hide(SHADOW_MASK)

    def _build_campfires(self, lo, hi):
        rng = random.Random(4)
        m = BoxMesh()
        tries = 0
        while len(self.fires) < 4 and tries < 4000:
            tries += 1
            x, y = rng.randint(lo + 6, hi - 7), rng.randint(lo + 6, hi - 7)
            h = self._h(x, y)
            if _outside(x, y) < 6 or h < 1 or self._top_block(x, y, h) != "grass":
                continue
            if any(
                self._h(x + dx, y + dy) != h or (x + dx, y + dy, h) in self._trees
                for dx in (-1, 0, 1)
                for dy in (-1, 0, 1)
            ):
                continue
            cx, cy = x + 0.5, y + 0.5
            for k in range(8):
                a = math.tau * k / 8
                m.box(
                    (cx + math.cos(a) * 0.55 - 0.1, cy + math.sin(a) * 0.55 - 0.1, h),
                    (0.2, 0.2, 0.14),
                    (0.5, 0.5, 0.52, 1),
                )
            m.box((cx - 0.4, cy - 0.06, h), (0.8, 0.12, 0.12), (0.4, 0.26, 0.12, 1))
            m.box(
                (cx - 0.06, cy - 0.4, h + 0.1), (0.12, 0.8, 0.12), (0.36, 0.23, 0.1, 1)
            )
            self.fires.append(Vec3(cx, cy, h + 0.2))
        self.root.attachNewNode(m.node_path("campfires").node())

    def _build_water(self, water_tex):
        cm = CardMaker("lake")
        size = 400
        centre = C.MAP_SIZE / 2
        cm.setFrame(centre - size, centre + size, centre - size, centre + size)
        cm.setUvRange((0, 0), (size * 2, size * 2))
        self.water = self.root.attachNewNode(cm.generate())
        self.water.setP(-90)
        self.water.setZ(WATER_Z)
        self.water.setTexture(water_tex)
        self.water.setTransparency(TransparencyAttrib.MAlpha)
        self.water.setColorScale(1, 1, 1, 0.82)
        self.water.hide(SHADOW_MASK)

    def _build_sky(self, sun_direction):
        vdata = GeomVertexData("sky", GeomVertexFormat.getV3c4(), Geom.UHStatic)
        vw = GeomVertexWriter(vdata, "vertex")
        cw = GeomVertexWriter(vdata, "color")
        tris = GeomTriangles(Geom.UHStatic)
        rings, segments, radius = 14, 32, 600
        sun_flat = Vec3(-sun_direction.x, -sun_direction.y, 0)
        sun_flat.normalize()
        for r in range(rings + 1):
            lat = math.radians(-20 + 110 * r / rings)
            t = max(0.0, math.sin(lat)) ** 0.6
            for s in range(segments + 1):
                lon = math.tau * s / segments
                towards_sun = max(
                    0.0, math.cos(lon) * sun_flat.x + math.sin(lon) * sun_flat.y
                )
                glow = towards_sun**3 * (1 - t) ** 2
                colour = [h + (z - h) * t for h, z in zip(HORIZON, ZENITH)]
                colour = [c + (w - c) * glow for c, w in zip(colour, SUNSET)]
                vw.addData3(
                    radius * math.cos(lat) * math.cos(lon),
                    radius * math.cos(lat) * math.sin(lon),
                    radius * math.sin(lat),
                )
                cw.addData4(*colour, 1)
        for r in range(rings):
            for s in range(segments):
                a = r * (segments + 1) + s
                b = a + segments + 1
                tris.addVertices(a, b, a + 1)
                tris.addVertices(a + 1, b, b + 1)
        geom = Geom(vdata)
        geom.addPrimitive(tris)
        node = GeomNode("sky")
        node.addGeom(geom)
        sky = self.root.attachNewNode(node)
        sky.setPos(C.MAP_SIZE / 2, C.MAP_SIZE / 2, 0)
        self._unlit_background(sky, 0)
        self.sky = sky
        self.suns = []

        sun = BoxMesh()
        sun.box((-14, -14, -14), (28, 28, 28), (1.0, 0.97, 0.8, 1))
        glow = BoxMesh()
        glow.box((-24, -24, -24), (48, 48, 48), (1.0, 0.95, 0.75, 0.25))
        to_sun = -sun_direction
        to_sun.normalize()
        for model, sort in ((glow, 1), (sun, 2)):
            node = model.node_path("sun")
            node.reparentTo(self.root)
            node.setPos(
                C.MAP_SIZE / 2 + to_sun.x * 520,
                C.MAP_SIZE / 2 + to_sun.y * 520,
                to_sun.z * 520,
            )
            node.lookAt(C.MAP_SIZE / 2, C.MAP_SIZE / 2, 0)
            node.setTransparency(TransparencyAttrib.MAlpha)
            self._unlit_background(node, sort)
            self.suns.append(node)

    @staticmethod
    def _unlit_background(node, sort):
        node.setTwoSided(True)
        node.setLightOff(1)
        node.setFogOff(1)
        node.setShaderOff(1)
        node.setBin("background", sort)
        node.setDepthWrite(False)
        node.hide(SHADOW_MASK)

    def _build_clouds(self):
        rng = random.Random(11)
        self.clouds = []
        for _ in range(18):
            m = BoxMesh()
            for _ in range(rng.randint(2, 4)):
                w, d = rng.uniform(5, 14), rng.uniform(4, 9)
                m.box(
                    (rng.uniform(-6, 6), rng.uniform(-4, 4), rng.uniform(0, 1.2)),
                    (w, d, rng.uniform(1.2, 2.2)),
                    (1, 1, 1, 0.93),
                )
            node = m.node_path("cloud")
            node.reparentTo(self.root)
            node.setPos(
                rng.uniform(-160, 190), rng.uniform(-160, 190), rng.uniform(40, 55)
            )
            node.setTransparency(TransparencyAttrib.MAlpha)
            node.setLightOff(1)
            node.setFogOff(1)
            node.setShaderOff(1)
            node.hide(SHADOW_MASK)
            self.clouds.append(node)

    def update(self, dt):
        self.time += dt
        self.water.setTexOffset(
            TextureStage.getDefault(), self.time * 0.04, self.time * 0.025
        )
        for cloud in self.clouds:
            x = cloud.getX() + dt * 1.5
            cloud.setX(x if x < 200 else -170)
