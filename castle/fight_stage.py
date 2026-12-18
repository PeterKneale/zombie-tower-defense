import math
import random

from direct.gui.DirectGui import DirectWaitBar
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import BitMask32, Vec3

from . import config as C
from .goblins import Goblin, Poof
from .hud import BossBar, PlayerHud
from .minimap import MiniMap
from .rig import Rig
from .sfx import player_balance
from .voxels import BoxMesh, box_model
from .world import is_border

RADIUS = 0.3
GREY_SMOKE = (0.7, 0.7, 0.7, 1)
GREEN_SMOKE = (0.4, 0.9, 0.3, 1)
ZOMBIE_SMOKE = (0.55, 0.7, 0.6, 1)
POPUP_LIFE = 0.9
SWING_TIME = 0.28
DRAW_TIME = 0.25
WEAPON_NAMES = {"crossbow": "Crossbow", "sword": "Sword"}


def player_model(color, armour=None):
    r = Rig("player")
    dark = (color[0] * 0.5, color[1] * 0.5, color[2] * 0.5, 1)
    skin = (0.95, 0.8, 0.65, 1)
    b = r.body
    b.box((-0.3, -0.15, 0.8), (0.6, 0.3, 0.7), color)
    b.box((-0.31, -0.16, 0.8), (0.62, 0.32, 0.1), (0.3, 0.2, 0.1, 1))
    b.box((-0.22, -0.22, 1.5), (0.44, 0.44, 0.44), skin)
    b.box((-0.23, -0.23, 1.82), (0.46, 0.46, 0.14), (0.35, 0.22, 0.1, 1))
    b.box((-0.14, 0.22, 1.66), (0.08, 0.02, 0.08), (0.1, 0.1, 0.2, 1))
    b.box((0.06, 0.22, 1.66), (0.08, 0.02, 0.08), (0.1, 0.1, 0.2, 1))
    legs, arms = [], []
    if armour:
        trim = (armour[0] * 0.7, armour[1] * 0.7, armour[2] * 0.7, 1)
        b.box((-0.25, -0.25, 1.84), (0.5, 0.5, 0.15), armour)
        b.box((-0.25, 0.2, 1.78), (0.5, 0.05, 0.06), trim)
        b.box((-0.25, -0.25, 1.5), (0.5, 0.05, 0.34), armour)
        b.box((-0.25, -0.25, 1.56), (0.05, 0.5, 0.28), armour)
        b.box((0.2, -0.25, 1.56), (0.05, 0.5, 0.28), armour)
        b.box((-0.33, -0.18, 0.92), (0.66, 0.36, 0.56), armour)
        # team colour badge front and back, so you can still tell who's who
        b.box((-0.1, 0.18, 1.1), (0.2, 0.02, 0.22), color)
        b.box((-0.1, -0.2, 1.1), (0.2, 0.02, 0.22), color)
        legs = [
            ((-0.13, -0.14, -0.6), (0.26, 0.28, 0.45), armour),
            ((-0.13, -0.15, -0.8), (0.26, 0.3, 0.2), trim),
        ]
        arms = [((-0.11, -0.11, -0.28), (0.22, 0.22, 0.32), armour)]
    for side in (-1, 1):
        name = "l" if side < 0 else "r"
        r.limb(
            f"leg_{name}",
            (0.14 * side, 0, 0.8),
            [((-0.11, -0.12, -0.8), (0.22, 0.24, 0.8), dark)] + legs,
        )
        r.limb(
            f"arm_{name}",
            (0.38 * side, 0, 1.45),
            [((-0.08, -0.08, -0.62), (0.16, 0.16, 0.62), color)] + arms,
        )
    return r.finish()


def crossbow_model():
    m = BoxMesh()
    wood = (0.45, 0.28, 0.12, 1)
    m.box((-0.04, -0.1, -0.04), (0.08, 0.6, 0.08), wood)
    m.box((-0.3, 0.4, -0.02), (0.6, 0.05, 0.05), wood)
    m.box((-0.3, 0.38, -0.01), (0.6, 0.02, 0.02), (0.9, 0.9, 0.9, 1))
    return m.node_path("crossbow")


