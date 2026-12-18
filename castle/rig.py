import math

from panda3d.core import CardMaker, NodePath

from .voxels import BoxMesh


class Rig:
    """A blocky character: one body mesh plus limbs that pivot at the hips and shoulders."""

    def __init__(self, name):
        self.root = NodePath(name)
        self.body = BoxMesh()
        self.limbs = {}

    def limb(self, name, pivot, boxes):
        """boxes are (pos, size, colour) relative to the pivot."""
        m = BoxMesh()
        for pos, size, colour in boxes:
            m.box(pos, size, colour)
        node = m.node_path(name)
        node.reparentTo(self.root)
        node.setPos(*pivot)
        self.limbs[name] = node

    def finish(self):
        self.body.node_path("body").reparentTo(self.root)
        return self

    def walk(self, phase, legs=35.0, arms=30.0):
        swing = math.sin(phase)
        # limbs can be missing: the Zombie King loses them
        for name, angle in (
            ("leg_l", legs),
            ("leg_r", -legs),
            ("arm_l", -arms),
            ("arm_r", arms),
        ):
            if name in self.limbs and (arms or name.startswith("leg")):
                self.limbs[name].setP(angle * swing)

    def stand(self):
        for node in self.limbs.values():
            node.setP(0)


class HealthBar:
    """A small bar that floats over a character and always faces whoever is looking."""

    WIDTH = 0.8

    def __init__(self, parent, height):
        self.root = parent.attachNewNode("health")
        self.root.setZ(height + 0.35)
        self.root.setBillboardPointEye()
        self.root.setLightOff(1)
        self.root.setShaderOff(1)
        self.root.setFogOff(1)
        self.root.setBin("fixed", 5)
        self.root.setDepthTest(False)
        back = CardMaker("back")
        back.setFrame(-self.WIDTH / 2 - 0.03, self.WIDTH / 2 + 0.03, -0.07, 0.07)
        self.root.attachNewNode(back.generate()).setColor(0.1, 0.1, 0.1, 1)
        fill = CardMaker("fill")
        fill.setFrame(0, self.WIDTH, -0.045, 0.045)
        self.fill = self.root.attachNewNode(fill.generate())
        self.fill.setX(-self.WIDTH / 2)
        self.fill.setY(-0.01)

    def set(self, fraction):
        self.fill.setSx(max(0.001, fraction))
        self.fill.setColor(1 - fraction, 0.35 + 0.6 * fraction, 0.2, 1)
