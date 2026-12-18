import math

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import (
    TextNode,
    TextProperties,
    TextPropertiesManager,
    TransparencyAttrib,
)

from . import config as C
from .golem import Golem
from .horse import Horse
from .sfx import player_balance
from .voxels import BoxMesh

FIRST_REPEAT = 0.25
# the isometric camera looks north-east, so screen directions run diagonally across the grid
SCREEN_STEPS = [(1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1)]
DPAD_STEPS = {"up": (0, 1), "right": (1, 0), "down": (0, -1), "left": (-1, 0)}
REPEAT = 0.12
CAN_BUILD = (0.3, 1.0, 0.3, 0.35)
CANT_BUILD = (1.0, 0.2, 0.2, 0.35)


def _text_styles():
    manager = TextPropertiesManager.getGlobalPtr()
    for name, colour in (
        (
            ("dim", (0.55, 0.55, 0.6, 1)),
            ("gold", (1, 0.85, 0.25, 1)),
            ("ok", (1, 1, 1, 1)),
        )
        + tuple((a["name"], a["colour"]) for a in C.ARMOUR if a["colour"])
        + tuple((f"sword {s['name']}", s["colour"]) for s in C.SWORDS)
    ):
        props = TextProperties()
        props.setTextColor(colour)
        manager.setProperties(name, props)


def _style(name, text):
    return f"\1{name}\1{text}\2"


def cursor_model(color):
    m = BoxMesh()
    t = 0.12
    m.box((0, 0, 0), (1, t, 0.05), color)
    m.box((0, 1 - t, 0), (1, t, 0.05), color)
    m.box((0, 0, 0), (t, 1, 0.05), color)
    m.box((1 - t, 0, 0), (t, 1, 0.05), color)
    node = m.node_path("cursor")
    fill = BoxMesh()
    fill.box((t, t, 0), (1 - 2 * t, 1 - 2 * t, 0.02), (1, 1, 1, 1))
    fill_node = fill.node_path("cursor-fill")
    fill_node.reparentTo(node)
    node.setTransparency(TransparencyAttrib.MAlpha)
    node.setLightOff()
    node.setBin("fixed", 10)
    node.setDepthTest(False)
    node.setDepthWrite(False)
    return node, fill_node


class BuildCursor:
    def __init__(self, index, game, start):
        self.index = index
        self.x, self.y = start
        self.ready = False
        self.repeat = 0.0
        self.stick_held = False
        self.node, self.fill = cursor_model(C.PLAYER_COLORS[index])
        self.node.reparentTo(game.render)
        self.sfx = game.sfx

    def move(self, dx, dy):
        x = max(0, min(C.MAP_SIZE - 1, self.x + dx))
        y = max(0, min(C.MAP_SIZE - 1, self.y + dy))
        if (x, y) != (self.x, self.y):
            self.x, self.y = x, y
            self.sfx.play("tick", player_balance(self.index), vary=0)

    def update(self, dt, pad):
        for name, (dx, dy) in DPAD_STEPS.items():
            if pad.action_pressed(f"cursor {name}"):
                self.move(dx, dy)

        lx, ly = pad.left
        if abs(lx) > 0.5 or abs(ly) > 0.5:
            self.repeat -= dt
            if not self.stick_held or self.repeat <= 0:
                sector = round(math.atan2(ly, lx) / (math.pi / 4)) % 8
                self.move(*SCREEN_STEPS[sector])
                self.repeat = REPEAT if self.stick_held else FIRST_REPEAT
                self.stick_held = True
        else:
            self.stick_held = False


