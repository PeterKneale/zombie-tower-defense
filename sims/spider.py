import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject, Vec3
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
C.CATAPULT_FROM_WAVE = 99
C.RIDERS_PER_WAVE = 0
C.PIGGY_EVERY_WAVE = False
from castle.game import Game
from castle.baddies import Spider
from castle.fight_stage import Bolt
from castle import news

class Idle:
    left=(0,0); right=(0,0); lt=0; rt=0
    def __init__(self): self.press = set()
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return a in self.press

g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [Idle(), Idle()]
played = []
real = g.sfx.play
g.sfx.play = lambda name, *a, **k: (played.append(name), real(name, *a, **k))

def run(secs):
    for _ in range(int(secs * 60)): g.taskMgr.step()

ring = [(x, y) for x in range(8, 24) for y in range(8, 24) if x in (8, 23) or y in (8, 23)]
for cell in ring: g.world.place(*cell, "wall", 0)
g.world.place(13, 5, "tower", 0)
g.start_fight()
s = g.stage
s.spawn_timer = 9999; s.to_spawn = 1; s.boss_due = False
for p in s.players: p.pos = Vec3(16, 16, 4.0); p.start = Vec3(p.pos)
spider = Spider(g.render, 12, 1); s.goblins.append(spider); spider.hp = 999
hp, top, t = s.castle_hp, 0, 0
while spider.alive and t < 60 * 30:
    g.taskMgr.step(); t += 1
    top = max(top, spider.pos.z)
print("spider over a tower and the wall ring: highest z", round(top, 2), "reached castle", s.castle_hp < hp, "in", round(t / 60, 1), "s, walls broken", sum(c not in g.world.items for c in ring))

spider = Spider(g.render, 4, 16); s.goblins.append(spider)
s.players[0].pos = Vec3(6.5, 16.5, 0)
for _ in range(60 * 3):
    g.taskMgr.step()
print("spider chases blue on the ground: distance", round((spider.pos - s.players[0].pos).length(), 2), "blue hearts", s.players[0].hearts)

s.players[0].pos = Vec3(16, 16, 4.0)
spider = Spider(g.render, 4, 4); s.goblins.append(spider)
g.world.place(5, 6, "tower", 0)
spider.pos = Vec3(5.5, 6.5, 3.0); spider.node.setPos(spider.pos)
bolt = Bolt(g.render, Vec3(5.5, 3, 3.35), Vec3(0, 1, 0), 0)
s.bolts.append(bolt)
before = spider.hp
run(1)
print("crossbow bolt hits a spider on top of a tower:", spider.hp < before or not spider.alive)

played.clear()
s.to_spawn = 40; s.spawn_timer = 0
C.SPECIAL_SHARE = 1.0
run(1.6)
print("spawned:", [b.kind for b in s.goblins[-1:]], "sounds", [n for n in played if n in ("skitter", "hiss", "groan")])

# the What's new card on a real window: no closing it in the first 5 s
news.ConfigVariableString = lambda name: type("V", (), {"getValue": lambda self: "onscreen"})()
card = news.News(g)
pad = Idle(); pad.press = {"play again"}
shown = []
for k in range(7 * 60):
    up = card.update(1 / 60, [pad])
    if k % 60 == 0: shown.append(card.prompt.text if card.frame else "closed")
print("news card each second while A is held:", shown)
