import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.RIDERS_PER_WAVE = 0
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
g.start_fight()
s = g.stage
for p in s.players: p.pos = Vec3(16, 16, 4.0)
s.castle_hp = 10 ** 6
arrived = None
for t in range(60 * 60):
    g.taskMgr.step()
    if s.piggy and arrived is None:
        arrived = (s.to_spawn, g.wave_size(), s.banner.getText(), s.piggy_bar.label.text)
    if s.to_spawn <= 0: break
print("piggy arrives with", arrived[0], "of", arrived[1], "left to spawn; banner", repr(arrived[2]), "bar", repr(arrived[3]))
pig = s.piggy
print("how many this wave:", sum(b.kind == "piggy" for b in s.goblins), "height", round(pig.height, 1), "(zombie 1.75, King", round(3.85, 2), ") hp", pig.hp, "sounds", [n for n in played if n in ("oink", "horn")])
for b in list(s.goblins):
    if b is not pig: b.remove()
s.goblins = [pig]

blue = s.players[0]
blue.pos = pig.pos + Vec3(2.8, 0, 0); blue.pos.z = 0; blue.hearts = 10
for _ in range(60 * 3): g.taskMgr.step()
print("blue next to it for 3 s: hearts 10 ->", blue.hearts, "alive", blue.alive)
blue.pos = Vec3(16, 16, 4.0)

hp = s.castle_hp
g.world.place(int(pig.pos.x) + (1 if pig.pos.x < 16 else -1), int(pig.pos.y), "wall", 0)
t = 0
while s.castle_hp == hp and t < 60 * 60:
    g.taskMgr.step(); t += 1
blows = []
for _ in range(60 * 5):
    before = s.castle_hp; g.taskMgr.step()
    if s.castle_hp < before: blows.append(before - s.castle_hp)
print("reaches the castle after", round(t / 60, 1), "s, castle blows", blows)

coins = g.coins[0]
s._damage(pig, 0, pig.hp, pig.pos)
for _ in range(10): g.taskMgr.step()
print("defeated: banner", repr(s.banner.getText()), "blue coins +", g.coins[0] - coins, "bar", repr(s.piggy_bar.label.text), "piggy", s.piggy)
for _ in range(60 * 3): g.taskMgr.step()
print("wave result once it's gone:", s.result)
g.next_wave(); g.start_fight()
print("wave 2 piggy due", g.stage.piggy_due, "hp would be", C.PIGGY_HP + C.PIGGY_HP_GROWTH)
