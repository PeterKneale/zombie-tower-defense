import array
import math
import os
import random
import wave
from pathlib import Path

from panda3d.core import Filename

from . import config as C

RATE = 22050
CACHE = Path(__file__).resolve().parent.parent / ".cache" / "sfx"
POOL = 4
MIN_GAP = 0.03


def _sweep(f0, f1, dur, shape="sine", vol=1.0, attack=0.004, decay=2.0):
    n = int(dur * RATE)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * (f0 + (f1 - f0) * t) / RATE
        s = math.sin(phase)
        if shape == "square":
            s = 1.0 if s >= 0 else -1.0
        elif shape == "tri":
            s = 2 / math.pi * math.asin(s)
        env = min(1.0, i / (attack * RATE + 1)) * (1 - t) ** decay
        out.append(s * env * vol)
    return out


def _noise(dur, vol=1.0, smooth=0.0, attack=0.002, decay=2.0, grain=False, seed=1):
    """Noise; higher smooth (0..0.99) is a stronger low-pass, for thuds and puffs."""
    rng = random.Random(seed)
    n = int(dur * RATE)
    out = []
    y = 0.0
    gain = 1 + smooth * 6
    for i in range(n):
        t = i / n
        y += (1 - smooth) * (rng.uniform(-1, 1) - y)
        env = min(1.0, i / (attack * RATE + 1)) * (1 - t) ** decay
        if grain and rng.random() < 0.02:
            env *= 2.5
        out.append(y * env * vol * gain)
    return out


def _mix(*layers):
    """layers are (start_seconds, samples)."""
    length = max(int(start * RATE) + len(s) for start, s in layers)
    out = [0.0] * length
    for start, samples in layers:
        offset = int(start * RATE)
        for i, v in enumerate(samples):
            out[offset + i] += v
    return out


def _notes(freqs, each, shape="tri", last=None):
    layers = []
    for k, f in enumerate(freqs):
        dur = last if (last and k == len(freqs) - 1) else each * 1.6
        layers.append((k * each, _sweep(f, f, dur, shape, decay=1.2)))
    return _mix(*layers)


