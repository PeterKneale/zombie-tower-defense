import math

from panda3d.core import Vec3

from . import config as C
from .rig import Rig
from .voxels import BoxMesh

IRON = (0.72, 0.73, 0.76, 1)
DARK_IRON = (0.45, 0.46, 0.5, 1)
RIVET = (0.35, 0.35, 0.38, 1)
VISOR = (0.4, 0.9, 1.0, 1)
CRACK = (0.1, 0.08, 0.08, 1)
RADIUS = 0.45
REACH = 0.9
PUNCH_TIME = 0.35
# a new set of cracks shows once this many kills are left
CRACK_AT = (7, 4, 2)


def golem_model(colour):
    r = Rig("golem")
    b = r.body
    b.box((-0.5, -0.3, 0.9), (1.0, 0.6, 0.9), IRON)
    b.box((-0.52, -0.32, 0.9), (1.04, 0.64, 0.16), colour)
    b.box((-0.18, 0.3, 1.3), (0.36, 0.03, 0.36), colour)
    b.box((-0.18, -0.33, 1.3), (0.36, 0.03, 0.36), colour)
    for x in (-0.38, 0.32):
        for z in (1.1, 1.6):
            b.box((x, 0.3, z), (0.06, 0.03, 0.06), RIVET)
    b.box((-0.25, -0.2, 1.8), (0.5, 0.48, 0.45), IRON)
    b.box((-0.2, 0.28, 1.98), (0.4, 0.02, 0.08), VISOR)
    b.box((-0.27, -0.22, 2.18), (0.54, 0.52, 0.12), colour)
    for side in (-1, 1):
        name = "l" if side < 0 else "r"
        r.limb(
            f"leg_{name}",
            (0.25 * side, 0, 0.9),
            [
                ((-0.17, -0.18, -0.9), (0.34, 0.36, 0.9), DARK_IRON),
                ((-0.19, -0.2, -0.9), (0.38, 0.42, 0.2), colour),
            ],
        )
        r.limb(
            f"arm_{name}",
            (0.68 * side, 0, 1.72),
            [
                ((-0.22, -0.22, -0.14), (0.44, 0.44, 0.34), colour),
                ((-0.15, -0.15, -0.85), (0.3, 0.3, 0.8), IRON),
                ((-0.2, -0.2, -1.15), (0.4, 0.4, 0.32), colour),
            ],
        )
    return r.finish()


def _zigzag(m, x, z, steps, face_y, lean=1):
    for i in range(steps):
        m.box(
            (x + lean * 0.05 * (i % 2), face_y, z - i * 0.08), (0.05, 0.02, 0.09), CRACK
        )


def crack_model(stage):
    """More cracks for each stage, on the chest, back and head."""
    m = BoxMesh()
    if stage == 0:
        _zigzag(m, -0.3, 1.7, 5, 0.305)
        _zigzag(m, 0.2, 1.65, 4, -0.325, -1)
    elif stage == 1:
        _zigzag(m, 0.25, 1.75, 7, 0.305, -1)
        _zigzag(m, -0.1, 2.15, 3, 0.285)
        _zigzag(m, -0.35, 1.7, 6, -0.325)
    else:
        _zigzag(m, -0.05, 1.3, 4, 0.305, -1)
        _zigzag(m, 0.05, 1.75, 6, -0.325)
        _zigzag(m, 0.12, 2.12, 3, 0.285, -1)
        m.box((-0.46, 0.29, 1.62), (0.14, 0.03, 0.14), CRACK)
    return m.node_path(f"cracks-{stage}")


class Golem:
    """A player's iron golem: guards its home cell, punches baddies and wears out with every kill."""

    def __init__(self, parent, x, y, owner):
        self.home = (x, y)
        self.owner = owner
        self.hp = C.GOLEM_KILLS
        self.rig = golem_model(C.PLAYER_COLORS[owner])
        self.node = self.rig.root
        self.node.reparentTo(parent)
        self.cracks = []
        for stage in range(len(CRACK_AT)):
            crack = crack_model(stage)
            crack.reparentTo(self.node)
            crack.hide()
            self.cracks.append(crack)
        self.cooldown = 0.0
        self.swing = 0.0
        self.phase = 0.0
        self.go_home()

    def go_home(self):
        self.pos = Vec3(self.home[0] + 0.5, self.home[1] + 0.5, 0)
        self.node.setPos(self.pos)
        self.node.setH(0)
        self.swing = 0.0
        self.rig.stand()

    def wear(self):
        """One kill's worth of wear; returns True once it's worn out."""
        self.hp -= 1
        for crack, at in zip(self.cracks, CRACK_AT):
            if self.hp <= at:
                crack.show()
        return self.hp <= 0

    @property
    def crack_stage(self):
        return sum(self.hp <= at for at in CRACK_AT)

    def update(self, dt, world, baddies):
        """Returns the baddie it punches this frame, if any."""
        self.cooldown = max(0.0, self.cooldown - dt)
        punched = None
        near = [
            b
            for b in baddies
            if b.alive and b.solid and (b.pos - self.pos).length() <= C.GOLEM_SIGHT
        ]
        if near:
            target = min(near, key=lambda b: (b.pos - self.pos).length())
            to = target.pos - self.pos
            to.z = 0
            gap = to.length() - RADIUS - target.radius
            self._face(to)
            if gap <= REACH:
                self.rig.stand()
                if self.cooldown == 0:
                    self.cooldown = C.GOLEM_PUNCH_EVERY
                    self.swing = PUNCH_TIME
                    punched = target
            else:
                self._walk(dt, world, to, gap)
        else:
            to = Vec3(self.home[0] + 0.5, self.home[1] + 0.5, 0) - self.pos
            if to.length() > 0.1:
                self._face(to)
                self._walk(dt, world, to, to.length())
            else:
                self.rig.stand()
        self._punch_pose(dt)
        self.node.setPos(self.pos)
        return punched

    def _walk(self, dt, world, to, dist):
        step = to / max(to.length(), 1e-4) * min(dist, C.GOLEM_SPEED * dt)
        before = Vec3(self.pos)
        for dx, dy in ((step.x, 0), (0, step.y)):
            nx, ny = self.pos.x + dx, self.pos.y + dy
            if all(
                world.height_at(nx + cx, ny + cy) == 0
                for cx in (-RADIUS, RADIUS)
                for cy in (-RADIUS, RADIUS)
            ):
                self.pos.x, self.pos.y = nx, ny
        walked = (self.pos - before).length()
        if walked > 1e-4:
            self.phase += walked * 2.5
            self.rig.walk(self.phase, legs=25, arms=15)
        else:
            self.rig.stand()

    def _punch_pose(self, dt):
        if self.swing <= 0:
            return
        self.swing = max(0.0, self.swing - dt)
        lift = 100 * math.sin(math.pi * (1 - self.swing / PUNCH_TIME))
        self.rig.limbs["arm_l"].setP(lift)
        self.rig.limbs["arm_r"].setP(lift)

    def _face(self, direction):
        self.node.setH(math.degrees(math.atan2(-direction.x, direction.y)))

    def remove(self):
        self.node.removeNode()
