import random

from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    NodePath,
)

_FACES = [
    ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
    ((-1, 0, 0), [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)]),
    ((0, 1, 0), [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)]),
    ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
    ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
    ((0, 0, -1), [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)]),
]


class BoxMesh:
    """Collects coloured boxes into a single mesh."""

    def __init__(self):
        self.vdata = GeomVertexData(
            "boxes", GeomVertexFormat.getV3n3c4(), Geom.UHStatic
        )
        self._v = GeomVertexWriter(self.vdata, "vertex")
        self._n = GeomVertexWriter(self.vdata, "normal")
        self._c = GeomVertexWriter(self.vdata, "color")
        self._tris = GeomTriangles(Geom.UHStatic)
        self._count = 0

    def box(self, pos, size, color):
        px, py, pz = pos
        sx, sy, sz = size
        for normal, corners in _FACES:
            for cx, cy, cz in corners:
                self._v.addData3(px + cx * sx, py + cy * sy, pz + cz * sz)
                self._n.addData3(*normal)
                self._c.addData4(*color)
            i = self._count
            self._tris.addVertices(i, i + 1, i + 2)
            self._tris.addVertices(i, i + 2, i + 3)
            self._count += 4

    def block(self, x, y, z, color, jitter=0.06):
        """A 1x1x1 voxel with a slight random shade so blocks read as separate."""
        rng = random.Random(x * 7919 + y * 104729 + z * 1299709)
        d = rng.uniform(-jitter, jitter)
        shaded = (
            _clamp(color[0] + d),
            _clamp(color[1] + d),
            _clamp(color[2] + d),
            color[3],
        )
        self.box((x, y, z), (1, 1, 1), shaded)

    def node_path(self, name="boxes"):
        geom = Geom(self.vdata)
        geom.addPrimitive(self._tris)
        node = GeomNode(name)
        node.addGeom(geom)
        return NodePath(node)


def box_model(size, color, centred=True):
    mesh = BoxMesh()
    sx, sy, sz = size
    origin = (-sx / 2, -sy / 2, -sz / 2) if centred else (0, 0, 0)
    mesh.box(origin, size, color)
    return mesh.node_path()


def _clamp(v):
    return max(0.0, min(1.0, v))


# block type -> atlas tile for (top, sides, bottom)
BLOCK_TILES = {
    "grass": ("grass_top", "grass_side", "dirt"),
    "dirt": ("dirt", "dirt", "dirt"),
    "path": ("path", "dirt", "dirt"),
    "stone": ("stone", "stone", "stone"),
    "castle": ("stone", "castle", "stone"),
    "tower": ("stone", "tower", "stone"),
    "cobble": ("cobble", "cobble", "cobble"),
    "log": ("log_top", "log_side", "log_top"),
    "leaves": ("leaves", "leaves", "leaves"),
    "planks": ("planks", "planks", "planks"),
    "roof": ("roof", "roof", "roof"),
    "sand": ("sand", "sand", "sand"),
    "gravel": ("gravel", "gravel", "gravel"),
}
AO_SHADE = (0.45, 0.65, 0.83, 1.0)


class VoxelMesher:
    """Textured unit blocks: hidden faces skipped, corners darkened where blocks meet (ambient occlusion)."""

    def __init__(self, solid):
        from .textures import tile_uv

        self._uv = {
            name: tuple(tile_uv(t) for t in tiles)
            for name, tiles in BLOCK_TILES.items()
        }
        self.solid = solid
        self.vdata = GeomVertexData(
            "voxels", GeomVertexFormat.getV3n3c4t2(), Geom.UHStatic
        )
        self._v = GeomVertexWriter(self.vdata, "vertex")
        self._n = GeomVertexWriter(self.vdata, "normal")
        self._c = GeomVertexWriter(self.vdata, "color")
        self._t = GeomVertexWriter(self.vdata, "texcoord")
        self._tris = GeomTriangles(Geom.UHStatic)
        self._count = 0

    def block(self, x, y, z, kind, tint=(1, 1, 1)):
        solid = self.solid
        top, side, bottom = self._uv[kind]
        for normal, corners in _FACES:
            nx, ny, nz = normal
            if solid(x + nx, y + ny, z + nz):
                continue
            u0, v0, u1, v1 = top if nz > 0 else bottom if nz < 0 else side
            axes = [a for a in range(3) if normal[a] == 0]
            shades = []
            for c in corners:
                p = [x + nx, y + ny, z + nz]
                s1 = list(p)
                s2 = list(p)
                s1[axes[0]] += 1 if c[axes[0]] else -1
                s2[axes[1]] += 1 if c[axes[1]] else -1
                corner = list(s1)
                corner[axes[1]] = s2[axes[1]]
                a, b = solid(*s1), solid(*s2)
                level = 0 if a and b else 3 - (a + b + solid(*corner))
                shades.append(AO_SHADE[level])
            for (cx, cy, cz), shade, (tu, tv) in zip(
                corners, shades, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
            ):
                self._v.addData3(x + cx, y + cy, z + cz)
                self._n.addData3(nx, ny, nz)
                self._c.addData4(shade * tint[0], shade * tint[1], shade * tint[2], 1)
                self._t.addData2(tu, tv)
            i = self._count
            # split the quad along the brighter diagonal so the shading doesn't streak
            if shades[0] + shades[2] < shades[1] + shades[3]:
                self._tris.addVertices(i + 1, i + 2, i + 3)
                self._tris.addVertices(i + 1, i + 3, i)
            else:
                self._tris.addVertices(i, i + 1, i + 2)
                self._tris.addVertices(i, i + 2, i + 3)
            self._count += 4

    def node_path(self, name="voxels"):
        node = GeomNode(name)
        if self._count:
            geom = Geom(self.vdata)
            geom.addPrimitive(self._tris)
            node.addGeom(geom)
        return NodePath(node)
