import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.RIDERS_PER_WAVE = 0
C.PIGGY_EVERY_WAVE = False
from castle.game import Game
from castle.baddies import make_baddie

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
ring = [(x, y) for x in range(8, 24) for y in range(8, 24) if x in (8, 23) or y in (8, 23)]
for cell in ring: g.world.place(*cell, "wall", 0)
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0); p.start = Vec3(p.pos)

def breach(kind):
    for cell in ring:
        if cell not in g.world.items: g.world.place(*cell, "wall", 0)
    b = make_baddie(g.render, 2, 16, kind); s.goblins.append(b); b.hp = 999
    t = 0
    while all(c in g.world.items for c in ring) and t < 60 * 60:
        g.taskMgr.step(); t += 1
    b.remove()
    return round(t / 60, 1)

print("seconds to break through the wall ring: goblin", breach("goblin"), "troll", breach("troll"))
troll = make_baddie(g.render, 4, 4, "troll"); s.goblins.append(troll)
print("troll hp", troll.hp, "height", troll.height, "reward", troll.reward)
blue = s.players[0]; blue.pos = Vec3(4.5, 6.5, 0); blue.hearts = 10
for _ in range(60 * 3): g.taskMgr.step()
print("troll clubs blue for 3 s: hearts 10 ->", blue.hearts)
coins = g.coins[1]
for _ in range(10): s._damage(troll, 1, 1, troll.pos)
print("10 crossbow hits: alive", troll.alive, "red coins +", g.coins[1] - coins)
