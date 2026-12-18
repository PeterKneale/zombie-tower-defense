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
played = []
orig = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), orig(name, *a, **k))

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

def press(i, action):
    pads[i].press.add(action); run(1/60)

def names():
    return [C.ARMOUR[a]["name"] for a in g.armour]

print("start", names(), "coins", g.coins)
press(0, "better armour")
print("blue buys leather:", names(), "coins", g.coins, "sound", played[-1])
for _ in range(4): press(0, "better armour")
print("blue up to diamond:", names(), "coins", g.coins, "(paid", C.ARMOUR[-1]["cost"], "in all)")
press(0, "better armour")
print("blue past diamond:", names(), "coins", g.coins, "sound", played[-1])
print("panel says:", g.stage.panels[0].getText().replace("\n", " | "))
for i, (frame, panel) in enumerate(zip(g.stage.frames, g.stage.panels)):
    x0, x1, z0, _ = frame["frameSize"]; lo, hi = panel.getTightBounds(panel.getParent())
    print(f"panel {i} text inside its box:", x0 <= lo.x and hi.x <= x1 and z0 <= lo.z, "bottom gap", round(lo.z - z0, 3))
press(0, "cheaper armour")
print("blue sells back to iron:", names(), "coins", g.coins)
g.coins[1] = 15
press(1, "better armour"); press(1, "better armour")
print("red with 15 coins:", names(), "coins", g.coins, "sound", played[-1])
press(1, "cheaper armour"); press(1, "cheaper armour")
print("red sells below none:", names(), "coins", g.coins, "sound", played[-1])
press(1, "better armour")

g.start_fight(); run(0.1)
s = g.stage
s.to_spawn = 1; s.spawn_timer = 9999; s.boss_due = False
blue, red = s.players
print("fight shields", [p.shields for p in s.players], "hearts", [p.hearts for p in s.players])
print("hud shield icons", [len(h.shields) for h in s.huds])
from castle.fight_stage import player_model
verts = lambda rig: rig.root.find("body").node().getGeom(0).getVertexData().getNumRows()
print("body vertices: no armour", verts(player_model(C.PLAYER_COLORS[0])), "blue", verts(blue.rig), "red", verts(red.rig))
run(1/60)
print("blue hud shields full", [tuple(round(c, 2) for c in sh.getColor())[:3] for sh in s.huds[0].shields][:1], "iron is", C.ARMOUR[4]["colour"][:3])
played.clear()
for _ in range(7):
    blue.hurt(1, blue.pos + Vec3(1, 0, 0), g.sfx); blue.knocked = 0
print("blue after 7 hits: shields", blue.shields, "hearts", blue.hearts, "sounds", played)
red.hurt(C.BOSS_DAMAGE, red.pos + Vec3(1, 0, 0), g.sfx)
print("red after a Zombie King hit: shields", red.shields, "hearts", red.hearts)
run(0.1)
print("hud colours blue", [tuple(round(c, 2) for c in sh.getColor())[:3] for sh in s.huds[0].shields])
for _ in range(20): red.hurt(1, red.pos + Vec3(1, 0, 0), g.sfx)
print("red knocked out", red.knocked > 0)
run(C.RESPAWN_TIME + 0.2)
print("red back: shields", red.shields, "hearts", red.hearts)

s.castle_hp = 0; run(0.1)
press(0, "play again")
print("after losing:", names(), "coins", g.coins, "stage", type(g.stage).__name__)
