from panda3d.core import CardMaker, TransparencyAttrib

from . import config as C
from .world import in_castle, is_border

SIZE = 0.46
GRASS = (0.3, 0.55, 0.25, 0.9)
PATH = (0.6, 0.5, 0.33, 0.9)
CASTLE = (0.75, 0.75, 0.78, 1)
FRAME = (0.08, 0.07, 0.06, 0.9)
DOT_COLOURS = {
    "goblin": (0.45, 1.0, 0.35, 1),
    "zombie": (0.4, 0.85, 0.8, 1),
    "boss": (1.0, 0.2, 0.15, 1),
    "catapult": (0.9, 0.5, 0.15, 1),
    "spider": (0.75, 0.35, 0.85, 1),
    "slime": (1.0, 0.45, 0.72, 1),
    "rider": (0.78, 0.4, 0.95, 1),
    "ghost": (0.9, 0.95, 1.0, 1),
    "troll": (0.6, 0.7, 0.5, 1),
    "piggy": (1.0, 0.6, 0.7, 1),
    "small slime": (1.0, 0.45, 0.72, 1),
}
GOLD = (1.0, 0.82, 0.2, 1)
CHEST = (1.0, 0.6, 0.1, 1)
ORB = (1.0, 1.0, 1.0, 1)
GOLEM = (0.85, 0.87, 0.92, 1)
SIDE_COLOUR = (0.95, 0.15, 0.1, 1)


def _card(parent, x0, x1, z0, z1, colour, name="card"):
    cm = CardMaker(name)
    cm.setFrame(x0, x1, z0, z1)
    node = parent.attachNewNode(cm.generate())
    node.setColor(colour)
    return node


class MiniMap:
    """One shared overhead map of the castle, walls, towers, players and baddies."""

    def __init__(self, parent, pos=(0, 0, -0.55)):
        self.root = parent.attachNewNode("minimap")
        self.root.setPos(*pos)
        self.root.setTransparency(TransparencyAttrib.MAlpha)
        h = SIZE / 2
        _card(self.root, -h - 0.015, h + 0.015, -h - 0.015, h + 0.015, FRAME)
        cell = SIZE / C.MAP_SIZE
        _card(self.root, -h, h, -h, h, PATH)
        _card(self.root, -h + cell, h - cell, -h + cell, h - cell, GRASS)
        x0, z0 = self._xy(C.CASTLE_MIN, C.CASTLE_MIN)
        x1, z1 = self._xy(C.CASTLE_MAX + 1, C.CASTLE_MAX + 1)
        _card(self.root, x0, x1, z0, z1, CASTLE)
        self.items_node = self.root.attachNewNode("items")
        self._items_seen = None
        self.dots = self.root.attachNewNode("dots")
        self._dot_pool = []
        self.players = []
        for colour in C.PLAYER_COLORS:
            marker = self.root.attachNewNode("player")
            _card(marker, -0.012, 0.012, -0.012, 0.012, colour)
            _card(marker, -0.004, 0.004, 0.0, 0.03, colour)
            self.players.append(marker)

    def show_sides(self, sides):
        """Red strips on the edges baddies come from this wave."""
        h, w = SIZE / 2, 0.02
        strips = {
            "north": (-h, h, h, h + w),
            "south": (-h, h, -h - w, -h),
            "east": (h, h + w, -h, h),
            "west": (-h - w, -h, -h, h),
        }
        for side in sides:
            _card(self.root, *strips[side], SIDE_COLOUR, "side")

    @staticmethod
    def _xy(x, y):
        return (x / C.MAP_SIZE - 0.5) * SIZE, (y / C.MAP_SIZE - 0.5) * SIZE

    def update(self, world, players, baddies):
        key = frozenset(
            (cell, item.kind, item.owner) for cell, item in world.items.items()
        )
        if key != self._items_seen:
            self._items_seen = key
            for child in self.items_node.getChildren():
                child.removeNode()
            cell = SIZE / C.MAP_SIZE
            for (x, y), kind, owner in key:
                if in_castle(x, y) or is_border(x, y):
                    continue
                px, pz = self._xy(x, y)
                colour = C.OWNER_COLORS[owner]
                if kind == "wall":
                    colour = tuple(c * 0.55 + 0.25 for c in colour[:3]) + (1,)
                inset = 0 if kind == "wall" else -cell * 0.25
                _card(
                    self.items_node,
                    px - inset,
                    px + cell + inset,
                    pz - inset,
                    pz + cell + inset,
                    colour,
                )

        for marker, p in zip(self.players, players):
            if p.alive:
                marker.show()
                marker.setPos(*self._at(p.pos))
                marker.setR(-p.yaw)
            else:
                marker.hide()

        dots = (
            [(p.pos, 0.009, GOLD) for p in world.piles]
            + [(c.pos, 0.014, CHEST) for c in world.chests]
            + [(o.pos, 0.011, ORB) for o in world.powerups]
            + [(g.pos, 0.013, GOLEM) for g in world.golems]
            + [
                (h.pos, 0.011, C.PLAYER_COLORS[h.owner])
                for h in world.horses
                if h.here and h.rider is None
            ]
        ) + [
            (
                b.pos,
                0.02
                if b.kind == "piggy"
                else 0.016
                if b.boss or b.kind in ("catapult", "rider")
                else 0.008,
                GOLD if b.coins else DOT_COLOURS[b.kind],
            )
            for b in baddies
        ]
        while len(self._dot_pool) < len(dots):
            self._dot_pool.append(_card(self.dots, -1, 1, -1, 1, (1, 1, 1, 1), "dot"))
        for dot, (pos, size, colour) in zip(self._dot_pool, dots):
            dot.show()
            dot.setPos(*self._at(pos))
            dot.setScale(size)
            dot.setColor(colour)
        for dot in self._dot_pool[len(dots) :]:
            dot.hide()

    def _at(self, pos):
        x, z = self._xy(pos.x, pos.y)
        return x, 0, z

    def destroy(self):
        self.root.removeNode()
