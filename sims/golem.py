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

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

def press(i, action):
    pads[i].press.add(action); run(1/60)

cur = g.stage.cursors[0]
cur.x, cur.y = 8, 8
press(0, "build golem")
w = g.world
print("golem placed:", [(x.home, x.owner, x.hp) for x in w.golems], "coins", g.coins)
press(0, "build golem"); press(0, "build wall")
print("second golem or wall on same cell:", len(w.golems), len(w.items), "coins", g.coins)
press(0, "remove")
print("sold back:", len(w.golems), "coins", g.coins)
press(0, "build golem")
print("panel line:", [l for l in g.stage.panels[0].getText().split("\n") if "golem" in l])
for i, (frame, panel) in enumerate(zip(g.stage.frames, g.stage.panels)):
    x0, x1, z0, _ = frame["frameSize"]; lo, hi = panel.getTightBounds(panel.getParent())
    print(f"panel {i} text inside its box:", x0 <= lo.x and hi.x <= x1 and z0 <= lo.z)
golem = w.golems[0]

g.start_fight(); run(0.1)
s = g.stage; s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
coins = g.coins[0]; kills = 0; stages = []; t = 0
for n in range(3):
    kind = "zombie" if n % 2 else "goblin"
    b = Goblin(g.render, 13, 8, kind); b.speed = 0; s.goblins.append(b)
    while b.alive and t < 60 * 20:
        run(1/60); t += 1
    kills += not b.alive
print("3 baddies 5 cells away: killed", kills, "in", round(t / 60, 1), "s, golem hp", golem.hp, "cracks shown", [not c.isHidden() for c in golem.cracks], "blue coins", coins, "->", g.coins[0])
run(4)
print("golem back home:", round(golem.pos.x, 1), round(golem.pos.y, 1))
b = Goblin(g.render, 20, 8, "goblin"); b.speed = 0; s.goblins.append(b)
run(4)
print("goblin 11.5 away (out of sight) still alive", b.alive, "golem stayed", round(golem.pos.x, 1))
b.remove(); s.goblins = []

for x in s.goblins: x.remove()
s.goblins = []; s.to_spawn = 0; run(0.2)
pads[0].press.add("play again"); run(0.1)
print("next wave golem:", [(x.home, x.hp) for x in g.world.golems], "at", round(golem.pos.x, 1), round(golem.pos.y, 1), "crack 1 shown", not golem.cracks[0].isHidden())

g.start_fight(); run(0.1)
s = g.stage; s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
t = 0
while golem in g.world.golems and t < 60 * 120:
    if not s.goblins:
        b = Goblin(g.render, 10, 6, "zombie"); b.speed = 0; s.goblins.append(b)
    run(1/60); t += 1
print("golem crumbled after", C.GOLEM_KILLS, "kills in total:", golem not in g.world.golems, "banner", s.banner.getText())

g.world.golems.append(type(golem)(g.world.root, 8, 8, 1))
red = g.world.golems[-1]
boss = Goblin(g.render, 10, 8, "boss", hp=30); boss.speed = 0; s.goblins.append(boss)
run(5)
print("red golem vs Zombie King: boss hp", boss.hp, "of 30, golem hp", red.hp)