def _recipes():
    return {
        "place": _mix(
            (0, _noise(0.12, smooth=0.85, decay=3)), (0, _sweep(120, 60, 0.16, vol=0.9))
        ),
        "remove": _mix(
            (0, _sweep(300, 700, 0.12, vol=0.7)), (0, _noise(0.06, vol=0.2, smooth=0.5))
        ),
        "nope": _mix(
            (0, _sweep(150, 140, 0.12, "square", vol=0.3)),
            (0.14, _sweep(120, 110, 0.16, "square", vol=0.3)),
        ),
        "tick": _sweep(1000, 1000, 0.025, vol=0.4),
        "switch": _mix(
            (0, _sweep(600, 600, 0.04, "square", vol=0.25)),
            (0.05, _sweep(900, 900, 0.05, "square", vol=0.25)),
        ),
        "ready": _notes([660, 990], 0.09),
        "unready": _notes([660, 440], 0.09),
        "horn": _mix(
            (0, _sweep(220, 220, 0.22, "square", vol=0.35, decay=0.6)),
            (0.25, _sweep(220, 220, 0.12, "square", vol=0.35, decay=0.6)),
            (0.4, _sweep(330, 330, 0.7, "square", vol=0.35, decay=1.0)),
            (0.4, _sweep(165, 165, 0.7, "tri", vol=0.4, decay=1.0)),
        ),
        "swish": _mix(
            (0, _noise(0.2, vol=0.6, smooth=0.6, attack=0.08, decay=1.5)),
            (0, _sweep(500, 180, 0.2, vol=0.15)),
        ),
        "clang": _mix(
            (0, _sweep(1800, 1700, 0.3, "tri", vol=0.4, decay=3)),
            (0, _sweep(2600, 2500, 0.25, vol=0.25, decay=4)),
            (0, _noise(0.04, vol=0.4, decay=3)),
        ),
        "fire": _mix(
            (0, _noise(0.07, vol=0.5, smooth=0.1, decay=3)),
            (0, _sweep(1400, 250, 0.12, vol=0.5)),
        ),
        "thunk": _mix(
            (0, _noise(0.06, smooth=0.8, decay=3)), (0, _sweep(200, 90, 0.08, vol=0.7))
        ),
        "poof": _mix(
            (0, _sweep(900, 1500, 0.1, vol=0.45)),
            (0.03, _noise(0.35, vol=0.8, smooth=0.92, attack=0.04, decay=2)),
        ),
        "boom": _mix(
            (0, _sweep(90, 35, 0.6, vol=1.0, decay=1.5)),
            (0, _noise(0.45, smooth=0.95, decay=2)),
        ),
        "knock": _mix(
            (0, _sweep(150, 80, 0.08, vol=0.8)),
            (0, _noise(0.05, vol=0.5, smooth=0.7, decay=3)),
        ),
        "crumble": _noise(0.7, smooth=0.9, attack=0.01, decay=1.5, grain=True, seed=7),
        "jump": _sweep(280, 560, 0.12, vol=0.4, decay=1.5),
        "coin": _mix(
            (0, _sweep(1320, 1320, 0.06, "square", vol=0.3, decay=0.5)),
            (0.06, _sweep(1760, 1760, 0.25, "square", vol=0.3, decay=2.0)),
        ),
        "hit": _mix(
            (0, _noise(0.08, smooth=0.6, decay=3)), (0, _sweep(320, 180, 0.1, vol=0.7))
        ),
        "hurt": _mix(
            (0, _sweep(420, 180, 0.18, "square", vol=0.35, decay=1.5)),
            (0, _noise(0.1, vol=0.4, smooth=0.6, decay=3)),
        ),
        "groan": [
            v * (0.6 + 0.4 * math.sin(i / RATE * 9))
            for i, v in enumerate(_sweep(110, 85, 0.9, "tri", attack=0.15, decay=1.0))
        ],
        "win": _notes([523, 659, 784, 1047], 0.13, last=0.6),
        "lose": _mix(
            (0, _sweep(392, 392, 0.3, "tri", decay=0.8)),
            (0.3, _sweep(370, 370, 0.3, "tri", decay=0.8)),
            (0.6, _sweep(349, 349, 0.3, "tri", decay=0.8)),
            (
                0.9,
                [
                    v * (1 + 0.3 * math.sin(i / RATE * 40))
                    for i, v in enumerate(_sweep(330, 300, 0.9, "tri", decay=1.2))
                ],
            ),
        ),
    }


def _music_shots():
    """One-shots for the soundscape in sound.md."""
    gong = _mix(
        *(
            (0, _sweep(55 * k, 55 * k, 4.0, vol=v, attack=0.002, decay=2.5))
            for k, v in ((1, 1.0), (2.76, 0.6), (5.4, 0.4))
        ),
        (0, _noise(0.08, vol=0.6, smooth=0.5, decay=3)),
    )
    n = int(1.15 * RATE)
    rng = random.Random(3)
    cymbal = [
        rng.uniform(-1, 1)
        * ((i / (RATE * 1.0)) ** 2 if i < RATE else 1 - (i - RATE) / (n - RATE))
        for i in range(n)
    ]
    swell = [
        v * min(1.0, (i / (2.6 * RATE)) ** 1.5)
        for i, v in enumerate(
            _mix(
                (0, _sweep(294, 587, 3.0, "tri", attack=0.01, decay=0.3)),
                (0, _sweep(296, 590, 3.0, "tri", vol=0.7, attack=0.01, decay=0.3)),
            )
        )
    ]
    return {
        "gong": gong,
        "rumble": _noise(3.0, smooth=0.97, attack=0.15, decay=1.2, grain=True, seed=11),
        "cymbal": cymbal,
        "sunrise": _mix(
            *(
                (0, _sweep(_hz(m), _hz(m), 1.8, shape, vol=v, decay=1.5))
                for m in (62, 66, 69, 74)
                for shape, v in (("square", 0.2), ("tri", 0.5))
            )
        ),
        "bird": _mix(
            *(
                (k * 0.09, _sweep(2600 + 300 * k, 3600 + 200 * k, 0.05, vol=0.6))
                for k in range(3)
            )
        ),
        "heartbeat": _mix(
            (0, _sweep(70, 45, 0.2)),
            (0, _sweep(140, 90, 0.15, vol=0.5)),
            (0.25, _sweep(65, 42, 0.2, vol=0.8)),
            (0.25, _sweep(130, 85, 0.15, vol=0.4)),
        ),
        "scrape": _noise(0.6, smooth=0.75, attack=0.2, decay=1.2, grain=True, seed=13),
        "swell": swell,
    }


