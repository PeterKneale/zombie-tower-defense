from direct.gui.DirectGui import DirectFrame, DirectWaitBar
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import CardMaker, TransparencyAttrib

from . import config as C

HEART_PIXELS = [
    ".XX.XX.",
    "XXXXXXX",
    "XXXXXXX",
    ".XXXXX.",
    "..XXX..",
    "...X...",
]
FULL = (0.95, 0.15, 0.2, 1)
GOLD_TEXT = (1, 0.85, 0.25, 1)
EMPTY = (0.25, 0.2, 0.22, 0.8)


def pixel_heart(parent, size):
    """A pixel-art heart made of little squares, centred on its node."""
    root = parent.attachNewNode("heart")
    rows, cols = len(HEART_PIXELS), len(HEART_PIXELS[0])
    for r, row in enumerate(HEART_PIXELS):
        for c, ch in enumerate(row):
            if ch == "X":
                cm = CardMaker("px")
                x = (c - cols / 2) * size
                z = (rows / 2 - r - 1) * size
                cm.setFrame(x, x + size, z, z + size)
                root.attachNewNode(cm.generate())
    root.setTransparency(TransparencyAttrib.MAlpha)
    return root


class PlayerHud:
    """Hearts, a red flash when hurt and a knocked-out countdown, on one player's half of the screen."""

    def __init__(self, index, game, anchor):
        self.root = anchor.attachNewNode("hud")
        self.hearts = []
        gap = 0.065
        for i in range(C.PLAYER_HEARTS):
            heart = pixel_heart(self.root, 0.008)
            heart.setPos((i - (C.PLAYER_HEARTS - 1) / 2) * gap, 0, 0.71)
            self.hearts.append(heart)
        # render2d spans -1..1 whatever the window shape, so these always cover exactly one half
        x0, x1 = (-1, 0) if index == 0 else (0, 1)
        self.overlays = game.render2d.attachNewNode("overlays")
        self.flash = DirectFrame(
            parent=self.overlays, frameColor=(1, 0, 0, 0), frameSize=(x0, x1, -1, 1)
        )
        self.flash.setTransparency(TransparencyAttrib.MAlpha)
        self.knocked = OnscreenText(
            "",
            parent=self.root,
            pos=(0, 0.1),
            scale=0.08,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 1),
            mayChange=True,
        )
        self.grey = DirectFrame(
            parent=self.overlays,
            frameColor=(0.1, 0.1, 0.12, 0.6),
            frameSize=(x0, x1, -1, 1),
        )
        self.grey.hide()

    def update(self, player):
        for i, heart in enumerate(self.hearts):
            heart.setColor(FULL if i < player.hearts else EMPTY)
        self.flash["frameColor"] = (1, 0, 0, min(0.45, player.hurt_flash))
        if player.knocked > 0:
            self.grey.show()
            self.knocked.setText(f"Knocked out!\nBack in {int(player.knocked) + 1}")
        else:
            self.grey.hide()
            self.knocked.setText("")

    def destroy(self):
        self.flash.destroy()
        self.grey.destroy()
        self.knocked.destroy()
        self.overlays.removeNode()
        self.root.removeNode()


class BossBar:
    def __init__(self, game):
        self.bar = DirectWaitBar(
            parent=game.aspect2d,
            range=1,
            value=1,
            pos=(0, 0, 0.6),
            scale=(0.6, 1, 0.6),
            barColor=(0.75, 0.1, 0.15, 1),
            frameColor=(0.1, 0.1, 0.1, 0.85),
        )
        self.label = OnscreenText(
            "",
            parent=game.aspect2d,
            pos=(0, 0.665),
            scale=0.055,
            fg=GOLD_TEXT,
            shadow=(0, 0, 0, 1),
            mayChange=True,
        )
        self.hide()

    def show(self, boss):
        self.bar["range"] = boss.max_hp
        self.bar.show()
        self.update(boss)

    def update(self, boss):
        self.bar["value"] = boss.hp
        self.label.setText(f"ZOMBIE KING  {boss.hp} hearts")

    def hide(self):
        self.bar.hide()
        self.label.setText("")

    def destroy(self):
        self.bar.destroy()
        self.label.destroy()
