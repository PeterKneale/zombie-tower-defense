"""The "What's new" card shown each time the game starts. Edit NEWS for each new feature."""

import math

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import ConfigVariableString

from . import config as C

NEWS = [
    "New MEGA BOSS: the PIGGY PIGGY! Oink oink!",
    "A gigantic pig in a gold helmet with a massive gold sword.",
    "One comes near the end of every wave. It's even bigger than the Zombie King!",
    "Its sword takes 5 hearts a swing, and it smashes the castle hard.",
    "60 hearts to beat (more each wave), and it's worth 60 coins.",
    "Team up, keep your distance and use power-ups!",
]


class News:
    def __init__(self, game):
        self.frame = DirectFrame(
            parent=game.aspect2d,
            frameColor=(0.05, 0.05, 0.12, 0.92),
            frameSize=(-1.25, 1.25, -0.62, 0.62),
        )
        OnscreenText(
            "What's new!",
            parent=self.frame,
            pos=(0, 0.42),
            scale=0.12,
            fg=(1, 0.85, 0.3, 1),
            shadow=(0, 0, 0, 1),
        )
        OnscreenText(
            "\n".join(NEWS),
            parent=self.frame,
            pos=(0, 0.24),
            scale=0.065,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 1),
        )
        self.prompt = OnscreenText(
            "",
            parent=self.frame,
            pos=(0, -0.5),
            scale=0.075,
            fg=(0.55, 1, 0.55, 1),
            shadow=(0, 0, 0, 1),
            mayChange=True,
        )
        self.wait = C.NEWS_SECONDS
        self._show_wait()
        # the sims run offscreen and never press A
        if ConfigVariableString("window-type").getValue() == "offscreen":
            self.close()

    @property
    def showing(self):
        return self.frame is not None

    def update(self, dt, pads):
        """True while the card is up, so the stage underneath waits."""
        if self.frame is None:
            return False
        self.wait -= dt
        self._show_wait()
        if self.wait <= 0 and any(
            pad and (pad.action_pressed("play again") or pad.action_pressed("ready"))
            for pad in pads
        ):
            self.close()
        return True

    def _show_wait(self):
        text = (
            "Press A to play" if self.wait <= 0 else f"Read me!  {math.ceil(self.wait)}"
        )
        if self.prompt.text != text:
            self.prompt.setText(text)

    def close(self):
        if self.frame is not None:
            self.frame.destroy()
            self.frame = None
