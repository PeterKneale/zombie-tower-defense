import sys
import time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.RIDERS_PER_WAVE = 0
C.PIGGY_EVERY_WAVE = False
t0 = time.time()
from castle.game import Game

class Idle:
    left=(0,0); right=(0,0); lt=0; rt=0
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return False

g = Game()
print("startup secs", round(time.time() - t0, 1))
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [Idle(), Idle()]
m = g.music
played = []
real_play = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append((round(frame / 60, 2), name)), real_play(name, *a, **k))
frame = 0

def run(secs):
    global frame
    for _ in range(int(secs * 60)):
        g.taskMgr.step(); frame += 1

def loud(): return {k: round(v, 2) for k, v in m.volume.items() if v > 0.01}

run(2)
print("build:", loud())
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 5; s.boss_due = False
run(2)
print("fight:", loud())
s.boss_due = True; s.to_spawn = 0
s._spawn_boss()
for p in s.players:
    p.pos = Vec3(p.pos.x, p.pos.y, 0)
s.players[0].pos = s.boss.pos + Vec3(3, 0, 0)
played.clear()
run(0.3)
print("tape-stop:", loud())
run(3)
print("king:", loud())
print("king sounds:", sorted({n for _, n in played}))
for share in (0.75, 0.55, 0.35, 0.15):
    s.boss.hp = s.boss.max_hp * share
    s._damage(s.boss, 0, 0.001, s.boss.pos)
    run(2.5)
    print(f"king at {share}:", loud())
played.clear()
s._damage(s.boss, 0, 999, s.boss.pos)
run(1)
print("king down:", loud())
run(3)
print("after:", loud(), "sounds", [n for _, n in played if n in ("cymbal", "sunrise", "win")])
