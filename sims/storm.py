import sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle.game import Game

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
s.to_spawn = 4
strikes = 0; was = None; peak = 0; t0 = time.perf_counter(); frames = 0; worst = 0
for _ in range(60 * 30):
    a = time.perf_counter()
    g.taskMgr.step(); frames += 1
    worst = max(worst, time.perf_counter() - a)
    if g.storm.bolt is not None and was is None: strikes += 1
    was = g.storm.bolt
    peak = max(peak, len(g.particles._live))
print("boss", bool(s.boss), "storm level", round(g.storm.level, 2), "strikes", strikes)
print("fog colour", g.fogs[0].getColor(), "sky scale", g.scenery.sky.getColorScale())
print("ms per frame", round((time.perf_counter() - t0) / frames * 1000, 2), "worst", round(worst * 1000, 1), "peak particles", peak)
s.boss.hp = 1
s.bolts.clear()
s.boss.alive = False; s.boss.remove(); s.goblins = [x for x in s.goblins if x.alive]
for _ in range(60 * 4):
    g.taskMgr.step()
print("after boss: storm level", round(g.storm.level, 2), "dirty", g.storm.dirty, "fog", g.fogs[0].getColor())
