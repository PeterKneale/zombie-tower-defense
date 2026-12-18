import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.RIDERS_PER_WAVE = 0
C.PIGGY_EVERY_WAVE = False
from castle.game import Game
from castle.goblins import Goblin

class Pad:
    left=(0,0); lt=0; rt=0
    def __init__(self): self.right = (0, 0)
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return False

g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
pads = [Pad(), Pad()]; g.pads = pads

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

def flick(i, y, hold=0.3):
    pads[i].right = (0, y); run(hold); pads[i].right = (0, 0); run(0.1)

def names(): return [C.SWORDS[s]["name"] for s in g.sword]

run(0.2)
print("start", names(), "coins", g.coins)
flick(0, 1, hold=1.0)
print("blue holds the stick up for 1s (one step only):", names(), "coins", g.coins)
g.coins[0] = 500
for _ in range(10): flick(0, 1)
print("blue flicks up to the top:", names(), "coins", g.coins, "(netherite costs", C.SWORDS[-1]["cost"], "in all)")
flick(0, -1)
print("blue sells back one:", names(), "coins", g.coins)
flick(0, 1)
print("panel:", [l for l in g.stage.panels[0].getText().split("\n") if "sword" in l.lower()])
print("panel red:", [l for l in g.stage.panels[1].getText().split("\n") if "sword" in l.lower()])
for i, (frame, panel) in enumerate(zip(g.stage.frames, g.stage.panels)):
    x0, x1, z0, _ = frame["frameSize"]; lo, hi = panel.getTightBounds(panel.getParent())
    print(f"panel {i} text inside its box:", x0 <= lo.x and hi.x <= x1 and z0 <= lo.z, (round(x0, 2), round(x1, 2)), (round(lo.x, 2), round(hi.x, 2)))

g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for i, p in enumerate(s.players):
    p.pos = Vec3(8, 8 + 4 * i, 0); p.yaw = 0; p.weapon = "sword"
    s.show_weapon(p)
    z = Goblin(g.render, 8, 9 + 4 * i, "zombie"); s.goblins.append(z)
    s.slash(p)
    print(f"{['blue', 'red'][i]} ({p.blade['name']}, damage {p.blade['damage']}) one swing at a zombie: alive {z.alive} hp {z.hp}")
    print("  label:", s.weapon_labels[i].getText())
s._finish(False)
g.start_build()
print("after the castle falls:", names())