def _baddie_voices():
    return {
        "skitter": _mix(
            *(
                (k * 0.045, _noise(0.025, vol=0.8, smooth=0.3, decay=3, seed=40 + k))
                for k in range(8)
            )
        ),
        "hiss": _noise(0.6, smooth=0.05, attack=0.05, decay=1.5, seed=44),
        "rattle": _mix(
            *(
                (t, _sweep(f, f * 0.8, 0.03, "square", vol=0.5, decay=3))
                for t, f in (
                    (0, 900),
                    (0.06, 700),
                    (0.1, 1000),
                    (0.17, 800),
                    (0.21, 950),
                    (0.3, 750),
                )
            )
        ),
        "twang": _mix(
            (0, _sweep(330, 300, 0.25, "tri", decay=2.5)),
            (0, _noise(0.03, vol=0.6, smooth=0.2, decay=3, seed=48)),
        ),
        "wooo": [
            v
            * math.sin(math.pi * i / (1.2 * RATE))
            * (1 + 0.4 * math.sin(2 * math.pi * 5 * i / RATE))
            for i, v in enumerate(_sweep(260, 360, 1.2, decay=0))
        ],
        "grunt": _mix(
            (0, _sweep(95, 70, 0.45, "square", vol=0.5, attack=0.03, decay=1.5)),
            (0, _sweep(190, 140, 0.4, "tri", vol=0.6, attack=0.03, decay=1.5)),
            (0, _noise(0.35, vol=0.4, smooth=0.85, attack=0.03, decay=1.5, seed=50)),
        ),
        "chest": _mix(
            (0, _noise(0.2, vol=0.8, smooth=0.6, decay=2.5, seed=52)),
            (0.05, _notes([1047, 1319, 1568, 2093], 0.07, "square", last=0.5)),
        ),
        "fwoosh": _mix(
            (0, _noise(0.7, smooth=0.6, attack=0.25, decay=1.5, seed=54)),
            (0, _sweep(80, 160, 0.6, vol=0.5, attack=0.2, decay=1.5)),
        ),
        "oink": _mix(
            (0, _sweep(260, 200, 0.16, "square", vol=0.5, attack=0.01, decay=1.2)),
            (
                0,
                _noise(
                    0.16,
                    vol=0.5,
                    smooth=0.7,
                    attack=0.01,
                    decay=1.2,
                    grain=True,
                    seed=56,
                ),
            ),
            (0.22, _sweep(300, 220, 0.22, "square", vol=0.5, attack=0.01, decay=1.2)),
            (
                0.22,
                _noise(
                    0.22,
                    vol=0.5,
                    smooth=0.7,
                    attack=0.01,
                    decay=1.2,
                    grain=True,
                    seed=57,
                ),
            ),
        ),
        "snort": _mix(
            (0, _noise(0.35, smooth=0.55, attack=0.02, decay=1.8, grain=True, seed=58)),
            (0, _sweep(140, 90, 0.3, "square", vol=0.3, decay=2)),
        ),
        "boing": _mix(
            (0, _sweep(160, 420, 0.28, decay=1.5)), (0, _sweep(80, 60, 0.15, vol=0.6))
        ),
        "squelch": _mix(
            (0, _noise(0.3, vol=0.7, smooth=0.75, decay=2.5, seed=46)),
            (0, _sweep(300, 70, 0.3, vol=0.8)),
        ),
    }


