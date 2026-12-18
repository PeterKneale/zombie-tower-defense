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
    left=(0,0); right=(0,0); lt=0; rt=0
    def __init__(self): self.press = set()
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a):
        if a in self.press: self.press.discard(a); return True
        return False

g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
pads = [Pad(), Pad()]; g.pads = pads
played = []
real = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), real(name, *a, **k))
def step(n=1):
    for _ in range(n): g.taskMgr.step()
step()
b = g.stage
cur = b.cursors[0]; cur.x, cur.y = 10, 16
pads[0].press.add("build tower"); step()
print("blue builds a tower:", g.world.items[(10, 16)].kind, "coins", g.coins[0])
print("panel offers:", [l for l in b.panels[0].getText().split("\n") if "fire" in l.lower()])
pads[0].press.add("build tower"); step()
print("X again sets it on fire:", g.world.items[(10, 16)].kind, "coins", g.coins[0], "flames at", g.world.tower_fires.get((10, 16)), "sound", played[-1])
g.coins[0] = 5
cur.x, cur.y = 12, 16; g.world.place(12, 16, "tower", 0)
pads[0].press.add("build tower"); step()
print("too poor to set another on fire:", g.world.items[(12, 16)].kind, "sound", played[-1])
cur.x, cur.y = 10, 16
pads[0].press.add("remove"); step()
print("removing the fire tower refunds", g.coins[0] - 5, "flames gone", (10, 16) not in g.world.tower_fires)
g.world.place(10, 16, "fire tower", 0); g.world.remove(12, 16)

g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0)
zombie = Goblin(g.render, 4, 16, "zombie"); s.goblins.append(zombie)
zombie.hp = 30
lit = None
for t in range(60 * 10):
    g.taskMgr.step()
    if zombie.burning > 0 and lit is None:
        lit = (t, zombie.hp)
print("zombie set alight by the fire tower:", lit is not None, "hp when lit", lit and lit[1])
s.tower_timers[(10, 16)] = 999
zombie = Goblin(g.render, 2, 2, "zombie"); s.goblins.append(zombie); zombie.hp = hp = 30
s._set_alight(zombie, 0)
for _ in range(int(60 * (C.BURN_TIME + 1))): g.taskMgr.step()
print(f"burn for {C.BURN_TIME}s: hp {hp} -> {zombie.hp}, still burning", zombie.burning > 0)
goblin = Goblin(g.render, 6, 20, "goblin"); s.goblins.append(goblin)
s._set_alight(goblin, 0)
coins = g.coins[0]
for _ in range(60 * 3): g.taskMgr.step()
print("burning goblin (2 hp):", "alive" if goblin.alive else "burnt up", "blue coins +", g.coins[0] - coins)
