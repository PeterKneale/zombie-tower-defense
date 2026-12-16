"""Pixel-art block textures, painted in code into one atlas."""

import math
import random

from panda3d.core import PNMImage, SamplerState, Texture

TILE = 16
TILES = [
    "grass_top",
    "grass_side",
    "dirt",
    "path",
    "stone",
    "castle",
    "tower",
    "cobble",
    "log_side",
    "log_top",
    "leaves",
    "planks",
    "roof",
    "sand",
    "white",
    "gravel",
]
COLUMNS = 8
ROWS = math.ceil(len(TILES) / COLUMNS)
INSET = 0.5 / (TILE * COLUMNS)


def _clamp(v):
    return max(0.0, min(1.0, v))


def _vary(rng, colour, amount):
    d = rng.uniform(-amount, amount)
    return tuple(_clamp(c + d) for c in colour)


def _speckle(rng, base, amount=0.06, dark=None, dark_chance=0.0):
    def paint(x, y):
        if dark and rng.random() < dark_chance:
            return _vary(rng, dark, amount)
        return _vary(rng, base, amount)

    return paint


def _grass_side(rng):
    fringe = [rng.randint(2, 5) for _ in range(TILE)]
    dirt = _speckle(rng, (0.53, 0.38, 0.25), 0.05, (0.42, 0.29, 0.18), 0.15)

    def paint(x, y):
        if y < fringe[x]:
            return _vary(rng, (0.38, 0.68, 0.29), 0.06)
        return dirt(x, y)

    return paint


