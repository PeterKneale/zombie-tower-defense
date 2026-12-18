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
ring = [(x, y) for x in range(8, 24) for y in range(8, 24) if x in (8, 23) or y in (8, 23)]
for cell in ring: g.world.place(*cell, "wall", 0)
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0); p.start = Vec3(p.pos)

ghost = make_baddie(g.render, 2, 16, "ghost"); s.goblins.append(ghost); ghost.hp = 999
hp, t, alphas = s.castle_hp, 0, []
while ghost.alive and t < 60 * 30:
    g.taskMgr.step(); t += 1
    if t % 30 == 0: alphas.append(round(ghost.alpha, 1))
print("ghost through the wall ring: reached castle", s.castle_hp < hp, "in", round(t / 60, 1), "s, walls broken", sum(c not in g.world.items for c in ring))
print("see-through every half second:", alphas[:12])

blue = s.players[0]
blue.pos = Vec3(4.5, 4.5, 0); blue.yaw = 0
ghost = make_baddie(g.render, 4, 5, "ghost"); s.goblins.append(ghost)
ghost.clock = C.GHOST_SEEN + 0.1; ghost.alpha = 0.12
s.slash(blue)
print("sword through a faded ghost: hp", ghost.hp, "solid", ghost.solid)
ghost.clock = 0; ghost.alpha = 1.0
s.slash(blue)
print("sword on a visible ghost: hp", ghost.hp, "solid", ghost.solid)

g.world.place(4, 9, "tower", 0)
ghost.clock = C.GHOST_SEEN + 0.1; ghost.alpha = 0.12; ghost.hp = 3
s.tower_timers[(4, 9)] = 0
bolts = len(s.bolts)
g.taskMgr.step()
print("tower next to a faded ghost shoots:", len(s.bolts) > bolts)

blue.pos = Vec3(4.5, 4.5, 0); blue.hearts = 10
for _ in range(60 * 3): g.taskMgr.step()
print("ghost goes for blue: distance", round((ghost.pos - blue.pos).length(), 2), "hearts", blue.hearts)
