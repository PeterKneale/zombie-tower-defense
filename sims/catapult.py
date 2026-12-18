import sys, random
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.RIDERS_PER_WAVE = 0  # sims/rider.py covers riders
C.PIGGY_EVERY_WAVE = False
from castle.game import Game
from castle.catapult import Boulder

class Idle:
    left=(0,0); right=(0,0); lt=0; rt=0
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return False

random.seed(3)
g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [Idle(), Idle()]
g.start_fight()
s = g.stage
print("wave 1 catapults", s.catapults, "sides", s.sides, "baddies counted", s.goblin_label.getText() or "(not drawn yet)")
s.to_spawn = 0; s.spawn_timer = 9999; s.boss_due = False
played = []
orig = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), orig(name, *a, **k))

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

s._spawn_catapult()
cat = next(b for b in s.goblins if b.kind == "catapult")
print("spawned at", round(cat.pos.x, 1), round(cat.pos.y, 1), "crew", len(cat.crew), "driver hp", cat.driver.hp, "banner", s.banner.getText())
for p in s.players: p.pos = Vec3(p.start)
# a full ring of walls out past its range, so it has to smash through
ring = [(x, y) for x in range(4, 28) for y in range(4, 28) if x in (4, 27) or y in (4, 27)]
for cell in ring: g.world.place(*cell, "wall", 0)
start = Vec3(cat.pos); t = 0
centre = Vec3(16, 16, 0)
while (cat.pos - centre).length() > C.CATAPULT_RANGE + 0.05 and t < 60 * 90:
    run(1/60); t += 1
print("reached range after", round(t / 60, 1), "s, smashed through the wall ring", sum(c not in g.world.items for c in ring), "gap(s),", "dist", round((cat.pos - centre).length(), 1))
spread = max((m.pos - cat.pos).length() for m in [cat.driver] + cat.crew)
print("crew stays with it: farthest", round(spread, 2), "all pushing", all(m.pushing for m in [cat.driver] + cat.crew))

hp0 = s.castle_hp; played.clear()
run(C.CATAPULT_RELOAD * 2 + Boulder.FLIGHT + 0.5)
print("castle hp", hp0, "->", s.castle_hp, "boulders thrown", played.count("swish"), "booms", played.count("boom"))

red = s.players[1]; red.hearts = 10; red.shields = 0
s.boulders.append(Boulder(g.render, cat.pos + Vec3(0, 0, 2), red.pos))
run(Boulder.FLIGHT + 0.1)
print("boulder lands on red on the roof: hearts", red.hearts)

s._damage(cat.driver, 0, 99, cat.driver.pos)
run(0.2)
crew = [m for m in cat.crew if m.alive]
print("driver killed: catapult stopped", cat.stopped, "banner", s.banner.getText(), "crew freed", not any(m.pushing for m in crew))
here = Vec3(cat.pos); hp1 = s.castle_hp
run(C.CATAPULT_RELOAD + 3)
print("stopped catapult moved", round((cat.pos - here).length(), 2), "castle hp", hp1, "->", s.castle_hp, "(crew goblins reach the castle)")
before = Vec3(crew[0].pos)
coins = g.coins[0]
s._damage(cat, 0, C.CATAPULT_HP, cat.pos)
print("catapult smashed: alive", cat.alive, "coins", coins, "->", g.coins[0], "banner", s.banner.getText())

g.start_fight(); s = g.stage; s.to_spawn = 0; s.boss_due = False
s._spawn_catapult(); cat = next(b for b in s.goblins if b.kind == "catapult")
s._damage(cat, 1, C.CATAPULT_HP, cat.pos)
print("smashed with crew still pushing: crew freed", not any(m.pushing for m in cat.crew + [cat.driver]))
for m in list(s.goblins): s._damage(m, 1, 99, m.pos)
s.goblins = [b for b in s.goblins if b.alive]
run(0.2)
print("all dead: result", s.result)
g.start_build(); run(0.1)
print("stage changed cleanly:", type(g.stage).__name__)