def _bricks(rng, brick, mortar, height=4, width=8):
    shades = {}

    def paint(x, y):
        row = y // height
        offset = (width // 2) * (row % 2)
        if y % height == height - 1 or (x + offset) % width == width - 1:
            return _vary(rng, mortar, 0.03)
        key = (row, (x + offset) // width)
        if key not in shades:
            shades[key] = rng.uniform(-0.07, 0.07)
        d = shades[key] + rng.uniform(-0.03, 0.03)
        return tuple(_clamp(c + d) for c in brick)

    return paint


def _cobble(rng):
    points = [
        (rng.uniform(0, TILE), rng.uniform(0, TILE), rng.uniform(-0.08, 0.08))
        for _ in range(9)
    ]

    def paint(x, y):
        dists = []
        for px, py, shade in points:
            dx = min(abs(x - px), TILE - abs(x - px))
            dy = min(abs(y - py), TILE - abs(y - py))
            dists.append((dx * dx + dy * dy, shade))
        dists.sort()
        if math.sqrt(dists[1][0]) - math.sqrt(dists[0][0]) < 1.1:
            return _vary(rng, (0.32, 0.32, 0.34), 0.03)
        base = 0.55 + dists[0][1]
        return _vary(rng, (base, base, base * 1.03), 0.03)

    return paint


def _log_side(rng):
    stripes = [rng.uniform(-0.06, 0.06) for _ in range(TILE)]

    def paint(x, y):
        d = stripes[x] + (0.08 if x % 4 == 0 else 0) * -1
        return _vary(rng, (0.42 + d, 0.29 + d, 0.15 + d), 0.03)

    return paint


def _log_top(rng):
    def paint(x, y):
        r = math.hypot(x - 7.5, y - 7.5)
        if r > 7:
            return _vary(rng, (0.4, 0.27, 0.14), 0.03)
        ring = 0.06 if int(r) % 2 else 0
        return _vary(rng, (0.72 - ring, 0.56 - ring, 0.34 - ring), 0.03)

    return paint


def _leaves(rng):
    def paint(x, y):
        roll = rng.random()
        if roll < 0.12:
            return _vary(rng, (0.1, 0.3, 0.12), 0.03)
        if roll < 0.2:
            return _vary(rng, (0.32, 0.62, 0.28), 0.04)
        return _vary(rng, (0.2, 0.47, 0.2), 0.05)

    return paint


def _planks(rng):
    def paint(x, y):
        if y % 4 == 3:
            return _vary(rng, (0.38, 0.25, 0.13), 0.02)
        board = y // 4
        d = (board * 0.37 % 1 - 0.5) * 0.1
        return _vary(rng, (0.66 + d, 0.48 + d, 0.28 + d), 0.03)

    return paint


def _roof(rng):
    def paint(x, y):
        row = y // 4
        if y % 4 == 3 or (x + 2 * (row % 2)) % 4 == 0 and y % 4 == 0:
            return _vary(rng, (0.45, 0.1, 0.08), 0.02)
        return _vary(rng, (0.75, 0.2, 0.15), 0.05)

    return paint


def _painters(rng):
    return {
        "grass_top": _speckle(rng, (0.38, 0.68, 0.29), 0.06, (0.3, 0.58, 0.22), 0.2),
        "grass_side": _grass_side(rng),
        "dirt": _speckle(rng, (0.53, 0.38, 0.25), 0.05, (0.42, 0.29, 0.18), 0.15),
        "path": _speckle(rng, (0.66, 0.54, 0.36), 0.05, (0.52, 0.42, 0.28), 0.2),
        "stone": _speckle(rng, (0.6, 0.6, 0.62), 0.05, (0.5, 0.5, 0.52), 0.2),
        "castle": _bricks(rng, (0.74, 0.72, 0.68), (0.5, 0.48, 0.45)),
        "tower": _bricks(rng, (0.5, 0.5, 0.56), (0.3, 0.3, 0.34), height=4, width=6),
        "cobble": _cobble(rng),
        "log_side": _log_side(rng),
        "log_top": _log_top(rng),
        "leaves": _leaves(rng),
        "planks": _planks(rng),
        "roof": _roof(rng),
        "sand": _speckle(rng, (0.86, 0.8, 0.58), 0.04, (0.76, 0.7, 0.5), 0.15),
        "white": lambda x, y: (1.0, 1.0, 1.0),
        "gravel": _speckle(rng, (0.5, 0.48, 0.46), 0.1),
    }


def _nearest(tex):
    tex.setMagfilter(SamplerState.FT_nearest)
    tex.setMinfilter(SamplerState.FT_nearest)
    return tex


def make_atlas():
    rng = random.Random(42)
    img = PNMImage(TILE * COLUMNS, TILE * ROWS)
    painters = _painters(rng)
    for i, name in enumerate(TILES):
        ox, oy = (i % COLUMNS) * TILE, (i // COLUMNS) * TILE
        paint = painters[name]
        for y in range(TILE):
            for x in range(TILE):
                img.setXel(ox + x, oy + y, *paint(x, y))
    tex = Texture("atlas")
    tex.load(img)
    tex.setWrapU(SamplerState.WM_clamp)
    tex.setWrapV(SamplerState.WM_clamp)
    return _nearest(tex)


def make_water():
    rng = random.Random(9)
    img = PNMImage(TILE, TILE)
    for y in range(TILE):
        for x in range(TILE):
            wave = 0.04 * math.sin((x + y * 0.5) * 0.8)
            img.setXel(x, y, *_vary(rng, (0.2 + wave, 0.45 + wave, 0.75 + wave), 0.03))
    tex = Texture("water")
    tex.load(img)
    return _nearest(tex)


def tile_uv(name):
    """(u0, v0, u1, v1) of a tile; image row 0 is the top, which is v = 1."""
    i = TILES.index(name)
    col, row = i % COLUMNS, i // COLUMNS
    u0 = col / COLUMNS + INSET
    u1 = (col + 1) / COLUMNS - INSET
    v1 = 1 - row / ROWS - INSET * COLUMNS / ROWS
    v0 = 1 - (row + 1) / ROWS + INSET * COLUMNS / ROWS
    return u0, v0, u1, v1


PLANTS = ["tuft", "poppy", "dandelion", "cornflower"]


def _plant_pixels(rng, name):
    """RGBA rows for one 16x16 plant sprite; row 0 is the top."""
    px = [[None] * TILE for _ in range(TILE)]
    greens = [(0.3, 0.62, 0.22), (0.36, 0.7, 0.26), (0.24, 0.52, 0.18)]
    if name == "tuft":
        for x in range(1, TILE - 1):
            if rng.random() < 0.6:
                top = rng.randint(4, 12)
                lean = rng.choice((-1, 0, 1))
                for y in range(top, TILE):
                    xx = x + (lean if y < top + 3 else 0)
                    if 0 <= xx < TILE:
                        px[y][xx] = rng.choice(greens)
        return px
    petal = {
        "poppy": (0.9, 0.15, 0.12),
        "dandelion": (1.0, 0.85, 0.15),
        "cornflower": (0.35, 0.5, 1.0),
    }[name]
    for y in range(6, TILE):
        px[y][7] = greens[2]
    for y, x in ((10, 6), (11, 5), (12, 8), (13, 9)):
        px[y][x] = greens[0]
    for y in range(3, 7):
        for x in range(6, 9):
            px[y][x] = petal
    for y, x in ((2, 7), (4, 5), (4, 9), (7, 7)):
        px[y][x] = petal
    px[4][7] = (1.0, 0.95, 0.6) if name != "dandelion" else (0.9, 0.6, 0.1)
    return px


def make_plants():
    rng = random.Random(17)
    img = PNMImage(TILE * len(PLANTS), TILE, 4)
    img.fill(0, 0, 0)
    img.alphaFill(0)
    for i, name in enumerate(PLANTS):
        for y, row in enumerate(_plant_pixels(rng, name)):
            for x, colour in enumerate(row):
                if colour:
                    img.setXelA(i * TILE + x, y, *colour, 1.0)
    tex = Texture("plants")
    tex.load(img)
    tex.setWrapU(SamplerState.WM_clamp)
    tex.setWrapV(SamplerState.WM_clamp)
    return _nearest(tex)


def plant_uv(name):
    i = PLANTS.index(name)
    inset = 0.5 / (TILE * len(PLANTS))
    return i / len(PLANTS) + inset, 0.0, (i + 1) / len(PLANTS) - inset, 1.0
