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

c0, c1 = g.stage.cursors
c0.x, c0.y = 8, 16
press(0, "build horse")
print("blue horse placed:", [(h.home, h.owner) for h in g.world.horses], "coins", g.coins)
c0.x, c0.y = 8, 14
press(0, "build horse")
print("second horse for blue refused:", len(g.world.horses), "coins", g.coins)
c1.x, c1.y = 24, 16
press(1, "build horse")
print("red horse placed:", len(g.world.horses), "coins", g.coins)
print("panel:", [l for l in g.stage.panels[0].getText().split("\n") if "orse" in l])
for i, (frame, panel) in enumerate(zip(g.stage.frames, g.stage.panels)):
    x0, x1, z0, _ = frame["frameSize"]; lo, hi = panel.getTightBounds(panel.getParent())
    print(f"panel {i} text inside its box:", x0 <= lo.x and hi.x <= x1 and z0 <= lo.z)
blue_horse, red_horse = g.world.horses
print("horse colours (body):", [tuple(round(c, 2) for c in C.PLAYER_COLORS[h.owner][:3]) for h in g.world.horses])

g.start_fight(); run(0.1)
s = g.stage; s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
blue, red = s.players
blue.pos = Vec3(8.5, 18.5, 0)
press(0, "ride")
print("too far to get on:", blue.horse is None)
blue.pos = Vec3(8.5, 17.4, 0)
press(0, "ride")
print("blue gets on:", blue.horse is blue_horse, "eye z", round(blue.cam.getZ(), 2))
red.pos = Vec3(8.5, 15.5, 0)
press(1, "ride")
print("red can't ride blue's horse:", red.horse is None)

names = []
for _ in range(3):
    press(0, "switch weapon"); names.append(blue.weapon)
print("weapons while riding:", names, "label", s.weapon_labels[0].getText())
press(0, "switch weapon"); press(0, "switch weapon")
print("now holding", blue.weapon)

blue.yaw = 0; blue.pos = Vec3(8.5, 20.5, 0)
z = Goblin(g.render, 8, 23, "zombie"); z.speed = 0; s.goblins.append(z)
gob = Goblin(g.render, 8, 25, "goblin"); gob.speed = 0; s.goblins.append(gob)
blue.cooldown = 0; pads[0].hold.add("fire"); run(1/60); pads[0].hold.discard("fire")
print("spear jab 2.5 away: zombie (3 hearts)", "dead" if not z.alive else f"alive hp {z.hp}", "| goblin 4.5 away alive", gob.alive)
gob.remove(); s.goblins = [b for b in s.goblins if b.alive]

start = Vec3(blue.pos); pads[0].left = (0, 1); run(1); pads[0].left = (0, 0)
print("riding speed", round((blue.pos - start).length(), 2), "squares/s (walking is", C.WALK_SPEED, ")", "horse follows", round((blue_horse.pos - blue.pos).length(), 3))

hearts = blue.hearts
for _ in range(3):
    s._hurt_player(blue, 1, blue.pos + Vec3(1, 0, 0))
print("3 hits while riding: blue hearts", hearts, "->", blue.hearts, "horse hearts", blue_horse.hearts, "hud row shown", not s.huds[0].horse_row.isHidden())
press(0, "ride")
print("blue gets off: riding", blue.horse is not None, "weapon", blue.weapon, "options", blue.weapons(), "distance from horse", round((blue.pos - blue_horse.pos).length(), 2))

blue.pos = Vec3(4.5, 4.5, 0)
z2 = Goblin(g.render, int(blue_horse.pos.x), int(blue_horse.pos.y) - 3, "zombie"); s.goblins.append(z2)
run(6)
print("zombie goes for the lonely horse: horse here", blue_horse.here, "hearts", blue_horse.hearts, "banner", s.banner.getText())

red.pos = Vec3(24.5, 17.4, 0); press(1, "ride")
for _ in range(C.HORSE_HEARTS):
    s._hurt_player(red, 1, red.pos + Vec3(1, 0, 0))
print("red's horse runs off: red riding", red.horse is not None, "red hearts", red.hearts, "horse here", red_horse.here)
press(1, "ride")
print("red can't get back on a horse that ran off:", red.horse is None)

for b in s.goblins: b.remove()
s.goblins = []; s.to_spawn = 0; run(0.2)
pads[0].press.add("play again"); run(0.1)
print("next wave:", type(g.stage).__name__, [(h.home, h.here, h.hearts, h.rider) for h in g.world.horses])
c0 = g.stage.cursors[0]; c0.x, c0.y = 8, 16
coins = g.coins[0]
press(0, "remove")
print("blue sells the horse back:", len(g.world.horses), "coins", coins, "->", g.coins[0])
