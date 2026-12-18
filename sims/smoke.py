import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nnotify-level-display error")
from castle.game import Game
import castle.config
castle.config.CATAPULT_FROM_WAVE = 99  # sims/catapult.py covers the catapult
castle.config.RIDERS_PER_WAVE = 0
castle.config.PIGGY_EVERY_WAVE = False
from castle import config as C

class FakePad:
    def __init__(self): self.left=(0,0); self.right=(0,0); self.lt=0; self.rt=0; self.now=set(); self.prev=set()
    def poll(self): pass
    def held(self, n): return n in self.now
    def pressed(self, n): return n in self.now and n not in self.prev
    def action_held(self, a):
        from castle.pads import ACTIONS
        return any(self.held(b) for b in ACTIONS[a])
    def action_pressed(self, a):
        from castle.pads import ACTIONS
        return any(self.pressed(b) for b in ACTIONS[a])
    def tap(self, *names): self.prev=set(self.now); self.now=set(names)

g = Game()
from panda3d.core import ClockObject
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [FakePad(), FakePad()]
def step(n=1):
    for _ in range(n):
        g.taskMgr.step()
        for p in g.pads: p.prev = set(p.now)
step(5)
p0, p1 = g.pads
# Blue builds a wall line, red builds a tower
for _ in range(4):
    p0.tap("a"); step(); p0.tap(); step()
    p0.tap("up"); step(); p0.tap(); step()
p1.tap("x"); step(); p1.tap(); step()
print("coins", g.coins, "items", len(g.world.items))
p1.tap("b"); step(); p1.tap(); step()
print("after remove", g.coins, len(g.world.items))
p0.left=(1,0); step(30); p0.left=(0,0)
print("cursor0", g.stage.cursors[0].x, g.stage.cursors[0].y)
p0.tap("y"); step(); p1.tap("y"); step(); p0.tap(); p1.tap(); step()
print("stage", type(g.stage).__name__)
s = g.stage
p0.left=(0,1); p0.right=(0.3,0.2); step(60); p0.left=(0,0); p0.right=(0,0)
print("p0 pos", s.players[0].pos, "yaw", round(s.players[0].yaw,1))
p0.tap("a"); step(); p0.tap(); step(20)
p0.now={"rt"}; p1.now={"rt"}
t=0
while not s.result and t < 60*150:
    step(); t+=1
    # aim p1 at first goblin
    if s.goblins:
        import math
        gp=s.goblins[0].pos; pl=s.players[1]
        dx,dy=gp.x-pl.pos.x, gp.y-pl.pos.y
        pl.yaw=math.degrees(math.atan2(-dx,dy)); 
        dz=0.6-(pl.pos.z+C.EYE_HEIGHT); pl.pitch=math.degrees(math.atan2(dz, math.hypot(dx,dy)))
print("frames", t, "result", s.result, "castle", s.castle_hp, "goblins", len(s.goblins), "to_spawn", s.to_spawn, "items left", len(g.world.items))
p0.now={"a"}; p0.prev=set(); g.taskMgr.step()
print("stage after A", type(g.stage).__name__)
# second round: count kills when P1 stands on the ground outside the castle
import castle.fight_stage as fs
kills = [0]
orig = fs.Goblin.remove
def counting(self):
    kills[0] += 1; orig(self)
fs.Goblin.remove = counting
p0.now=set(); g.pads[1].now=set(); step(2)
p0.tap("y"); step(); p1.tap("y"); step(); p0.tap(); p1.tap(); step()
s = g.stage
s.players[1].pos.x, s.players[1].pos.y, s.players[1].pos.z = 20.5, 16.5, 0
p1.now={"rt"}
t=0; shots=[0]
of=s.fire
def f(pl): shots[0]+=1; of(pl)
s.fire=f
import math
while not s.result and t < 60*150:
    step(); t+=1
    if s.goblins:
        pl=s.players[1]
        near=min(s.goblins, key=lambda gg:(gg.pos-pl.pos).length()); gp=near.pos
        dx,dy=gp.x-pl.pos.x, gp.y-pl.pos.y
        pl.yaw=math.degrees(math.atan2(-dx,dy))
        dz=gp.z+min(0.6, near.height*0.5)-(pl.pos.z+C.EYE_HEIGHT); pl.pitch=math.degrees(math.atan2(dz, math.hypot(dx,dy)))
print("round2 result", s.result, "castle", s.castle_hp, "removed", kills[0], "shots", shots[0], "secs", t/60)
# round 3: jump on the roof, then walk off the roof, check nobody sinks through
p0.now=set(); p1.now=set(); step(2)
p0.tap("a"); step(); p0.tap(); step()
print("round3 stage", type(g.stage).__name__)
p0.tap("y"); step(); p1.tap("y"); step(); p0.tap(); p1.tap(); step()
s = g.stage
print("round3 stage", type(g.stage).__name__)
pl = s.players[0]
zs = []
orig_place = type(pl)._place
def track(self):
    zs.append(self.pos.z); orig_place(self)
type(pl)._place = track
for _ in range(3):
    p0.tap("a"); step(); p0.tap(); step(60)
print("after roof jumps z", round(pl.pos.z, 3))
pl.yaw = 90; pl.pos.x, pl.pos.y = 15.5, 15.5
p0.left = (0, 1); step(120); p0.left = (0, 0); step(60)
print("after walking off roof z", round(pl.pos.z, 3), "at", round(pl.pos.x,2), round(pl.pos.y,2))
p0.tap("a"); step(); p0.tap(); step(60)
print("after ground jump z", round(pl.pos.z, 3))
print("lowest z seen", round(min(zs), 3))
print("sfx played:", sorted(g.sfx._last))
print("wave", g.wave, "coins", g.coins, "items", len(g.world.items))
