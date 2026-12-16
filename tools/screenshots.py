"""Renders the README screenshots offscreen into docs/."""

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from panda3d.core import (
    ClockObject,
    Filename,
    Vec3,
    loadPrcFileData,
)

from castle.game import Game

# after the game's own settings, so these win
loadPrcFileData(
    "", "window-type offscreen\naudio-library-name null\nwin-size 1920 1080"
)


class Idle:
    left = (0, 0)
    right = (0, 0)

    def poll(self):
        pass

    def held(self, name):
        return False

    def pressed(self, name):
        return False

    def action_held(self, action):
        return False

    def action_pressed(self, action):
        return False


def save(game, name):
    game.win.saveScreenshot(Filename.fromOsSpecific(str(ROOT / "docs" / name)))


def run(game, secs):
    for _ in range(int(secs * 60)):
        game.taskMgr.step()


def aim(player, target, back, side=0.0):
    out = Vec3(target.x - 16, target.y - 16, 0)
    out.normalize()
    pos = target - out * back + Vec3(-out.y, out.x, 0) * side
    player.pos = Vec3(pos.x, pos.y, 0)
    player.start = Vec3(player.pos)
    to = target - player.pos
    player.yaw = math.degrees(math.atan2(-to.x, to.y))
    player.pitch = 4


def main():
    g = Game()
    g.clock.setMode(ClockObject.MNonRealTime)
    g.clock.setFrameRate(60)
    g.pads = [Idle(), Idle()]

    w = g.world
    for x in range(10, 22):
        for y in (10, 21):
            if w.can_build(x, y):
                w.place(x, y, "wall", 0 if x < 16 else 1)
    for y in range(11, 21):
        for x in (10, 21):
            if w.can_build(x, y):
                w.place(x, y, "wall", 0 if y < 16 else 1)
    for x, y, owner in ((8, 8, 0), (23, 23, 1), (8, 23, 0), (23, 8, 1)):
        if w.can_build(x, y):
            w.place(x, y, "tower", owner)
    w.recompute_flow()
    run(g, 1.5)
    g.stage.cursors[0].x, g.stage.cursors[0].y = 12, 8
    g.stage.cursors[1].x, g.stage.cursors[1].y = 20, 24
    run(g, 0.3)
    save(g, "build.jpg")

    g.start_fight()
    s = g.stage
    while not s.boss:
        run(g, 0.1)
    run(g, 1.6)
    for baddie in s.goblins:
        baddie.speed = 0.0001
    others = [b for b in s.goblins if not b.boss]
    aim(s.players[1], s.boss.pos, 7, 1.5)
    far = max(others, key=lambda b: (b.pos - s.boss.pos).length())
    aim(s.players[0], far.pos, 3.5, 0.8)
    s.players[0].pitch = -6
    s.players[0]._switch(s)
    run(g, 0.3)
    s.fire(s.players[1])
    run(g, 0.12)
    save(g, "fight.jpg")


main()