def _hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


# the fight tune: (beat, beats long, midi note) over 4 bars of 4 beats, D major pentatonic
MELODY = [
    (0, 1, 74), (1, 0.5, 71), (1.5, 0.5, 69), (2, 1, 66), (3, 1, 69),
    (4, 1, 71), (5, 0.5, 69), (5.5, 0.5, 66), (6, 1, 64), (7, 1, 62),
    (8, 0.5, 66), (8.5, 0.5, 69), (9, 1, 71), (10, 1, 74), (11, 1, 76),
    (12, 0.5, 74), (12.5, 0.5, 71), (13, 1, 69), (14, 1, 66), (15, 1, 62),
]  # fmt: skip
ROOTS = [50, 47, 43, 45]  # D, Bm, G, A: one per bar


def _loop_samples(bpm, bars=4):
    """Loop length in samples, a whole number per bar so bar changes land on samples."""
    return bars * round(4 * 60 / bpm * RATE)


def _place(out, start, samples):
    """Mixes in with wrap-around, so a note's tail spills into the start of the loop."""
    n = len(out)
    o = int(start)
    for i, v in enumerate(samples):
        out[(o + i) % n] += v


def _wave(phase, shape):
    s = math.sin(phase)
    if shape == "square":
        return 1.0 if s >= 0 else -1.0
    if shape == "tri":
        return 2 / math.pi * math.asin(s)
    return s


def _drone(n, bar_notes, shape="tri", vol=1.0, detune=0.0):
    """A held note per bar, rounded to whole cycles per bar so neither bar changes nor the seam click."""
    out = [0.0] * n
    bar = n // len(bar_notes)
    secs = bar / RATE
    for k, f in enumerate(bar_notes):
        f = max(1, round((f + detune) * secs)) / secs
        step = 2 * math.pi * f / RATE
        for i in range(bar):
            out[k * bar + i] = _wave(step * i, shape) * vol
    return out


def _bed(n, smooth, swell_cycles, depth, high=False, grain=False, seed=1):
    """A looping noise bed: the last half second cross-fades into the first."""
    fade = RATE // 2
    raw = _noise(
        (n + fade) / RATE, smooth=smooth, attack=0, decay=0, grain=grain, seed=seed
    )
    if high:
        low, y = [], 0.0
        for v in raw:
            y += 0.15 * (v - y)
            low.append(v - y)
        raw = low
    out = raw[:n]
    for i in range(fade):
        w = i / fade
        out[i] = raw[i] * w + raw[n + i] * (1 - w)
    for i in range(n):
        out[i] *= (
            1
            - depth
            + depth * (0.5 + 0.5 * math.sin(2 * math.pi * swell_cycles * i / n))
        )
    return out


def _tune(n, pluck_decay=3.0):
    out = [0.0] * n
    beat = n / 16
    for b, length, m in MELODY:
        f = _hz(m)
        dur = length * beat / RATE * 1.5
        _place(out, b * beat, _sweep(f, f, dur, "tri", attack=0.003, decay=pluck_decay))
        _place(out, b * beat, _sweep(2 * f, 2 * f, dur * 0.5, vol=0.15, decay=4))
    return out


