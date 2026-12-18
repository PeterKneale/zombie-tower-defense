import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle.game import Game
import castle.config
castle.config.CATAPULT_FROM_WAVE = 99  # sims/catapult.py covers the catapult
castle.config.RIDERS_PER_WAVE = 0
castle.config.PIGGY_EVERY_WAVE = False
import castle.fight_stage as fs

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
# ring of towers around the castle, half each player
cells = [(12, y) for y in range(12, 21, 2)] + [(21, y) for y in range(12, 21, 2)] + [(x, 12) for x in range(14, 20, 2)] + [(x, 21) for x in range(14, 20, 2)]
for n, (x, y) in enumerate(cells):
    g.world.place(x, y, "tower", n % 2)
g.coins = [0, 0]
g.start_fight()
s = g.stage
zombies = sum(1 for _ in range(0))
t = 0
while not s.result and t < 60 * 120:
    g.taskMgr.step(); t += 1
print("towers", len(cells), "result", s.result, "castle", s.castle_hp, "earned", s.earned, "coins", g.coins, "secs", round(t/60,1))
