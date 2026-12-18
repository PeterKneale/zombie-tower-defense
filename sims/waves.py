import sys, random
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from panda3d.core import loadPrcFileData, ClockObject
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nprint-pipe-types #f")
from castle import config as C
from castle.game import Game

class Idle:
    left=(0,0); right=(0,0); lt=0; rt=0
    def poll(self): pass
    def held(self, n): return False
    def pressed(self, n): return False
    def action_held(self, a): return False
    def action_pressed(self, a): return False

random.seed(5)
g = Game()
g.clock.setMode(ClockObject.MNonRealTime); g.clock.setFrameRate(60)
g.pads = [Idle(), Idle()]

def run(secs):
    for _ in range(max(1, int(secs * 60))): g.taskMgr.step()

def edge_side(b):
    x, y = b.cell()
    top = C.MAP_SIZE - 1
    # corners belong to two sides: report the one that's in play
    sides = [n for n, ok in (("north", y == top), ("south", y == 0), ("east", x == top), ("west", x == 0)) if ok]
    return next((n for n in sides if n in g.stage.sides), sides[0] if sides else "?")

for wave in (1, 2, 3, 4, 6):
    g.wave = wave
    g.start_fight()
    s = g.stage
    opening = s.banner.getText().replace(chr(10), ' / ')
    s.spawn_timer = 0
    C_SPAWN = C.SPAWN_INTERVAL
    seen, kinds, cats = set(), {"goblin": 0, "zombie": 0}, 0
    t = 0
    while (s.to_spawn or s.catapults_due or s.boss_due) and t < 60 * 200:
        s.spawn_timer = min(s.spawn_timer, 0.0)
        run(1 / 60); t += 1
        for b in s.goblins:
            if b.kind == "catapult":
                cats += 1
            elif not b.pushing and b.kind in kinds:
                kinds[b.kind] += 1
            if not b.pushing:
                seen.add(edge_side(b))
        for b in list(s.goblins): b.remove()
        s.goblins = []; s.boss = None
    print(f"wave {wave}: size {g.wave_size()} sides {sorted(s.sides)} spawned from {sorted(seen)} "
          f"catapults {cats} zombies {kinds['zombie']} goblins {kinds['goblin']} opening banner {opening!r}")