def _music_loops():
    """Looping layers, as builders so cached files skip the work."""

    def calm():
        n = _loop_samples(96)
        out = _tune(n)
        beat = n / 16
        for bar, m in enumerate(ROOTS):
            for b in (0, 2):
                f = _hz(m)
                _place(
                    out,
                    (bar * 4 + b) * beat,
                    _sweep(f, f, 0.9, "tri", vol=0.5, decay=3),
                )
        return out

    def drums():
        n = _loop_samples(112)
        out = [0.0] * n
        beat = n / 16
        tom = _mix(
            (0, _sweep(150, 70, 0.18, vol=0.9)),
            (0, _noise(0.06, vol=0.4, smooth=0.7, decay=3)),
        )
        snap = _noise(0.08, vol=0.5, smooth=0.2, decay=4, seed=5)
        for k in range(16):
            _place(out, k * beat, tom if k % 2 == 0 else snap)
        return out

    def bass():
        n = _loop_samples(112)
        out = [0.0] * n
        eighth = n / 32
        for bar, m in enumerate(ROOTS):
            f = _hz(m - 12) * 2  # same octave as the roots, square for bite
            for k in range(8):
                _place(
                    out,
                    (bar * 8 + k) * eighth,
                    _sweep(f, f, eighth / RATE, "square", vol=0.4, decay=1.5),
                )
        return out

    king = _loop_samples(70)
    d2, eb2, a2, bb2 = _hz(38), _hz(39), _hz(45), _hz(46)

    def drone():
        out = [0.0] * king
        for notes, shape, vol, detune in (
            ([d2, d2, eb2, d2], "tri", 0.6, 0.0),
            ([d2, d2, eb2, d2], "tri", 0.5, 0.35),
            (
                [2 * d2, 2 * d2, 2 * eb2, 2 * d2],
                "tri",
                0.4,
                0.0,
            ),  # an octave up for laptop speakers
            ([a2, a2, bb2, a2], "tri", 0.3, 0.0),
        ):
            for i, v in enumerate(_drone(king, notes, shape, vol, detune)):
                out[i] += v
        return out

    def drone_thin():
        out = _drone(king, [d2] * 4, "tri", 0.6)
        for i, v in enumerate(_drone(king, [2 * d2] * 4, "tri", 0.4)):
            out[i] += v
        return out

    def choir():
        out = [0.0] * king
        secs = king / RATE
        vib = round(5 * secs) / secs
        for m in (62, 65, 69):
            for spread in (-0.0025, 0.0025):
                f = round(_hz(m) * (1 + spread) * secs) / secs
                for i in range(king):
                    t = i / RATE
                    phase = 2 * math.pi * f * t - f * 0.004 / vib * math.cos(
                        2 * math.pi * vib * t
                    )
                    out[i] += math.sin(phase)
        for i in range(king):
            out[i] *= 0.7 + 0.3 * math.sin(2 * math.pi * 2 * i / king)
        return out

    def heart(hits):
        def build():
            out = [0.0] * king
            beat = king / 16
            hit = _mix(
                (0, _sweep(80, 40, 0.35)),
                (0, _sweep(160, 80, 0.25, vol=0.5)),
                (0, _noise(0.1, vol=0.3, smooth=0.9, decay=3)),
            )
            for k in range(16):
                for at, vol in hits:
                    _place(out, (k + at) * beat, [v * vol for v in hit])
            return out

        return build

    def hero():
        out = [0.0] * king
        beat = king / 16
        notes = [(b, length, m) for b, length, m in MELODY if b < 8] + [
            (8, 4, 69),
            (12, 4, 74),
        ]
        for b, length, m in notes:
            f = _hz(m)
            dur = length * beat / RATE
            tone = _mix(
                (0, _sweep(f, f, dur, "square", vol=0.3, attack=0.04, decay=0.8)),
                (0, _sweep(f, f, dur, "tri", vol=0.6, attack=0.04, decay=0.8)),
            )
            y = 0.0
            soft = []
            for v in tone:
                y += 0.35 * (v - y)
                soft.append(y)
            _place(out, b * beat, soft)
        return out

    calm_n = _loop_samples(96)
    return {
        "tune_calm": calm,
        "wind": lambda: _bed(calm_n, 0.97, 2, 0.5, seed=21),
        "tune_fight": lambda: _tune(_loop_samples(112), pluck_decay=3.5),
        "drums": drums,
        "bass": bass,
        "drone": drone,
        "drone_thin": drone_thin,
        "choir": choir,
        "heart2": heart([(0, 1.0), (0.3, 0.7)]),
        "heart3": heart([(0, 1.0), (0.3, 0.7), (0.55, 0.6)]),
        "hero": hero,
        "rain": lambda: _bed(king, 0.0, 1, 0.2, high=True, grain=True, seed=31),
        "storm_wind": lambda: _bed(king, 0.985, 1, 0.8, seed=41),
    }


