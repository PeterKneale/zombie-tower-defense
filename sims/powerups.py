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
from castle.powerups import PowerUp

class Pad:
    right=(0,0); lt=0; rt=0
    def __init__(self): self.left = (0, 0)
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return False

g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
pads = [Pad(), Pad()]; g.pads = pads
def run(secs):
    for _ in range(int(secs * 60)): g.taskMgr.step()
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0)
run(C.POWERUP_EVERY * 2.6)
print("orbs after", round(C.POWERUP_EVERY * 2.6), "s:", [(o.kind, round(o.pos.x, 1), round(o.pos.y, 1)) for o in s.powerups], "max", C.POWERUPS_MAX)

blue = s.players[0]
for o in list(s.powerups): o.remove(); s.powerups.remove(o)
for kind, x in (("heart", 6), ("speed", 8), ("power", 10)):
    s.powerups.append(PowerUp(g.render, x, 6, kind))
blue.hearts = 3
blue.pos = Vec3(6.5, 6.5, 0); run(0.1)
print("heart orb: hearts 3 ->", blue.hearts, "banner", s.banner.getText())
start = Vec3(8.5, 6.5, 0); blue.pos = Vec3(start); blue.yaw = 90; run(0.1)
pads[0].left = (0, 1); run(1); pads[0].left = (0, 0)
print("speed orb:", s.boost_labels[0].text, "- walked", round((blue.pos - start).length(), 2), "in 1 s (normal", C.WALK_SPEED, ")")
blue.pos = Vec3(10.5, 6.5, 0); run(0.1)
print("power orb:", s.boost_labels[0].text)
blue.yaw = 0
z = Goblin(g.render, 10, 8, "zombie"); s.goblins.append(z); z.hp = 30
s.slash(blue)
print("wood sword with triple power: zombie hp 30 ->", z.hp)
z.remove()
run(C.POWERUP_TIME)
print("after", C.POWERUP_TIME, "s:", repr(s.boost_labels[0].text), blue.boost)
print("orbs on the minimap list:", len(g.world.powerups) == len(s.powerups))
s._finish(True); g.next_wave()
print("build stage: orbs cleared", g.world.powerups == [])
