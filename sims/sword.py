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

class Pad:
    left=(0,0); right=(0,0); lt=0; rt=0
    def __init__(self): self.press = set(); self.hold = set()
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return a in self.hold
    def action_pressed(self, a):
        if a in self.press: self.press.discard(a); return True
        return False

g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
pad = Pad(); g.pads = [pad, Pad()]
g.start_fight()
s = g.stage; s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
p = s.players[0]
played = []
orig = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), orig(name, *a, **k))

def run(secs):
    for _ in range(int(secs * 60)): g.taskMgr.step()

def setup(baddies, pos=(8.5, 26.5, 0), yaw=0):
    for b in s.goblins: b.remove()
    s.goblins = []
    p.pos = Vec3(pos); p.start = Vec3(pos); p.yaw = yaw
    for x, y, kind in baddies:
        b = Goblin(g.render, x, y, kind); s.goblins.append(b)
    return s.goblins[:]

pad.press.add("switch weapon"); run(0.5)
print("weapon", p.weapon, "label", s.weapon_labels[0].getText(), "sword shown", not p.sword.isHidden(), "crossbow hidden", p.crossbow.isHidden())

def swings(n):
    pad.hold.add("fire")
    for _ in range(n):
        p.cooldown = 0; run(1/60); 
    pad.hold.discard("fire")

# yaw 0 faces +y: zombie 1 square ahead (y 27.5)
z, = setup([(8, 27, "zombie")])
z.speed = 0
swings(1); print("zombie after 1 swing hp", z.hp, "alive", z.alive)
swings(1); print("zombie after 2 swings alive", z.alive, "coins earned", s.earned[0])
b, = setup([(8, 25, "goblin")]); b.speed = 0
swings(1); print("goblin behind still alive", b.alive)
f, = setup([(8, 30, "goblin")]); f.speed = 0
swings(1); print("goblin 3.5 away still alive", f.alive)
s.world.place(8, 26, "tower", 0)
w, = setup([(8, 27, "goblin")], pos=(8.5, 26.5, 3.0)); w.speed = 0
swings(1); print("goblin below tower-top still alive", w.alive)
s.world.remove(8, 26); s.world.place(8, 26, "wall", 0)
w, = setup([(8, 27, "goblin")], pos=(8.5, 26.5, 1.0)); w.speed = 0
swings(2); print("goblin next to a 1-high wall-top player killed", not w.alive)
print("sounds", sorted(set(played)))
pad.press.add("switch weapon"); run(0.5)
print("back to", p.weapon)