# bump when a loop recipe changes, so the cached files are rebuilt
LOOP_VERSION = 1


def _write(path, samples):
    peak = max((abs(v) for v in samples), default=1.0) or 1.0
    data = array.array("h", (int(v / peak * 0.9 * 32767) for v in samples))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


# relative loudness, since every file is normalised to the same peak
LEVELS = {
    "coin": 0.35,
    "groan": 0.5,
    "tick": 0.15,
    "switch": 0.4,
    "fire": 0.6,
    "swish": 0.6,
    "clang": 0.4,
    "knock": 0.35,
    "jump": 0.4,
    "nope": 0.6,
    "bird": 0.25,
    "skitter": 0.35,
    "hiss": 0.25,
    "boing": 0.35,
    "oink": 0.6,
    "snort": 0.6,
    "fwoosh": 0.6,
    "chest": 0.35,
    "grunt": 0.7,
    "wooo": 0.3,
    "rattle": 0.4,
    "twang": 0.45,
    "squelch": 0.6,
    "heartbeat": 0.5,
    "scrape": 0.5,
    "cymbal": 0.5,
    "swell": 0.6,
    "rumble": 0.9,
}
# loudness of each music loop at full, before MUSIC_VOLUME
LOOP_LEVELS = {
    "tune_calm": 0.7,
    "wind": 0.35,
    "tune_fight": 0.6,
    "drums": 0.55,
    "bass": 0.3,
    "drone": 0.8,
    "drone_thin": 0.8,
    "choir": 0.35,
    "heart2": 0.9,
    "heart3": 0.9,
    "hero": 0.55,
    "rain": 0.3,
    "storm_wind": 0.5,
}


class Sfx:
    def __init__(self, loader):
        CACHE.mkdir(parents=True, exist_ok=True)
        self._pools = {}
        self._next = {}
        self._last = {}
        for name, samples in {
            **_recipes(),
            **_music_shots(),
            **_baddie_voices(),
        }.items():
            path = CACHE / f"{name}.wav"
            _write(path, samples)
            fn = Filename.fromOsSpecific(str(path))
            self._pools[name] = [loader.loadSfx(fn) for _ in range(POOL)]
            self._next[name] = 0
        self.loops = {}
        for name, build in _music_loops().items():
            path = CACHE / f"loop-{name}-v{LOOP_VERSION}.wav"
            if not path.exists():
                # write then rename, so a game starting alongside never reads half a file
                part = path.with_suffix(f".{os.getpid()}.part")
                _write(part, build())
                part.replace(path)
            self.loops[name] = loader.loadSfx(Filename.fromOsSpecific(str(path)))
        self._time = 0.0

    def tick(self, dt):
        self._time += dt

    def play(self, name, balance=0.0, volume=1.0, vary=0.06, rate=1.0):
        if self._time - self._last.get(name, -1) < MIN_GAP:
            return
        self._last[name] = self._time
        pool = self._pools[name]
        sound = pool[self._next[name]]
        self._next[name] = (self._next[name] + 1) % len(pool)
        sound.setVolume(C.SFX_VOLUME * LEVELS.get(name, 1.0) * volume)
        sound.setBalance(balance)
        sound.setPlayRate(rate * (1 + random.uniform(-vary, vary)))
        sound.play()


def player_balance(index):
    return -0.6 if index == 0 else 0.6
