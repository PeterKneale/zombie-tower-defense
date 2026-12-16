import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle.game import Game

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
g.start_fight()
s = g.stage
# player 0 stands on the grass in the baddies' way; player 1 stays on the roof
s.players[0].pos = Vec3(13.5, 16.5, 0); s.players[0].start = Vec3(13.5, 16.5, 0)
from castle.goblins import Goblin
for k in range(6):
    s.goblins.append(Goblin(g.render, 4 + k, 16, 'zombie'))
t = 0; knocks = 0; was = True; boss_seen = None; min_hearts = 10
while not s.result and t < 60 * 180:
    g.taskMgr.step(); t += 1
    p = s.players[0]
    min_hearts = min(min_hearts, p.hearts)
    if was and not p.alive: knocks += 1
    was = p.alive
    for gg in s.goblins:
        d = gg.pos - p.pos
        md = (d.x**2 + d.y**2) ** 0.5
        if md < globals().setdefault('closest', [99, None])[0]:
            closest[0] = md; closest[1] = (round(gg.pos.x,2), round(gg.pos.y,2), round(gg.pos.z,2), round(p.pos.z,2), gg.kind)
    if s.boss and boss_seen is None: boss_seen = (round(t/60,1), s.boss.hp)
print("result", s.result, "secs", round(t/60,1), "castle", s.castle_hp)
print("boss spawned at/hp", boss_seen, "boss alive at end", bool(s.boss))
print("p0 lowest hearts", min_hearts, "knockouts", knocks, "p1 hearts", s.players[1].hearts)
print("closest", closest)
