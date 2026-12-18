import heapq
import math
from dataclasses import dataclass

from panda3d.core import NodePath, TextNode, Vec3

from . import config as C
from .voxels import BoxMesh, VoxelMesher

CHUNK = 8
TURRET_HEIGHT = 6
DOOR = (0.3, 0.2, 0.1, 1)
WINDOW = (0.08, 0.06, 0.1, 1)
ROOF = (0.72, 0.18, 0.14, 1)
POLE = (0.4, 0.3, 0.2, 1)
FLAG = (1.0, 0.85, 0.2, 1)
TOWER_TOP = (0.5, 0.5, 0.56, 1)
EMBER = (1.0, 0.45, 0.1, 1)
BRAZIER = (0.2, 0.18, 0.16, 1)
CROSSBOW = (0.45, 0.3, 0.15, 1)
BADDIE_TOP = (0.2, 0.3, 0.15, 1)
COIN = (1.0, 0.8, 0.2, 1)
COIN_EDGE = (0.8, 0.55, 0.1, 1)


@dataclass
class Item:
    kind: str
    owner: int
    hp: float
    coins: int = 0


@dataclass
class Pile:
    pos: Vec3
    coins: int
    node: NodePath


STACKS = [(0, 0, 4), (0.25, 0.05, 3), (-0.1, 0.25, 2), (0.15, -0.24, 3)]


def coin_stack_model(stacks=1):
    m = BoxMesh()
    for ox, oy, height in STACKS[:stacks]:
        for i in range(height):
            j = 0.02 * (i % 3 - 1)
            m.box(
                (ox - 0.12 + j, oy - 0.12 - j, i * 0.07),
                (0.24, 0.24, 0.06),
                COIN if i % 2 else COIN_EDGE,
            )
    return m.node_path("coins")


def in_castle(x, y):
    return C.CASTLE_MIN <= x <= C.CASTLE_MAX and C.CASTLE_MIN <= y <= C.CASTLE_MAX


def in_map(x, y):
    return 0 <= x < C.MAP_SIZE and 0 <= y < C.MAP_SIZE


def is_border(x, y):
    return x in (0, C.MAP_SIZE - 1) or y in (0, C.MAP_SIZE - 1)


def castle_height(x, y):
    xe = x in (C.CASTLE_MIN, C.CASTLE_MAX)
    ye = y in (C.CASTLE_MIN, C.CASTLE_MAX)
    if xe and ye:
        return TURRET_HEIGHT
    battlement = (xe or ye) and (x + y) % 2 == 0
    return C.CASTLE_HEIGHT + (1 if battlement else 0)


