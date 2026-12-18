import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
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
pads = [Pad(), Pad()]; g.pads = pads
g.start_fight()
s = g.stage; s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
blue, red = s.players
w = g.world
roof = Vec3(red.start)

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

def knock_out(p, at):
    p.pos = Vec3(at)
    while p.alive: s._hurt_player(p, 5, p.pos + Vec3(1, 0, 0))

def piles():
    return [(round(p.pos.x, 1), round(p.pos.y, 1), round(p.pos.z, 1), p.coins) for p in g.world.piles]

red.pos = Vec3(roof)
g.coins = [50, 0]
knock_out(blue, (8.5, 8.5, 0))
print("blue knocked out with 50: coins", g.coins, "piles", piles(), "banner", s.banner.getText())
red.pos = Vec3(8.6, 8.4, 0); run(0.1)
print("red walks onto it: coins", g.coins, "piles", piles(), "earned", s.earned)

g.coins = [70, 0]
run(C.RESPAWN_TIME + 0.2)
knock_out(blue, (6.5, 24.5, 0))
red.pos = Vec3(roof)
gob = Goblin(g.render, 9, 24, "goblin"); s.goblins.append(gob)
run(3)
print("goblin nearby: carrying", gob.coins, "bag", gob.bag is not None, "piles", piles())
s._damage(gob, 1, 5, gob.pos)
print("carrier killed: piles", piles())
zom = Goblin(g.render, 8, 22, "zombie"); s.goblins.append(zom)
run(3)
print("zombie grabs it: carrying", zom.coins, "piles", piles())

before = {c for c, i in w.items.items() if i.owner == C.BADDIE}
red.pos = Vec3(zom.pos.x + 3.5, zom.pos.y, 0); red.hearts = C.PLAYER_HEARTS
run(0.2)
towers = {c: i.coins for c, i in w.items.items() if i.owner == C.BADDIE and c not in before}
print("zombie meets red: towers", towers, "zombie carrying", zom.coins, "bag", zom.bag, "coins", g.coins)
zom.remove(); s.goblins = [b for b in s.goblins if b.alive]

red.pos = Vec3(roof); run(0.1)
cell = next(iter(towers))
red.pos = Vec3(cell[0] + 0.5, cell[1] - 3.5, 0); red.hearts = C.PLAYER_HEARTS; red.shields = 0
run(5)
print("red near a baddie tower for 5s: hearts", red.hearts, "coins", g.coins, "piles", piles())
red.pos = Vec3(cell[0] + 0.5, cell[1] - 0.9, 0); red.yaw = 0; red.hearts = C.PLAYER_HEARTS
coins = g.coins[1]; swings = 0
while cell in w.items and swings < 10:
    s.slash(red); swings += 1
print("red sword: tower gone", cell not in w.items, "after", swings, "swings, coins", coins, "->", g.coins[1])
other = next(c for c in towers if c != cell)
blue.pos = Vec3(other[0] + 0.5, other[1] - 4.5, 0); blue.yaw = 0; blue.pitch = 0
red.pos = Vec3(roof)
for _ in range(10):
    if other not in w.items: break
    s.fire(blue); run(0.4)
print("blue crossbow: tower gone", other not in w.items, "blue coins", g.coins[0])

g.coins = [40, 0]
blue.knocked = 0; blue.hearts = 1
knock_out(blue, (24.5, 8.5, 0))
kept = piles()
for b in s.goblins: b.remove()
s.goblins = []; s.to_spawn = 0
run(0.2)
print("result", s.result)
pads[0].press.add("play again"); run(0.1)
print("build stage", type(g.stage).__name__, "piles still there", piles() == kept, piles())
g.start_fight(); run(0.1)
print("next fight", g.wave, "piles", piles())

w.drop_coins(Vec3(10.5, 10.5, 0), 25)
s = g.stage; s.castle_hp = 0; run(0.1)
pads[0].press.add("play again"); run(0.1)
print("after losing: piles", piles(), "items", len(g.world.items))