class BuildStage:
    def __init__(self, game):
        self.game = game
        self.world = game.world
        for golem in self.world.golems:
            golem.go_home()
        for horse in self.world.horses:
            horse.go_home()
        game.set_split_screen(False)
        _text_styles()
        self.flicked = [True, True]  # ignore a stick already held when the stage opens
        self.cursors = [
            BuildCursor(0, game, (C.CASTLE_MIN - 3, C.CASTLE_MIN + 1)),
            BuildCursor(1, game, (C.CASTLE_MAX + 3, C.CASTLE_MIN + 1)),
        ]

        self.title = OnscreenText(
            f"Wave {game.wave}: build your defences!",
            pos=(0, 0.9),
            scale=0.08,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 1),
        )
        self.help = OnscreenText(
            "Move: stick or d-pad     Right stick down: sell your sword back     View button: swap Blue and Red",
            pos=(0, -0.95),
            scale=0.05,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 1),
        )
        self.frames = []
        self.panels = []
        for i, (corner, x, align) in enumerate(
            (
                (game.a2dTopLeft, 0.06, TextNode.ALeft),
                (game.a2dTopRight, -0.06, TextNode.ARight),
            )
        ):
            left = 0.02 if i == 0 else -0.72
            frame = DirectFrame(
                parent=corner,
                frameColor=(0.05, 0.05, 0.1, 0.65),
                frameSize=(left, left + 0.7, -0.92, -0.03),
            )
            self.frames.append(frame)
            self.panels.append(
                OnscreenText(
                    "",
                    parent=corner,
                    pos=(x, -0.12),
                    scale=0.06,
                    align=align,
                    fg=C.PLAYER_COLORS[i],
                    shadow=(0, 0, 0, 1),
                    mayChange=True,
                )
            )
        self._place_cursors()

    def exit(self):
        for c in self.cursors:
            c.node.removeNode()
        for t in [self.title, self.help] + self.panels:
            t.destroy()
        for f in self.frames:
            f.destroy()

    def update(self, dt):
        if any(pad and pad.action_pressed("swap players") for pad in self.game.pads):
            self.game.swap_players()
            self.game.sfx.play("switch", vary=0)
        pads = self.game.pads
        for i, (cursor, pad) in enumerate(zip(self.cursors, pads)):
            if pad is None:
                continue
            if pad.action_pressed("ready"):
                cursor.ready = not cursor.ready
                self.game.sfx.play(
                    "ready" if cursor.ready else "unready", player_balance(i), vary=0
                )
            if cursor.ready:
                continue
            cursor.update(dt, pad)
            if pad.action_pressed("build wall"):
                self._build(i, cursor, "wall")
            if pad.action_pressed("build tower"):
                if self._own_tower(i, cursor):
                    self._set_on_fire(i, cursor)
                else:
                    self._build(i, cursor, "tower")
            if pad.action_pressed("build golem"):
                self._build_golem(i, cursor)
            if pad.action_pressed("build horse"):
                self._build_horse(i, cursor)
            if pad.action_pressed("remove"):
                self._remove(i, cursor)
            if pad.action_pressed("better armour"):
                self._change_armour(i, 1)
            if pad.action_pressed("cheaper armour"):
                self._change_armour(i, -1)
            # a flick of the right stick, the build stage's only free control
            flick = 1 if pad.right[1] > 0.6 else -1 if pad.right[1] < -0.6 else 0
            if flick and not self.flicked[i]:
                self._change_sword(i, flick)
            self.flicked[i] = flick != 0

        self._place_cursors()
        self._refresh_panels()

        playing = [c for c, pad in zip(self.cursors, pads) if pad is not None]
        if playing and all(c.ready for c in playing):
            self.game.start_fight()

    def _build(self, i, cursor, kind):
        cost = C.ITEMS[kind]["cost"]
        if self.world.can_build(cursor.x, cursor.y) and self.game.coins[i] >= cost:
            self.game.coins[i] -= cost
            self.world.place(cursor.x, cursor.y, kind, i)
            self.game.sfx.play("place", player_balance(i))
        else:
            self.game.sfx.play("nope", player_balance(i), vary=0)

    def _own_tower(self, i, cursor):
        item = self.world.items.get((cursor.x, cursor.y))
        return item is not None and item.owner == i and item.kind == "tower"

    def _set_on_fire(self, i, cursor):
        if self.game.coins[i] < C.FIRE_UPGRADE_COST:
            self.game.sfx.play("nope", player_balance(i), vary=0)
            return
        self.game.coins[i] -= C.FIRE_UPGRADE_COST
        self.world.remove(cursor.x, cursor.y)
        self.world.place(cursor.x, cursor.y, "fire tower", i)
        self.game.sfx.play("fwoosh", player_balance(i))

    def _build_golem(self, i, cursor):
        if (
            self.world.can_build(cursor.x, cursor.y)
            and self.game.coins[i] >= C.GOLEM_COST
        ):
            self.game.coins[i] -= C.GOLEM_COST
            self.world.golems.append(Golem(self.world.root, cursor.x, cursor.y, i))
            self.game.sfx.play("clang", player_balance(i), rate=0.6)
        else:
            self.game.sfx.play("nope", player_balance(i), vary=0)

    def _horse(self, i):
        return next((h for h in self.world.horses if h.owner == i), None)

    def _build_horse(self, i, cursor):
        if (
            self._horse(i) is None
            and self.world.can_build(cursor.x, cursor.y)
            and self.game.coins[i] >= C.HORSE_COST
        ):
            self.game.coins[i] -= C.HORSE_COST
            self.world.horses.append(Horse(self.world.root, cursor.x, cursor.y, i))
            self.game.sfx.play("place", player_balance(i))
        else:
            self.game.sfx.play("nope", player_balance(i), vary=0)

    def _remove(self, i, cursor):
        horse = self._horse(i)
        if horse and horse.home == (cursor.x, cursor.y):
            self.game.coins[i] += C.HORSE_COST
            self.world.horses.remove(horse)
            horse.remove()
            self.game.sfx.play("remove", player_balance(i))
            return
        golem = next(
            (g for g in self.world.golems if g.home == (cursor.x, cursor.y)), None
        )
        if golem and golem.owner == i:
            # a worn golem is worth less, so selling and rebuying can't repair it
            self.game.coins[i] += round(C.GOLEM_COST * golem.hp / C.GOLEM_KILLS)
            self.world.golems.remove(golem)
            golem.remove()
            self.game.sfx.play("remove", player_balance(i))
            return
        item = self.world.items.get((cursor.x, cursor.y))
        if item and item.owner == i:
            self.world.remove(cursor.x, cursor.y)
            self.game.coins[i] += C.ITEMS[item.kind]["cost"]
            self.game.sfx.play("remove", player_balance(i))
        else:
            self.game.sfx.play("nope", player_balance(i), vary=0)

    def _change_armour(self, i, step):
        """Steps one kind up or down, paying or refunding the difference in price."""
        now = self.game.armour[i]
        new = now + step
        if not 0 <= new < len(C.ARMOUR):
            self.game.sfx.play("nope", player_balance(i), vary=0)
            return
        price = C.ARMOUR[new]["cost"] - C.ARMOUR[now]["cost"]
        if price > self.game.coins[i]:
            self.game.sfx.play("nope", player_balance(i), vary=0)
            return
        self.game.coins[i] -= price
        self.game.armour[i] = new
        self.game.sfx.play("clang" if step > 0 else "remove", player_balance(i))

    def _change_sword(self, i, step):
        now = self.game.sword[i]
        new = now + step
        price = (
            C.SWORDS[new]["cost"] - C.SWORDS[now]["cost"]
            if 0 <= new < len(C.SWORDS)
            else 0
        )
        if not 0 <= new < len(C.SWORDS) or price > self.game.coins[i]:
            self.game.sfx.play("nope", player_balance(i), vary=0)
            return
        self.game.coins[i] -= price
        self.game.sword[i] = new
        self.game.sfx.play("swish" if step > 0 else "remove", player_balance(i))

    def _place_cursors(self):
        same = (
            self.cursors[0].x == self.cursors[1].x
            and self.cursors[0].y == self.cursors[1].y
        )
        for c in self.cursors:
            nudge = (0.08 if c.index else -0.08) if same else 0
            c.node.setPos(c.x + nudge, c.y + nudge, self.world.height(c.x, c.y) + 0.1)
            c.node.setAlphaScale(0.35 if c.ready else 1.0)
            ok = (
                self.world.can_build(c.x, c.y)
                and self.game.coins[c.index] >= C.ITEMS["wall"]["cost"]
            )
            c.fill.setColor(CAN_BUILD if ok else CANT_BUILD)

    def _refresh_panels(self):
        for i, panel in enumerate(self.panels):
            name = C.PLAYER_NAMES[i].upper()
            if self.game.pads[i] is None:
                panel.setText(f"{name}\n\nConnect a\ncontroller")
                continue
            coins = self.game.coins[i]
            level = self.game.armour[i]
            armour = C.ARMOUR[level]
            sword = C.SWORDS[self.game.sword[i]]
            lines = [
                name,
                _style("gold", f"Coins: {coins}"),
                _style(armour["name"], f"{armour['name']} armour")
                if level
                else _style("dim", armour["name"]),
                _style(f"sword {sword['name']}", f"{sword['name']} sword"),
            ]
            for button, kind in (("A", "wall"), ("X", "tower")):
                item = C.ITEMS[kind]
                style = "ok" if coins >= item["cost"] else "dim"
                text = f"{button}  {item['name']}  ({item['cost']})"
                if kind == "tower" and self._own_tower(i, self.cursors[i]):
                    style = "ok" if coins >= C.FIRE_UPGRADE_COST else "dim"
                    text = f"X  Set on fire!  ({C.FIRE_UPGRADE_COST})"
                lines.append(_style(style, text))
            style = "ok" if coins >= C.GOLEM_COST else "dim"
            lines.append(_style(style, f"RT  Iron golem  ({C.GOLEM_COST})"))
            if self._horse(i):
                lines.append(_style("gold", "Horse and spear!"))
            else:
                style = "ok" if coins >= C.HORSE_COST else "dim"
                lines.append(_style(style, f"LT  Horse  ({C.HORSE_COST})"))
            lines.append(_style("ok", "B  Remove"))
            if level + 1 < len(C.ARMOUR):
                better = C.ARMOUR[level + 1]
                price = better["cost"] - armour["cost"]
                style = "ok" if coins >= price else "dim"
                lines.append(_style(style, f"RB  {better['name']}  ({price})"))
            else:
                lines.append(_style("gold", "Best armour!"))
            lines.append(_style("ok", "LB  Sell back") if level else "")
            if self.game.sword[i] + 1 < len(C.SWORDS):
                better = C.SWORDS[self.game.sword[i] + 1]
                price = better["cost"] - sword["cost"]
                style = "ok" if coins >= price else "dim"
                lines.append(_style(style, f"R-stick {better['name']} sword ({price})"))
            else:
                lines.append(_style("gold", "Best sword!"))
            ready = self.cursors[i].ready
            lines.append(
                _style("gold", "READY!") if ready else _style("ok", "Y  when ready")
            )
            panel.setText("\n".join(lines))
