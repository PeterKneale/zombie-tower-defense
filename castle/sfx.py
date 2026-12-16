import array
import math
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
}


class Sfx:
    def __init__(self, loader):
        CACHE.mkdir(parents=True, exist_ok=True)
        self._pools = {}
        self._next = {}
        self._last = {}
        for name, samples in _recipes().items():
            path = CACHE / f"{name}.wav"
            _write(path, samples)
            fn = Filename.fromOsSpecific(str(path))
            self._pools[name] = [loader.loadSfx(fn) for _ in range(POOL)]
            self._next[name] = 0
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
