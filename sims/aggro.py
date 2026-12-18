import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle.game import Game
import castle.config
castle.config.CATAPULT_FROM_WAVE = 99  # sims/catapult.py covers the catapult
castle.config.RIDERS_PER_WAVE = 0
castle.config.PIGGY_EVERY_WAVE = False
from castle.goblins import Goblin
from castle import config as C

class Idle:
    left=(0,0); right=(0,0); lt=0; rt=0
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return False

g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [Idle(), Idle()]
g.start_fight()
s = g.stage
s.to_spawn = 0; s.boss_due = False
played = []
orig = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), orig(name, *a, **k))
p = s.players[0]

def run(secs):
    for _ in range(int(secs * 60)):
        g.taskMgr.step()

def place(pos):
    p.pos = Vec3(pos); p.start = Vec3(pos)

# zombie off to the side, player 4 squares away on the ground
place((6.5, 26.5, 0))
z = Goblin(g.render, 6, 22, "zombie"); s.goblins.append(z)
z2 = Goblin(g.render, 26, 4, "zombie"); s.goblins.append(z2)  # far away control
run(0.2)
print("chasing", z.prey is p, "far one chasing", z2.prey is not None, "spotted sound", "groan" in played)
h = p.hearts
run(4)
print("hearts", h, "->", p.hearts)
# run away: teleport 10 squares off; zombie should give up
place((26.5, 26.5, 0))
run(0.2)
print("gave up", z.prey is None)
# walls are 1 high now and no longer safe; a tower top still is
s.world.place(10, 26, "wall", 0)
gob = Goblin(g.render, 10, 24, "goblin"); s.goblins.append(gob)
place((10.5, 26.5, 1.0))
run(2)
print("goblin chases wall-top player", gob.prey is p, "z", round(p.pos.z, 2))
s.world.remove(10, 26); s.world.place(10, 26, "tower", 0)
place((10.5, 26.5, 3.0))
run(2)
print("goblin ignores tower-top player", gob.prey is None, "z", round(p.pos.z, 2))