class World:
    """The shared block map: ground, castle and the walls and towers players build."""

    def __init__(self, parent, atlas):
        self.root = parent.attachNewNode("world")
        self.atlas = atlas
        self.items = {}
        self.piles = []
        self.chests = []  # only during a fight
        self.powerups = []  # only during a fight
        self.golems = []
        self.horses = []
        self.blocks = {}
        self.tints = {}
        self._chunks = {}
        self._decor = {}
        self.flags = []
        self.fires = []
        self.tower_fires = {}  # cell -> flame position on a fire tower
        self.time = 0.0
        self.flow = {}
        for x in range(C.MAP_SIZE):
            for y in range(C.MAP_SIZE):
                self.blocks[(x, y, -1)] = "path" if is_border(x, y) else "grass"
                if (x + y) % 2:
                    self.tints[(x, y, -1)] = (0.9, 0.93, 0.9)
        for x in range(C.CASTLE_MIN, C.CASTLE_MAX + 1):
            for y in range(C.CASTLE_MIN, C.CASTLE_MAX + 1):
                for z in range(castle_height(x, y)):
                    self.blocks[(x, y, z)] = "castle"
        self._castle_decor()
        for cx in range(0, C.MAP_SIZE, CHUNK):
            for cy in range(0, C.MAP_SIZE, CHUNK):
                self._build_chunk(cx // CHUNK, cy // CHUNK)
        self.recompute_flow()

    def destroy(self):
        self.root.removeNode()

    def solid(self, x, y, z):
        if (x, y, z) in self.blocks:
            return True
        return z < -1 or (z < 0 and not in_map(x, y))

    def height(self, x, y):
        if not in_map(x, y):
            return 100
        if in_castle(x, y):
            return castle_height(x, y)
        item = self.items.get((x, y))
        return C.ITEMS[item.kind]["height"] if item else 0

    def height_at(self, fx, fy):
        return self.height(int(fx // 1), int(fy // 1))

    def can_build(self, x, y):
        return (
            in_map(x, y)
            and not is_border(x, y)
            and not in_castle(x, y)
            and (x, y) not in self.items
            and not any(g.home == (x, y) for g in self.golems + self.horses)
        )

    def place(self, x, y, kind, owner):
        self.items[(x, y)] = Item(kind, owner, C.ITEMS[kind]["hp"])
        block = "cobble" if kind == "wall" else "tower"
        for z in range(C.ITEMS[kind]["height"]):
            self.blocks[(x, y, z)] = block
        self._decor[(x, y)] = self._item_decor(x, y, kind, owner)
        self._refresh_around(x, y)
        self.recompute_flow()

    def remove(self, x, y):
        item = self.items.pop((x, y), None)
        if item:
            for z in range(C.ITEMS[item.kind]["height"]):
                self.blocks.pop((x, y, z), None)
            self._decor.pop((x, y)).removeNode()
            self.tower_fires.pop((x, y), None)
            self._refresh_around(x, y)
        self.recompute_flow()
        return item

    def drop_coins(self, pos, coins):
        x = max(1.3, min(C.MAP_SIZE - 1.3, pos.x))
        y = max(1.3, min(C.MAP_SIZE - 1.3, pos.y))
        at = Vec3(x, y, self.height_at(x, y))
        for pile in self.piles:
            if (pile.pos - at).length() < C.PICKUP_RADIUS:
                coins += self.take_pile(pile)
                at = pile.pos
                break
        node = self.root.attachNewNode("pile")
        node.setPos(at)
        coin_stack_model(min(4, 1 + coins // 30)).reparentTo(node)
        label = TextNode("pile-label")
        label.setText(str(coins))
        label.setAlign(TextNode.ACenter)
        label.setTextColor(COIN)
        label.setShadow(0.06, 0.06)
        label.setShadowColor(0, 0, 0, 1)
        text = node.attachNewNode(label)
        text.setZ(0.7)
        text.setScale(0.45)
        text.setBillboardPointEye()
        text.setLightOff(1)
        self.piles.append(Pile(at, coins, node))

    def take_pile(self, pile):
        self.piles.remove(pile)
        pile.node.removeNode()
        return pile.coins

    def damage(self, x, y, amount):
        """Returns True if the block column was destroyed."""
        item = self.items.get((x, y))
        if not item:
            return False
        item.hp -= amount
        if item.hp <= 0:
            self.remove(x, y)
            return True
        return False

    def recompute_flow(self):
        """Dijkstra from the castle: flow[cell] is how far a goblin on that cell is from the castle."""
        dist = {}
        heap = []
        for x in range(C.CASTLE_MIN, C.CASTLE_MAX + 1):
            for y in range(C.CASTLE_MIN, C.CASTLE_MAX + 1):
                dist[(x, y)] = 0
                heapq.heappush(heap, (0, x, y))
        while heap:
            d, x, y = heapq.heappop(heap)
            if d > dist[(x, y)]:
                continue
            enter_cost = 1 + self._smash_cost(x, y)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if not in_map(nx, ny) or in_castle(nx, ny):
                    continue
                nd = d + enter_cost
                if nd < dist.get((nx, ny), 1e9):
                    dist[(nx, ny)] = nd
                    heapq.heappush(heap, (nd, nx, ny))
        self.flow = dist

    def next_step(self, x, y):
        best, best_d = None, self.flow.get((x, y), 1e9) + 1e-6
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not in_map(nx, ny):
                continue
            nd = (
                0
                if in_castle(nx, ny)
                else self.flow.get((nx, ny), 1e9) + 1 + self._smash_cost(nx, ny)
            )
            if nd < best_d:
                best, best_d = (nx, ny), nd
        return best

    def _smash_cost(self, x, y):
        item = self.items.get((x, y))
        return C.ITEMS[item.kind]["smash_cost"] if item else 0

    def _refresh_around(self, x, y):
        keys = {
            ((x + dx) // CHUNK, (y + dy) // CHUNK)
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
        }
        for key in keys:
            if key in self._chunks:
                self._build_chunk(*key)

    def _build_chunk(self, cx, cy):
        old = self._chunks.pop((cx, cy), None)
        if old:
            old.removeNode()
        mesher = VoxelMesher(self.solid)
        x0, y0 = cx * CHUNK, cy * CHUNK
        for (x, y, z), kind in self.blocks.items():
            if x0 <= x < x0 + CHUNK and y0 <= y < y0 + CHUNK:
                mesher.block(x, y, z, kind, self.tints.get((x, y, z), (1, 1, 1)))
        node = mesher.node_path(f"chunk-{cx}-{cy}")
        node.reparentTo(self.root)
        node.setTexture(self.atlas)
        self._chunks[(cx, cy)] = node

    def _castle_decor(self):
        lo, hi = C.CASTLE_MIN, C.CASTLE_MAX + 1
        m = BoxMesh()
        roof_layers = (
            (1.3, 0.0, 0.35),
            (1.0, 0.35, 0.3),
            (0.7, 0.65, 0.3),
            (0.4, 0.95, 0.3),
            (0.12, 1.25, 0.5),
        )
        for x, y in ((lo, lo), (lo, hi - 1), (hi - 1, lo), (hi - 1, hi - 1)):
            for size, dz, height in roof_layers:
                m.box(
                    (x + 0.5 - size / 2, y + 0.5 - size / 2, TURRET_HEIGHT + dz),
                    (size, size, height),
                    ROOF,
                )
            wx = x - 0.03 if x == lo else x + 0.99
            wy = y - 0.03 if y == lo else y + 0.99
            m.box((wx, y + 0.35, 4.2), (0.04, 0.3, 0.6), WINDOW)
            m.box((x + 0.35, wy, 4.2), (0.3, 0.04, 0.6), WINDOW)
        mid = (lo + hi) / 2
        m.box((mid - 0.9, lo - 0.06, 0), (1.8, 0.08, 2.2), DOOR)
        m.box((mid - 0.6, lo - 0.07, 2.2), (1.2, 0.08, 0.3), DOOR)
        m.box((mid - 0.05, lo - 0.1, 0), (0.1, 0.06, 2.2), (0.2, 0.14, 0.07, 1))
        for side in range(2):
            for k in range(2):
                y = lo + 1.2 + k * 1.6
                if side == 0:
                    m.box(
                        (lo - 0.06, y - 0.3, 1.2), (0.05, 0.6, 2.0), C.PLAYER_COLORS[0]
                    )
                else:
                    m.box(
                        (hi + 0.01, y - 0.3, 1.2), (0.05, 0.6, 2.0), C.PLAYER_COLORS[1]
                    )
        for y in (lo + 0.5, hi - 1.5):
            m.box((lo - 0.04, y + 0.35, 2.6), (0.04, 0.3, 0.6), WINDOW)
            m.box((hi, y + 0.35, 2.6), (0.04, 0.3, 0.6), WINDOW)
        m.box((mid - 0.05, mid - 0.05, C.CASTLE_HEIGHT), (0.1, 0.1, 3), POLE)
        for tx, ty in (
            (mid - 1.3, lo - 0.18),
            (mid + 1.3, lo - 0.18),
            (lo - 0.18, mid),
            (hi + 0.18, mid),
        ):
            m.box((tx - 0.05, ty - 0.05, 2.0), (0.1, 0.1, 0.7), POLE)
            m.box((tx - 0.09, ty - 0.09, 2.6), (0.18, 0.18, 0.12), (0.2, 0.18, 0.16, 1))
            self.fires.append(Vec3(tx, ty, 2.75))
        decor = m.node_path("castle-decor")
        decor.reparentTo(self.root)
        self._flag(decor, mid, mid, C.CASTLE_HEIGHT + 2.9, 1.2, 0.7, FLAG)

    def _item_decor(self, x, y, kind, owner):
        colour = C.OWNER_COLORS[owner]
        h = C.ITEMS[kind]["height"]
        m = BoxMesh()
        if kind == "wall":
            m.box((x - 0.02, y - 0.02, h - 0.35), (1.04, 1.04, 0.16), colour)
            m.box((x + 0.05, y + 0.05, h), (0.3, 0.3, 0.3), (0.55, 0.55, 0.57, 1))
            m.box((x + 0.65, y + 0.65, h), (0.3, 0.3, 0.3), (0.55, 0.55, 0.57, 1))
        else:
            baddie = owner == C.BADDIE
            m.box((x - 0.02, y - 0.02, 1.4), (1.04, 1.04, 0.2), colour)
            if baddie:
                m.box((x - 0.02, y - 0.02, h - 0.6), (1.04, 1.04, 0.2), colour)
                for ex in (0.25, 0.6):
                    m.box(
                        (x + ex, y - 0.04, h - 1.1),
                        (0.15, 0.04, 0.15),
                        (1, 0.15, 0.1, 1),
                    )
            for cx, cy in ((0, 0), (0.7, 0), (0, 0.7), (0.7, 0.7)):
                m.box(
                    (x + cx, y + cy, h),
                    (0.3, 0.3, 0.4),
                    BADDIE_TOP if baddie else TOWER_TOP,
                )
            m.box((x + 0.46, y + 0.46, h), (0.08, 0.08, 1.8), POLE)
            if kind == "fire tower":
                m.box((x - 0.02, y - 0.02, h - 0.6), (1.04, 1.04, 0.2), EMBER)
                m.box((x + 0.25, y + 0.25, h + 0.3), (0.5, 0.5, 0.15), BRAZIER)
                m.box((x + 0.3, y + 0.3, h + 0.42), (0.4, 0.4, 0.05), EMBER)
                self.tower_fires[(x, y)] = Vec3(x + 0.5, y + 0.5, h + 0.5)
            else:
                m.box((x + 0.2, y + 0.42, h + 0.25), (0.6, 0.16, 0.1), CROSSBOW)
                m.box((x + 0.44, y + 0.2, h + 0.25), (0.12, 0.6, 0.1), CROSSBOW)
        node = m.node_path(f"{kind}-decor-{x}-{y}")
        node.reparentTo(self.root)
        if kind != "wall":
            self._flag(node, x + 0.5, y + 0.5, h + 1.7, 0.6, 0.45, colour)
        return node

    def _flag(self, parent, x, y, top, length, height, colour):
        m = BoxMesh()
        m.box((0.04, -0.02, -height), (length, 0.04, height), colour)
        flag = m.node_path("flag")
        flag.reparentTo(parent)
        flag.setPos(x, y, top)
        self.flags.append((flag, len(self.flags) * 1.7))

    def update(self, dt):
        self.time += dt
        live = []
        for flag, phase in self.flags:
            if flag.isEmpty():
                continue
            t = self.time * 3 + phase
            flag.setH(18 * math.sin(t) + 8 * math.sin(t * 2.3))
            flag.setSx(1 + 0.06 * math.sin(t * 3.1))
            live.append((flag, phase))
        self.flags = live
        for pile in self.piles:
            pile.node.find("coins").setH(self.time * 60)
