import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.RIDERS_PER_WAVE = 0
C.PIGGY_EVERY_WAVE = False
from castle.game import Game
from castle.fight_stage import Bolt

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
played = []
real = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), real(name, *a, **k))
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0); p.start = Vec3(p.pos)
chests = g.world.chests
print("chests:", len(chests), [(round(c.pos.x, 1), round(c.pos.y, 1), c.coins) for c in chests])
print("none on walls or the castle:", all(g.world.height_at(c.pos.x, c.pos.y) == 0 for c in chests))

blue = s.players[0]
c = chests[0]
blue.pos = c.pos - Vec3(0, 1.2, 0); blue.yaw = 0
coins = c.coins
for k in range(3):
    s.slash(blue)
    print(f"sword swing {k + 1}: chest hp {c.hp}, chests left {len(chests)}")
pile = min(g.world.piles, key=lambda p: (p.pos - c.pos).length())
print("pile where it was:", pile.coins == coins, "banner", s.banner.getText(), "sounds", [n for n in played if n in ("clang", "chest")])
for _ in range(30): g.taskMgr.step()
blue.pos = Vec3(pile.pos); g.taskMgr.step()
print("blue walks over the pile: blue coins", g.coins[0])

c = chests[0]
red = s.players[1]
for k in range(C.CHEST_HP):
    s.bolts.append(Bolt(g.render, c.pos + Vec3(0, -3, 0.3), Vec3(0, 1, 0), 1))
    for _ in range(40): g.taskMgr.step()
print("red's crossbow opens one too: chests left", len(chests), "banner", s.banner.getText())
s._finish(True)
g.next_wave()
print("build stage: chests gone", g.world.chests == [])
g.start_fight()
print("next fight: new chests", len(g.world.chests))