def sword_model():
    m = BoxMesh()
    steel = (0.85, 0.87, 0.92, 1)
    m.box((-0.035, -0.012, 0.12), (0.07, 0.024, 0.62), steel)
    m.box((-0.02, -0.016, 0.12), (0.04, 0.032, 0.6), (0.65, 0.68, 0.75, 1))
    m.box((-0.022, -0.01, 0.74), (0.044, 0.02, 0.05), steel)
    m.box((-0.13, -0.04, 0.08), (0.26, 0.08, 0.05), (0.95, 0.75, 0.2, 1))
    m.box((-0.025, -0.025, -0.06), (0.05, 0.05, 0.15), (0.35, 0.2, 0.1, 1))
    m.box((-0.04, -0.04, -0.1), (0.08, 0.08, 0.05), (0.95, 0.75, 0.2, 1))
    return m.node_path("sword")


class Player:
    def __init__(self, index, game, start):
        self.index = index
        self.game = game
        self.start = Vec3(start)
        self.pos = Vec3(start)
        self.vz = 0.0
        self.yaw = 0.0
        self.pitch = -5.0
        self.cooldown = 0.0
        self.cam = game.fight_cams[index]
        self.armour = C.ARMOUR[game.armour[index]]
        self.shields = self.armour["shields"]
        self.rig = player_model(C.PLAYER_COLORS[index], self.armour["colour"])
        self.body = self.rig.root
        self.body.reparentTo(game.render)
        self.stride = 0.0
        self.shake = 0.0
        self.hearts = C.PLAYER_HEARTS
        self.knocked = 0.0
        self.hurt_flash = 0.0
        self.push = Vec3(0, 0, 0)
        self.body.hide(BitMask32.bit(index + 1))
        self.weapon = "crossbow"
        self.swing = 0.0
        self.draw = 0.0
        self.held = self.cam.attachNewNode("held")
        self.crossbow = crossbow_model()
        self.crossbow.reparentTo(self.held)
        self.crossbow.setPos(0.22, 0.45, -0.22)
        self.sword = self.held.attachNewNode("sword-pivot")
        self.sword.setPos(0.3, 0.75, -0.48)
        self.sword.setScale(0.8)
        sword_model().reparentTo(self.sword)
        self.sword.hide()
        hand = self.rig.limbs["arm_r"]
        self.hand_crossbow = crossbow_model()
        self.hand_crossbow.reparentTo(hand)
        self.hand_crossbow.setPos(0, -0.1, -0.6)
        self.hand_sword = sword_model()
        self.hand_sword.reparentTo(hand)
        self.hand_sword.setPos(0, 0, -0.6)
        self.hand_sword.setP(-90)
        self.hand_sword.hide()
        self._place()

    def destroy(self):
        self.body.removeNode()
        self.held.removeNode()

    @property
    def alive(self):
        return self.knocked <= 0

    def hurt(self, amount, source, sfx):
        if not self.alive:
            return
        blocked = min(self.shields, amount)
        self.shields -= blocked
        amount -= blocked
        self.hearts = max(0, self.hearts - amount)
        if amount:
            self.hurt_flash = 0.5
        self.shake = max(self.shake, 0.15)
        away = self.pos - source
        away.z = 0
        if away.length() > 1e-4:
            away.normalize()
            self.push = away * 7
            self.vz = max(self.vz, 3.5)
        sfx.play("hurt" if amount else "clang", player_balance(self.index))
        if self.hearts == 0:
            self.knocked = C.RESPAWN_TIME
            self.body.hide()
            sfx.play("lose", player_balance(self.index), volume=0.5, rate=1.6)

    def update(self, dt, pad, world, stage):
        self.cooldown = max(0.0, self.cooldown - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        if self.knocked > 0:
            self.knocked -= dt
            if self.knocked <= 0:
                self.hearts = C.PLAYER_HEARTS
                self.shields = self.armour["shields"]
                self.pos = Vec3(self.start)
                self.vz = 0.0
                self.body.show()
                self.body.hide(BitMask32.bit(self.index + 1))
            self._place()
            return
        if self.push.length() > 0.05:
            self._try_move(world, self.push.x * dt, 0)
            self._try_move(world, 0, self.push.y * dt)
            self.push *= max(0.0, 1 - 6 * dt)
        if pad:
            rx, ry = pad.right
            self.yaw -= rx * C.TURN_SPEED * dt
            self.pitch = max(-80.0, min(80.0, self.pitch + ry * C.PITCH_SPEED * dt))

            lx, ly = pad.left
            h = math.radians(self.yaw)
            fwd = Vec3(-math.sin(h), math.cos(h), 0)
            right = Vec3(math.cos(h), math.sin(h), 0)
            move = (fwd * ly + right * lx) * C.WALK_SPEED * dt
            before = Vec3(self.pos)
            self._try_move(world, move.x, 0)
            self._try_move(world, 0, move.y)
            walked = (self.pos - before).length()
            if walked > 1e-4:
                self.stride += walked * 3.2
                self.rig.walk(self.stride, legs=40, arms=35)
            else:
                self.rig.stand()

            if pad.action_pressed("back to castle"):
                self.pos = Vec3(self.start)
                self.vz = 0.0
                stage.game.sfx.play("remove", player_balance(self.index))
            if pad.action_pressed("jump") and self._on_ground(world):
                self.vz = C.JUMP_SPEED
                stage.game.sfx.play("jump", player_balance(self.index))
            if pad.action_pressed("switch weapon"):
                self._switch(stage)
            if pad.action_held("fire") and self.cooldown == 0:
                if self.weapon == "sword":
                    self.cooldown = C.SWORD_COOLDOWN
                    self.swing = SWING_TIME
                    stage.slash(self)
                else:
                    self.cooldown = C.FIRE_COOLDOWN
                    stage.fire(self)
        self._animate_weapon(dt)

        # find the floor before falling, so a fast landing can't skip past it
        ground = self._ground(world)
        self.vz -= C.GRAVITY * dt
        self.pos.z += self.vz * dt
        if self.pos.z <= ground:
            self.pos.z = ground
            self.vz = 0.0
        if self.pos.z < -1:
            self.pos = Vec3(self.start)
            self.vz = 0.0
        self._place()

    def _switch(self, stage):
        self.weapon = "sword" if self.weapon == "crossbow" else "crossbow"
        sword = self.weapon == "sword"
        for node, show in (
            (self.sword, sword),
            (self.hand_sword, sword),
            (self.crossbow, not sword),
            (self.hand_crossbow, not sword),
        ):
            node.show() if show else node.hide()
        self.draw = DRAW_TIME
        self.swing = 0.0
        self.cooldown = max(self.cooldown, DRAW_TIME * 0.8)
        stage.game.sfx.play("switch", player_balance(self.index))
        stage.show_weapon(self)

    def _animate_weapon(self, dt):
        self.draw = max(0.0, self.draw - dt)
        self.held.setZ(-0.5 * self.draw / DRAW_TIME)
        if self.weapon != "sword":
            return
        self.swing = max(0.0, self.swing - dt)
        if self.swing > 0:
            t = 1 - self.swing / SWING_TIME
            e = t * t * (3 - 2 * t)
            self.sword.setHpr(
                70 - 140 * e, -20 + 50 * math.sin(math.pi * t), 55 - 110 * e
            )
            self.rig.limbs["arm_r"].setP(70 + 40 * math.sin(math.pi * t))
            self.rig.limbs["arm_r"].setR(-40 + 80 * e)
        else:
            self.sword.setHpr(-10, -40, -25)
            self.rig.limbs["arm_r"].setR(0)

    def _place(self):
        jolt = Vec3(0, 0, 0)
        if self.shake > 0:
            self.shake = max(0.0, self.shake - 1 / 60)
            a = self.shake * 0.5
            jolt = Vec3(
                random.uniform(-a, a), random.uniform(-a, a), random.uniform(-a, a)
            )
        self.cam.setPos(Vec3(self.pos.x, self.pos.y, self.pos.z + C.EYE_HEIGHT) + jolt)
        self.cam.setHpr(self.yaw, self.pitch, 0)
        self.body.setPos(self.pos)
        self.body.setH(self.yaw)

    def _corners(self, x, y):
        return [
            (x + dx, y + dy) for dx in (-RADIUS, RADIUS) for dy in (-RADIUS, RADIUS)
        ]

    def _try_move(self, world, dx, dy):
        nx, ny = self.pos.x + dx, self.pos.y + dy
        if all(
            world.height_at(cx, cy) <= self.pos.z + 0.05
            for cx, cy in self._corners(nx, ny)
        ):
            self.pos.x, self.pos.y = nx, ny

    def _ground(self, world):
        heights = [
            world.height_at(cx, cy) for cx, cy in self._corners(self.pos.x, self.pos.y)
        ]
        return max((h for h in heights if h <= self.pos.z + 0.05), default=self.pos.z)

    def _on_ground(self, world):
        return abs(self.pos.z - self._ground(world)) < 0.01 and self.vz <= 0


class Bolt:
    LIFE = 2.0

    def __init__(self, parent, pos, direction, owner, ignore_cell=None):
        self.pos = Vec3(pos)
        self.vel = direction * C.BOLT_SPEED
        self.owner = owner
        self.ignore_cell = ignore_cell
        self.age = 0.0
        m = BoxMesh()
        m.box((-0.025, -0.25, -0.025), (0.05, 0.5, 0.05), (0.4, 0.26, 0.12, 1))
        m.box((-0.04, 0.22, -0.04), (0.08, 0.1, 0.08), (0.75, 0.75, 0.8, 1))
        m.box((-0.07, -0.27, -0.01), (0.14, 0.12, 0.02), C.PLAYER_COLORS[owner])
        m.box((-0.01, -0.27, -0.07), (0.02, 0.12, 0.14), C.PLAYER_COLORS[owner])
        self.node = m.node_path("bolt")
        self.node.reparentTo(parent)
        self.node.setPos(self.pos)
        self.node.lookAt(self.pos + direction)


class FightStage:
    def __init__(self, game):
        self.game = game
        self.world = game.world
        self.goblins = []
        self.bolts = []
        self.poofs = []
        self.to_spawn = game.wave_size()
        self.earned = [0, 0]
        self.popups = []
        self.tower_timers = {}
        self.spawn_timer = C.FIRST_SPAWN_DELAY
        self.castle_hp = C.CASTLE_HP
        self.result = None

        roof = C.CASTLE_HEIGHT
        starts = [
            Vec3(C.CASTLE_MIN + 1.5, C.CASTLE_MIN + 2.0, roof),
            Vec3(C.CASTLE_MAX - 0.5, C.CASTLE_MIN + 2.0, roof),
        ]
        game.set_split_screen(True)
        self.players = [Player(i, game, starts[i]) for i in range(2)]
        self.players[0].yaw = 90
        self.players[1].yaw = -90
        for p in self.players:
            p._place()

        self.ui = []
        # one anchor per player's half, kept centred on that half every frame
        self.anchors = [game.aspect2d.attachNewNode(f"half-{i}") for i in range(2)]
        self._layout()
        for i in range(2):
            self.ui.append(
                OnscreenText(
                    "+",
                    parent=self.anchors[i],
                    pos=(0, -0.03),
                    scale=0.12,
                    fg=(1, 1, 1, 1),
                    shadow=(0, 0, 0, 1),
                )
            )
            self.ui.append(
                OnscreenText(
                    C.PLAYER_NAMES[i],
                    parent=self.anchors[i],
                    pos=(0, 0.88),
                    scale=0.07,
                    fg=C.PLAYER_COLORS[i],
                    shadow=(0, 0, 0, 1),
                )
            )
        self.divider = box_model((0.01, 1, 2), (0, 0, 0, 1))
        self.divider.reparentTo(game.aspect2d)
        self.health_bar = DirectWaitBar(
            range=C.CASTLE_HP,
            value=self.castle_hp,
            pos=(0, 0, 0.93),
            scale=(0.5, 1, 0.5),
            barColor=(0.3, 0.85, 0.3, 1),
            frameColor=(0.2, 0.2, 0.2, 0.8),
        )
        self.coin_labels = []
        for i in range(2):
            label = OnscreenText(
                "",
                parent=self.anchors[i],
                pos=(0, 0.8),
                scale=0.06,
                fg=(1, 0.85, 0.25, 1),
                shadow=(0, 0, 0, 1),
                mayChange=True,
            )
            self.coin_labels.append(label)
            self.ui.append(label)
        self.ui.append(
            OnscreenText(
                f"Wave {game.wave}",
                pos=(0, -0.87),
                scale=0.055,
                fg=(1, 1, 1, 1),
                shadow=(0, 0, 0, 1),
            )
        )
        self.castle_label = OnscreenText(
            "Castle", pos=(0, 0.83), scale=0.05, fg=(1, 1, 1, 1), shadow=(0, 0, 0, 1)
        )
        self.ui.append(
            OnscreenText(
                "Left stick: walk   Right stick: look   A: jump   RT: fire or swing   X: crossbow / sword   Y: back to castle",
                pos=(0, -0.95),
                scale=0.045,
                fg=(1, 1, 1, 1),
                shadow=(0, 0, 0, 1),
            )
        )
        self.goblin_label = OnscreenText(
            "", pos=(0, 0.75), scale=0.06, fg=(1, 1, 1, 1), shadow=(0, 0, 0, 1)
        )
        self.banner = OnscreenText(
            "Here come the baddies!",
            pos=(0, 0.3),
            scale=0.12,
            fg=(1, 0.9, 0.3, 1),
            shadow=(0, 0, 0, 1),
        )
        self.banner_time = 2.5
        self.weapon_labels = []
        for i in range(2):
            label = OnscreenText(
                "",
                parent=self.anchors[i],
                pos=(0, -0.8),
                scale=0.06,
                fg=(1, 1, 1, 1),
                shadow=(0, 0, 0, 1),
            )
            self.weapon_labels.append(label)
            self.ui.append(label)
        for p in self.players:
            self.show_weapon(p)
        self.huds = [PlayerHud(i, game, self.anchors[i]) for i in range(2)]
        self.boss_bar = BossBar(game)
        self.minimap = MiniMap(game.aspect2d)
        self.boss = None
        self.boss_due = True
        game.sfx.play("horn", vary=0)

    def exit(self):
        for p in self.players:
            p.destroy()
        for g in self.goblins:
            g.remove()
        for b in self.bolts:
            b.node.removeNode()
        for pf in self.poofs:
            pf.update(Poof.LIFE)
        for t, _, _ in self.popups:
            t.destroy()
        for t in self.ui + [self.castle_label, self.goblin_label, self.banner]:
            t.destroy()
        self.health_bar.destroy()
        for hud in self.huds:
            hud.destroy()
        self.boss_bar.destroy()
        self.minimap.destroy()
        self.divider.removeNode()
        for anchor in self.anchors:
            anchor.removeNode()
        self.game.set_split_screen(False)

    def fire(self, player):
        cam = player.cam
        q = cam.getQuat(self.game.render)
        direction = q.getForward()
        start = cam.getPos(self.game.render) + direction * 0.6 - q.getUp() * 0.12
        self.bolts.append(Bolt(self.game.render, start, direction, player.index))
        self.game.sfx.play("fire", player_balance(player.index))

    def show_weapon(self, player):
        other = "sword" if player.weapon == "crossbow" else "crossbow"
        self.weapon_labels[player.index].setText(
            f"{WEAPON_NAMES[player.weapon]}   (X: {WEAPON_NAMES[other].lower()})"
        )

    def slash(self, player):
        h = math.radians(player.yaw)
        fwd = Vec3(-math.sin(h), math.cos(h), 0)
        self.game.sfx.play("swish", player_balance(player.index))
        for g in list(self.goblins):
            if not g.alive:
                continue
            d = g.pos - player.pos
            d.z = 0
            dist = d.length()
            if dist - g.radius > C.SWORD_REACH:
                continue
            if dist > 0.3:
                d /= dist
                if (
                    math.degrees(math.acos(max(-1.0, min(1.0, d.dot(fwd)))))
                    > C.SWORD_ARC
                ):
                    continue
            # only reaches baddies level with you: not goblins far below a wall top
            if g.pos.z + g.height < player.pos.z - 0.3 or g.pos.z > player.pos.z + 2.2:
                continue
            if g.boss:
                self.game.sfx.play("clang", player_balance(player.index))
            self._damage(
                g, player.index, C.SWORD_DAMAGE, g.pos + Vec3(0, 0, g.height * 0.6)
            )
        self.goblins = [g for g in self.goblins if g.alive]

    def update(self, dt):
        if self.result:
            if any(pad and pad.action_pressed("play again") for pad in self.game.pads):
                if self.result == "won":
                    self.game.next_wave()
                else:
                    self.game.retry(self.earned)
            return

        if self.banner_time > 0:
            self.banner_time -= dt
            if self.banner_time <= 0:
                self.banner.hide()

        self._layout()
        for p, pad in zip(self.players, self.game.pads):
            p.update(dt, pad, self.world, self)
        for hud, p in zip(self.huds, self.players):
            hud.update(p)
        self.minimap.update(self.world, self.players, self.goblins)

        self._spawn(dt)
        self._update_towers(dt)
        self._update_goblins(dt)
        self._update_bolts(dt)
        self._update_popups(dt)
        for i, label in enumerate(self.coin_labels):
            label.setText(f"Coins: {self.game.coins[i]}")
        self.poofs = [pf for pf in self.poofs if pf.update(dt)]

        if self.boss and self.boss.alive:
            self.boss_bar.update(self.boss)
        elif self.boss:
            self.boss_bar.hide()
            self.boss = None
        alive = len(self.goblins) + self.to_spawn + (1 if self.boss_due else 0)
        self.goblin_label.setText(f"Baddies left: {alive}")
        self.health_bar["value"] = self.castle_hp
        if self.castle_hp <= 0:
            self._finish(False)
        elif alive == 0:
            self._finish(True)

    def _damage(self, g, owner, amount, pos):
        self.game.particles.sparks(pos)
        if not g.hit(amount):
            self.game.sfx.play("hit", player_balance(owner))
            return
        zombie = g.kind == "zombie"
        self.poofs.append(
            Poof(
                self.game.render,
                g.pos,
                ZOMBIE_SMOKE if zombie else GREEN_SMOKE,
            )
        )
        if g.boss:
            for _ in range(3):
                self.poofs.append(
                    Poof(
                        self.game.render,
                        g.pos,
                        (1.0, 0.8, 0.2, 1),
                        count=14,
                    )
                )
            self.game.sfx.play("boom", rate=0.7, vary=0)
            self.game.sfx.play("win", rate=1.3, vary=0)
            self._announce("The Zombie King is defeated!", colour=(0.5, 1, 0.5, 1))
        self.game.particles.burst(
            g.pos + Vec3(0, 0, g.height * 0.6),
            30 if g.boss else 10,
            4.0,
            0.9,
            [(1, 0.95, 0.4, 1), (1, 0.75, 0.1, 1), (0.8, 0.5, 0, 0)],
            0.08,
            gravity=9,
        )
        g.remove()
        self.game.sfx.play("poof", player_balance(owner), rate=0.7 if zombie else 1.0)
        self._reward(owner, g.reward)

    def _stomp(self, boss, size):
        self.game.shockwaves.spawn(boss.pos, size)
        for _ in range(4):
            self.game.particles.dust(boss.pos)

    def _layout(self):
        a = self.game.getAspectRatio()
        fit = min(1.0, (a / 2) / 0.8)
        for i, anchor in enumerate(self.anchors):
            anchor.setX(-a / 2 if i == 0 else a / 2)
            anchor.setScale(fit)

    def _announce(self, text, seconds=2.5, colour=(1, 0.9, 0.3, 1)):
        self.banner.setText(text)
        self.banner.setFg(colour)
        self.banner.show()
        self.banner_time = seconds

    def _spawn_boss(self):
        self.boss_due = False
        x, y = random.choice(
            [(x, 0) for x in range(C.MAP_SIZE)]
            + [(x, C.MAP_SIZE - 1) for x in range(C.MAP_SIZE)]
        )
        hp = C.BOSS_HP + C.BOSS_HP_GROWTH * (self.game.wave - 1)
        self.boss = Goblin(self.game.render, x, y, "boss", hp=hp)
        self.goblins.append(self.boss)
        self.boss_bar.show(self.boss)
        self._announce("The ZOMBIE KING is coming!", colour=(1, 0.35, 0.3, 1))
        self.game.sfx.play("groan", volume=1.5, rate=0.55, vary=0)
        self.game.sfx.play("horn", rate=0.7, vary=0)

    def _spawn(self, dt):
        if self.boss_due and self.to_spawn <= self.game.wave_size() // 2:
            self._spawn_boss()
        if self.to_spawn <= 0:
            return
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return
        self.spawn_timer = C.SPAWN_INTERVAL
        self.to_spawn -= 1
        edge = [
            (x, y)
            for x in range(C.MAP_SIZE)
            for y in range(C.MAP_SIZE)
            if is_border(x, y)
        ]
        x, y = random.choice(edge)
        kind = "zombie" if random.random() < C.ZOMBIE_SHARE else "goblin"
        self.goblins.append(Goblin(self.game.render, x, y, kind))
        if kind == "zombie":
            self.game.sfx.play("groan")

    def _update_towers(self, dt):
        towers = {
            cell: item
            for cell, item in self.world.items.items()
            if item.kind == "tower"
        }
        for cell in list(self.tower_timers):
            if cell not in towers:
                del self.tower_timers[cell]
        for cell, item in towers.items():
            timer = self.tower_timers.get(cell, random.uniform(0, C.TOWER_RELOAD)) - dt
            self.tower_timers[cell] = timer
            if timer > 0:
                continue
            top = Vec3(cell[0] + 0.5, cell[1] + 0.5, C.ITEMS["tower"]["height"] + 0.4)
            in_range = [
                g
                for g in self.goblins
                if g.alive
                and 1.0 < (g.pos - Vec3(top.x, top.y, 0)).length() <= C.TOWER_RANGE
            ]
            if not in_range:
                continue
            target = min(
                in_range, key=lambda g: (g.pos - Vec3(top.x, top.y, 0)).length()
            )
            aim = target.pos + Vec3(0, 0, target.height * 0.5) - top
            aim.normalize()
            self.bolts.append(
                Bolt(self.game.render, top, aim, item.owner, ignore_cell=cell)
            )
            self.tower_timers[cell] = C.TOWER_RELOAD
            self.game.sfx.play("fire", volume=0.35, rate=0.8)

    def _reward(self, owner, amount):
        self.game.coins[owner] += amount
        self.earned[owner] += amount
        self.game.sfx.play("coin", player_balance(owner), vary=0)
        text = OnscreenText(
            f"+{amount}",
            parent=self.anchors[owner],
            pos=(0.12, 0.05),
            scale=0.09,
            fg=(1, 0.85, 0.25, 1),
            shadow=(0, 0, 0, 1),
        )
        self.popups.append((text, 0.12, 0.0))

    def _update_popups(self, dt):
        keep = []
        for text, x, age in self.popups:
            age += dt
            if age >= POPUP_LIFE:
                text.destroy()
                continue
            text.setTextPos(x, 0.05 + age * 0.3)
            text.setAlphaScale(1 - age / POPUP_LIFE)
            keep.append((text, x, age))
        self.popups = keep

    def _update_goblins(self, dt):
        events = []
        fx = self.game.particles
        for g in self.goblins:
            before = Vec3(g.pos)
            g.update(dt, self.world, events, self.players)
            if g.pos != before and random.random() < dt * (9 if g.boss else 2.5):
                fx.dust(g.pos)
        for kind, what in events:
            if kind == "spotted":
                player, baddie = what
                self.game.sfx.play(
                    "groan",
                    balance=player_balance(player.index),
                    volume=0.8,
                    rate=1.6 if baddie.kind == "goblin" else 1.0,
                )
                continue
            if kind == "hurt":
                player, baddie = what
                player.hurt(baddie.spec["damage"], baddie.pos, self.game.sfx)
                if baddie.boss:
                    self.game.sfx.play("boom", rate=1.4, volume=0.6)
                    self._stomp(baddie, 5.0)
                continue
            if kind == "castle_hit":
                self.castle_hp = max(0, self.castle_hp - C.BOSS_CASTLE_DAMAGE)
                self.game.sfx.play("boom", rate=0.8)
                self._stomp(what, 8.0)
                for p in self.players:
                    p.shake = 0.5
                continue
            if kind == "castle" and what.alive:
                self.castle_hp = max(0, self.castle_hp - C.GOBLIN_CASTLE_DAMAGE)
                self.poofs.append(Poof(self.game.render, what.pos, GREEN_SMOKE))
                what.remove()
                self.game.sfx.play("boom")
                for p in self.players:
                    p.shake = 0.4
            elif kind == "knock":
                self.game.sfx.play("knock")
            elif kind == "smashed":
                self.game.sfx.play("crumble")
                x, y = what
                fx.debris(Vec3(x + 0.5, y + 0.5, 0), (0.58, 0.57, 0.6, 1))
                self.poofs.append(
                    Poof(
                        self.game.render,
                        Vec3(x + 0.5, y + 0.5, 0.5),
                        GREY_SMOKE,
                        count=12,
                    )
                )
        self.goblins = [g for g in self.goblins if g.alive]

    def _update_bolts(self, dt):
        keep = []
        for b in self.bolts:
            b.age += dt
            hit = b.age > Bolt.LIFE
            steps = 4
            for _ in range(steps):
                if hit:
                    break
                b.pos += b.vel * (dt / steps)
                cell = (int(b.pos.x // 1), int(b.pos.y // 1))
                if b.pos.z < 0 or (
                    cell != b.ignore_cell
                    and b.pos.z < self.world.height_at(b.pos.x, b.pos.y)
                ):
                    hit = True
                    self.game.sfx.play("thunk", player_balance(b.owner), volume=0.5)
                    self.game.particles.sparks(b.pos - b.vel * (dt / steps))
                    break
                for g in self.goblins:
                    if g.alive and g.hit_by(b.pos):
                        hit = True
                        self._damage(g, b.owner, 1, b.pos)
                        break
            if hit:
                b.node.removeNode()
            else:
                b.node.setPos(b.pos)
                self.game.particles.trail(b.pos, C.PLAYER_COLORS[b.owner])
                keep.append(b)
        self.bolts = keep
        self.goblins = [g for g in self.goblins if g.alive]

    def _finish(self, won):
        self.result = "won" if won else "lost"
        text = "You saved the castle!" if won else "The baddies broke in!"
        colour = (0.4, 1, 0.4, 1) if won else (1, 0.4, 0.3, 1)
        follow = (
            f"Press A for wave {self.game.wave + 1}" if won else "Press A to try again"
        )
        self.banner.setText(f"{text}\n{follow}")
        self.banner.setFg(colour)
        self.banner.show()
        self.game.sfx.play("win" if won else "lose", vary=0)
