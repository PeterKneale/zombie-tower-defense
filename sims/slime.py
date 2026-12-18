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
played = []
real = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), real(name, *a, **k))
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0); p.start = Vec3(p.pos)

slime = make_baddie(g.render, 4, 16, "slime"); s.goblins.append(slime)
heights, start = [], Vec3(slime.pos)
for _ in range(120):
    g.taskMgr.step(); heights.append(slime.node.getZ())
print("big slime hops: moved", round((slime.pos - start).length(), 2), "in 2 s, hop height", round(min(heights), 2), "to", round(max(heights), 2), "jelly scale", slime.jelly.getScale())

coins = g.coins[0]
s._damage(slime, 0, 3, slime.pos)
small = [b for b in s.goblins if b.kind == "small slime"]
print("big slime killed: alive", slime.alive, "small slimes", len(small), "scale", round(small[0].node.getScale().x, 2), "coins +", g.coins[0] - coins, "sounds", [n for n in played if n in ("squelch", "boing", "poof")])
print("small slime speed", small[0].speed, "vs big", slime.speed, "hp", small[0].hp)
played.clear()
coins = g.coins[0]
for b in small: s._damage(b, 0, 1, b.pos)
print("small slimes killed: left", sum(b.alive for b in s.goblins if "slime" in b.kind), "coins +", g.coins[0] - coins, "split again", "squelch" in played)

s.players[0].pos = Vec3(6.5, 16.5, 0)
slime = make_baddie(g.render, 4, 16, "slime"); s.goblins.append(slime)
for _ in range(60 * 4): g.taskMgr.step()
print("slime chases blue: distance", round((slime.pos - s.players[0].pos).length(), 2), "blue hearts", s.players[0].hearts)
