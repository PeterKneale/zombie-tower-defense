"""Interactive checklist: press buttons and see which game actions they trigger, per controller."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from panda3d.core import loadPrcFileData

loadPrcFileData("", "print-pipe-types #f")

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.core import InputDevice, TextNode

from castle import config as C
from castle.pads import ACTIONS, BUTTON_LABELS, Pad

LEFT_STICK_OR_DPAD = "left stick or d-pad"
LEFT_STICK = "left stick"
RIGHT_STICK = "right stick"
DIRECTIONS = {"up", "down", "left", "right"}

SECTIONS = [
    (
        "BUILD STAGE",
        [
            ("Move cursor", LEFT_STICK_OR_DPAD),
            ("Build wall", "build wall"),
            ("Build tower", "build tower"),
            ("Remove", "remove"),
            ("Ready", "ready"),
        ],
    ),
    (
        "FIGHT STAGE",
        [
            ("Walk", LEFT_STICK),
            ("Look", RIGHT_STICK),
            ("Jump", "jump"),
            ("Fire", "fire"),
            ("Back to castle", "back to castle"),
        ],
    ),
    ("RESULT SCREEN", [("Play again", "play again")]),
]

ROW_GAP = 0.062
ACTIVE = (0.4, 1, 0.4, 1)
DONE = (1, 1, 1, 1)
TODO = (0.6, 0.6, 0.65, 1)
HEADING = (1, 0.85, 0.3, 1)

_USED_BUTTONS = {b for bindings in ACTIONS.values() for b in bindings}


def binding_label(source):
    if source == LEFT_STICK_OR_DPAD:
        return "Left stick / D-pad"
    if source == LEFT_STICK:
        return "Left stick"
    if source == RIGHT_STICK:
        return "Right stick"
    return " / ".join(BUTTON_LABELS[b] for b in ACTIONS[source])


def stick_directions(x, y):
    dirs = set()
    if y > 0.5:
        dirs.add("up")
    if y < -0.5:
        dirs.add("down")
    if x > 0.5:
        dirs.add("right")
    if x < -0.5:
        dirs.add("left")
    return dirs


class Row:
    def __init__(self, label, source, parent, font, x, z):
        self.label = label
        self.source = source
        self.seen = set()
        self.done = False
        self.text = OnscreenText(
            "",
            parent=parent,
            font=font,
            pos=(x, z),
            scale=0.042,
            align=TextNode.ALeft,
            fg=TODO,
            mayChange=True,
        )

    def update(self, pad):
        if self.source in (LEFT_STICK, LEFT_STICK_OR_DPAD, RIGHT_STICK):
            x, y = pad.right if self.source == RIGHT_STICK else pad.left
            dirs = stick_directions(x, y)
            if self.source == LEFT_STICK_OR_DPAD:
                dirs |= {d for d in DIRECTIONS if pad.action_held(f"cursor {d}")}
            self.seen |= dirs
            self.done = self.seen >= DIRECTIONS
            active = bool(dirs)
            live = (
                f"pushing {'+'.join(sorted(dirs))}"
                if dirs
                else f"tried: {' '.join(sorted(self.seen)) or '-'}"
            )
            if self.source == RIGHT_STICK or self.source == LEFT_STICK:
                live += f"  ({x:+.1f},{y:+.1f})"
        else:
            active = pad.action_held(self.source)
            self.done = self.done or active
            live = "<< YES" if active else ""
            if self.source == "fire":
                live = f"trigger {pad.rt:.2f}  {live}"

        tick = "x" if self.done else " "
        self.text.setText(
            f"[{tick}] {self.label:<15}{binding_label(self.source):<19}{live}"
        )
        self.text.setFg(ACTIVE if active else DONE if self.done else TODO)


class Column:
    def __init__(self, base, index, parent, x):
        self.index = index
        self.pad = None
        font = base.loader.loadFont("cmtt12")
        z = -0.1
        self.header = OnscreenText(
            "",
            parent=parent,
            pos=(x, z),
            scale=0.06,
            align=TextNode.ALeft,
            fg=C.PLAYER_COLORS[index],
            mayChange=True,
        )
        z -= ROW_GAP * 2.2
        self.rows = []
        self.headings = []
        for title, entries in SECTIONS:
            self.headings.append(
                OnscreenText(
                    title,
                    parent=parent,
                    font=font,
                    pos=(x, z),
                    scale=0.045,
                    align=TextNode.ALeft,
                    fg=HEADING,
                )
            )
            z -= ROW_GAP
            for label, source in entries:
                self.rows.append(Row(label, source, parent, font, x, z))
                z -= ROW_GAP
            z -= ROW_GAP * 0.4
        self.raw = OnscreenText(
            "",
            parent=parent,
            font=font,
            pos=(x, z),
            scale=0.04,
            align=TextNode.ALeft,
            fg=DONE,
            mayChange=True,
        )

    def update(self):
        name = f"Controller {self.index + 1} ({C.PLAYER_NAMES[self.index]})"
        if self.pad is None or not self.pad.connected:
            self.header.setText(f"{name}: not connected")
            return
        self.pad.poll()
        done = sum(r.done for r in self.rows)
        source = (
            "controller_map.json"
            if self.pad.from_map_file
            else "built-in guesses: run tools/map_controller.py"
        )
        self.header.setText(f"{name}   {done}/{len(self.rows)} checked\n({source})")
        for row in self.rows:
            row.update(self.pad)

        raw_to_name = {}
        for ours, bindings in self.pad._bindings.items():
            for binding in bindings:
                if binding.button is not None:
                    raw_to_name[
                        binding.button
                        if isinstance(binding.button, int)
                        else binding.button.name
                    ] = ours
        pressed = []
        for n, b in enumerate(self.pad.device.buttons):
            if not b.pressed:
                continue
            ours = raw_to_name.get(n, raw_to_name.get(b.handle.name))
            if ours is None:
                pressed.append(f"#{n}: not mapped")
            elif ours not in _USED_BUTTONS:
                pressed.append(f"#{n} {BUTTON_LABELS[ours]}: not used by the game")
            else:
                pressed.append(f"#{n} {BUTTON_LABELS[ours]}")
        self.raw.setText("Raw buttons held:\n  " + ("\n  ".join(pressed) or "-"))


class PadTest(ShowBase):
    def __init__(self):
        super().__init__()
        self.setBackgroundColor(0.1, 0.1, 0.14, 1)
        self.columns = [
            Column(self, 0, self.a2dTopLeft, 0.06),
            Column(self, 1, self.a2dTopCenter, 0.04),
        ]
        OnscreenText(
            "Press every button and push each stick all four ways. Esc quits.",
            parent=self.a2dBottomCenter,
            pos=(0, 0.06),
            scale=0.045,
            fg=DONE,
        )
        self.accept("connect-device", self._connect)
        self.accept("disconnect-device", self._disconnect)
        self.accept("escape", self.userExit)
        for d in self.devices.getDevices(InputDevice.DeviceClass.gamepad):
            self._connect(d)
        self.taskMgr.add(self._update, "update")

    def _connect(self, device):
        if device.device_class != InputDevice.DeviceClass.gamepad:
            return
        if any(c.pad and c.pad.device == device for c in self.columns):
            return
        for c in self.columns:
            if c.pad is None or not c.pad.connected:
                c.pad = Pad(device)
                return

    def _disconnect(self, device):
        for c in self.columns:
            if c.pad and c.pad.device == device:
                c.pad = None

    def _update(self, task):
        for c in self.columns:
            c.update()
        return task.cont


PadTest().run()
