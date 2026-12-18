import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.SPECIAL_SHARE = 0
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
played = []
real = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), real(name, *a, **k))

def run(secs):
    for _ in range(int(secs * 60)): g.taskMgr.step()

# a whole wave with nobody fighting: count the riders and when they arrive
g.start_fight()
s = g.stage
for p in s.players: p.pos = Vec3(16, 16, 4.0); p.start = Vec3(p.pos)
s.castle_hp = 10 ** 6
arrivals, seen = [], set()
for t in range(60 * 60):
    g.taskMgr.step()
    for b in s.goblins:
        if b.kind == "rider" and id(b) not in seen:
            seen.add(id(b)); arrivals.append((s.to_spawn, s.banner.getText()))
    if s.to_spawn <= 0 and not s.riders_due: break
print("riders this wave:", len(arrivals), "(wave size", g.wave_size(), ") arrived with to_spawn/banner", arrivals)
print("arrival sounds:", [n for n in played if n in ("rattle", "hiss")][:4])
for b in list(s.goblins): b.remove()
s.goblins.clear(); s.to_spawn = 50; s.spawn_timer = 9999; s.boss_due = False

blue, red = s.players
blue.pos = Vec3(8.5, 16.5, 0); blue.hearts = 10
rider = make_baddie(g.render, 2, 16, "rider"); s.goblins.append(rider)
print("rider hp", rider.hp, "height", rider.height, "scale", rider.node.getScale().x)
played.clear()
hearts = []
for _ in range(60 * 4):
    g.taskMgr.step(); hearts.append(blue.hearts)
print("blue 6 away on the ground for 4 s: hearts", hearts[0], "->", hearts[-1], "twangs", played.count("twang"),)

blue.hearts = 10; blue.pos = Vec3(rider.pos.x + 1.4, rider.pos.y, 0)
for _ in range(60 * 2): g.taskMgr.step()
print("blue right next to it for 2 s (bite 3, arrow 2): hearts 10 ->", blue.hearts, "alive", blue.alive)

blue.pos = Vec3(16, 16, 4.0); blue.hearts = 10
red.pos = Vec3(16, 16, 4.0)
played.clear()
run(3)
print("players on the castle roof: no arrows", played.count("twang") == 0)

g.world.place(5, 16, "wall", 0)
rider = make_baddie(g.render, 3, 16, "rider"); s.goblins.append(rider); top = 0
for _ in range(60 * 3):
    g.taskMgr.step(); top = max(top, rider.pos.z)
print("rider climbs a wall: top z", round(top, 2), "wall still there", (5, 16) in g.world.items)

coins = list(g.coins)
for _ in range(19): s._damage(rider, 0, 1, rider.pos)
print("after 19 crossbow hits: alive", rider.alive, "hp", rider.hp)
s._damage(rider, 0, 1, rider.pos)
pile = max(g.world.piles, key=lambda p: p.coins)
print("killed: alive", rider.alive, "coins straight to blue", g.coins[0] - coins[0], "pile left", pile.coins, "at", (round(pile.pos.x, 1), round(pile.pos.y, 1)))
