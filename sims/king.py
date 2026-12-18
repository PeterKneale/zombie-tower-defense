import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
from castle.game import Game
import castle.config
castle.config.CATAPULT_FROM_WAVE = 99  # sims/catapult.py covers the catapult
castle.config.RIDERS_PER_WAVE = 0
castle.config.PIGGY_EVERY_WAVE = False
from castle.goblins import Goblin, FallingLimb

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
s = g.stage; s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
played = []
orig = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), orig(name, *a, **k))

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

king = Goblin(g.render, 4, 4, "boss", hp=40); s.goblins.append(king); s.boss = king
speed0 = king.speed
def status(label):
    print(f"{label}: hp {king.hp}/40 limbs {sorted(king.rig.limbs)} speed x{round(king.speed / speed0, 2)} "
          f"height {round(king.height, 2)} z {round(king.node.getZ(), 2)} falling {len(s.limbs)}")

status("start")
for hp_to in (33, 25, 17, 9, 7):
    s._damage(king, 0, king.hp - hp_to, king.pos + Vec3(0, 0, 1))
    status(f"hit down to {hp_to}")
    run(1.5)
landed = [l.landed is not None for l in s.limbs]
print("limbs landed", landed, "lying at z", [round(l.node.getZ(), 2) for l in s.limbs])
print("sounds", sorted(set(played)))
before = Vec3(king.pos)
run(3)
print("crawling King still moves", round((king.pos - before).length(), 2), "in 3s, alive", king.alive)
run(FallingLimb.LIE + FallingLimb.SINK)
print("limbs after they sink", len(s.limbs))

big = Goblin(g.render, 4, 26, "boss", hp=40); s.goblins.append(big)
s._damage(big, 0, 25, big.pos)
print("one big hit (40 -> 15): limbs left", sorted(big.rig.limbs), "falling", len(s.limbs))
s._damage(big, 0, 15, big.pos)
print("killed: alive", big.alive, "falling limbs still there", len(s.limbs))
run(1)
g.start_build(); run(0.1)
print("stage changed cleanly:", type(g.stage).__name__)
