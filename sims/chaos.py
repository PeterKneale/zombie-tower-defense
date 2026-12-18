import sys
import random
import traceback
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.SPECIAL_SHARE = 0.6
from castle.game import Game
import castle.fight_stage as fs
seen = {}
real_make = fs.make_baddie
def counted(parent, x, y, kind, **kw):
    seen[kind] = seen.get(kind, 0) + 1
    return real_make(parent, x, y, kind, **kw)
fs.make_baddie = counted
from castle.golem import Golem
from castle.horse import Horse

class Wander:
    """Wanders on the ground swinging and shooting, so every baddie meets a player."""
    lt = 0
    def __init__(self): self.left = (0, 0); self.right = (0, 0); self.rt = 0; self.t = 0
    def poll(self):
        self.t += 1
        if self.t % 90 == 0:
            self.left = (random.uniform(-1, 1), random.uniform(-1, 1)); self.right = (random.uniform(-1, 1), 0)
        self.rt = 1 if self.t % 40 < 5 else 0
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a):
        return (a == "switch weapon" and self.t % 300 == 0) or (a == "back to castle" and self.t % 1500 == 0)

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [Wander(), Wander()]
for cell in [(10, 10), (21, 10), (10, 21), (21, 21)]: g.world.place(*cell, "fire tower", 0)
for x in range(6, 26, 3): g.world.place(x, 6, "wall", 1)
g.world.golems.append(Golem(g.world.root, 12, 24, 0))
g.world.horses.append(Horse(g.world.root, 20, 24, 1))
try:
    for wave in range(1, 5):
        g.wave = wave
        g.start_fight()
        s = g.stage
        s.castle_hp = 10 ** 6
        for p in s.players: p.pos = Vec3(12 + 6 * p.index, 12, 0)
        t = 0
        while not s.result and t < 60 * 150:
            g.taskMgr.step(); t += 1
        if not s.result:
            print("  still going:", s.to_spawn, "to spawn,", s.riders_due, "riders due,", s.catapults_due, "catapults due, boss due", s.boss_due)
            for b in s.goblins:
                print("   ", b.kind, "hp", round(b.hp, 1), "at", (round(b.pos.x, 1), round(b.pos.y, 1), round(b.pos.z, 1)), "cell", b.cell(), "prey", type(b.prey).__name__ if b.prey else None, "attacking", b.attacking, "solid", b.solid)
        print(f"wave {wave}: result {s.result} after {round(t / 60)} s, piles {len(g.world.piles)}, baddie towers {sum(i.owner == C.BADDIE for i in g.world.items.values())}, chests left {len(g.world.chests)}")
        s._finish(True)
        g.next_wave()
except Exception:
    traceback.print_exc()
    print("CRASHED")
print("baddies spawned (not counting the King and catapults):", dict(sorted(seen.items())))
