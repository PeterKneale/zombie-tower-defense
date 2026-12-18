"""Background music and ambience: calm castle, marching fight and the Zombie King's storm."""

import math
import random

from . import config as C
from .build_stage import BuildStage
from .sfx import LOOP_LEVELS

TAPE_STOP = 0.4
STEP_RANGE = 14.0


class Music:
    def __init__(self, game):
        self.game = game
        self.sfx = game.sfx
        self.loops = self.sfx.loops
        self.volume = {name: 0.0 for name in self.loops}
        self.target = dict(self.volume)
        for sound in self.loops.values():
            sound.setLoop(True)
            sound.setVolume(0)
            sound.play()
        self.had_boss = False
        self.king_time = None  # seconds since the King arrived, while his sting plays
        self.cheer_time = None  # seconds since the King fell
        self.lost = False
        self.result = None
        self.bird_in = random.uniform(*C.BIRDS_EVERY)
        self.step = None
        self.beat_in = [0.0, 0.0]

    def update(self, dt):
        stage = self.game.stage
        boss = getattr(stage, "boss", None)
        result = getattr(stage, "result", None)
        building = isinstance(stage, BuildStage)
        if boss is not None and not self.had_boss:
            self.king_time = 0.0
            self.cheer_time = None
        if boss is None and self.had_boss and result != "lost":
            self.cheer_time = 0.0
            self.sfx.play("cymbal", vary=0)
        self.had_boss = boss is not None
        if building:
            self.lost = False
            self.king_time = self.cheer_time = None
        elif result == "lost":
            self.lost = True
        self.result = result

        self._pick_targets(building, boss, result)
        self._sting(dt)
        self._fade(dt)
        self._birds(dt, building, boss)
        if boss is not None and result is None:
            self._king_nearby(dt, stage, boss)

    def _pick_targets(self, building, boss, result):
        t = dict.fromkeys(self.loops, 0.0)
        storm = self.game.storm.level
        t["rain"] = storm
        t["storm_wind"] = storm
        if self.lost:
            t["rain"] = t["storm_wind"] = 0.0
        elif building:
            t["tune_calm"] = 1.0
            t["wind"] = 1.0
        elif boss is not None:
            share = boss.hp / boss.max_hp
            started = self.king_time is None or self.king_time > C.KING_STING_GAP + 0.3
            if started:
                thin = share <= 0.2
                t["drone"] = 0.0 if thin else 1.0
                t["drone_thin"] = 1.0 if thin else 0.0
                t["choir"] = 1.0 if share > 0.4 else 0.35
                t["heart3" if share <= 0.8 else "heart2"] = 1.0
                if share <= 0.6:
                    t["hero"] = 1.0 if share <= 0.2 else 0.7 if share <= 0.4 else 0.4
        elif result != "lost" and not (
            self.cheer_time is not None and self.cheer_time < 2.5
        ):
            if result is None:
                t["tune_fight"] = t["drums"] = t["bass"] = 1.0
            t["wind"] = 0.5
        self.target = t

    def _sting(self, dt):
        if self.king_time is not None:
            before = self.king_time
            self.king_time += dt
            if before < TAPE_STOP:
                # tape-stop: the fight layers slow and drop in pitch as they fade
                rate = 1 - 0.5 * min(1.0, self.king_time / TAPE_STOP)
                for name in ("tune_fight", "drums", "bass"):
                    self.loops[name].setPlayRate(rate)
                    self.volume[name] = max(
                        0.0, min(self.volume[name], 1 - self.king_time / TAPE_STOP)
                    )
            gong = TAPE_STOP + C.KING_STING_GAP
            if before < gong <= self.king_time:
                for name in ("tune_fight", "drums", "bass"):
                    self.loops[name].setPlayRate(1)
                self.sfx.play("gong", vary=0)
                self.sfx.play("groan", volume=1.5, rate=0.55, vary=0)
                self.sfx.play("horn", rate=0.7, vary=0)
            if self.king_time > gong + 4:
                self.king_time = None
        if self.cheer_time is not None:
            before = self.cheer_time
            self.cheer_time += dt
            if before < 1.0 <= self.cheer_time:
                self.sfx.play("sunrise", vary=0)
            if before < 2.0 <= self.cheer_time and self.result != "won":
                self.sfx.play("win", rate=1.3, vary=0)
            if self.cheer_time > 4:
                self.cheer_time = None

    def _fade(self, dt):
        fast = self.lost or (self.cheer_time is not None and self.cheer_time > 1.0)
        step = dt / (0.5 if fast else C.MUSIC_FADE)
        for name, sound in self.loops.items():
            v = self.volume[name]
            goal = self.target[name]
            v = min(goal, v + step) if v < goal else max(goal, v - step)
            self.volume[name] = v
            sound.setVolume(C.MUSIC_VOLUME * LOOP_LEVELS.get(name, 1.0) * v)

    def _birds(self, dt, building, boss):
        if boss is not None or self.lost or self.game.storm.level > 0.2:
            return
        self.bird_in -= dt
        if self.bird_in <= 0:
            self.bird_in = random.uniform(*C.BIRDS_EVERY)
            if not building:
                self.bird_in *= 2
            self.sfx.play(
                "bird", random.uniform(-0.8, 0.8), random.uniform(0.6, 1.0), vary=0.15
            )

    def _king_nearby(self, dt, stage, boss):
        """His footsteps, and a heartbeat in the ear of a player he is close to."""
        near, nearest = None, None
        for player in getattr(stage, "players", []):
            if not player.alive:
                continue
            d = (player.pos.xy - boss.pos.xy).length()
            if nearest is None or d < nearest:
                near, nearest = player, d
            if d < C.KING_HEARTBEAT_RANGE:
                i = player.index
                self.beat_in[i] -= dt
                if self.beat_in[i] <= 0:
                    closeness = 1 - d / C.KING_HEARTBEAT_RANGE
                    self.beat_in[i] = 1.0 - 0.55 * closeness
                    balance = -0.6 if i == 0 else 0.6
                    self.sfx.play("heartbeat", balance, 0.5 + 0.5 * closeness, vary=0)
            else:
                self.beat_in[player.index] = 0.0
        step = math.floor(boss._phase / math.pi)
        if (
            self.step is not None
            and step != self.step
            and near is not None
            and nearest < STEP_RANGE
        ):
            volume = 1 - nearest / STEP_RANGE
            side = boss.pos.x - near.pos.x
            balance = (-0.6 if near.index == 0 else 0.6) * 0.5 + max(
                -0.4, min(0.4, side * 0.05)
            )
            if boss._legs() == 0:
                self.sfx.play("scrape", balance, volume)
            else:
                self.sfx.play("thunk", balance, volume, rate=0.4)
        self.step = step
