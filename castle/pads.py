import json
from pathlib import Path

from panda3d.core import GamepadButton, InputDevice

Axis = InputDevice.Axis
DEADZONE = 0.2
MAP_FILE = Path(__file__).resolve().parent.parent / "controller_map.json"

BUTTON_NAMES = [
    "a",
    "b",
    "x",
    "y",
    "lb",
    "rb",
    "start",
    "back",
    "up",
    "down",
    "left",
    "right",
]
AXIS_NAMES = ["left_x", "left_y", "right_x", "right_y", "lt", "rt"]

# Single source of truth for which buttons trigger which game action; tools/pad_test.py reads it too.
ACTIONS = {
    "cursor up": ["up"],
    "cursor down": ["down"],
    "cursor left": ["left"],
    "cursor right": ["right"],
    "build wall": ["a"],
    "build tower": ["x"],
    "build golem": ["rt"],
    "build horse": ["lt"],
    "remove": ["b"],
    "better armour": ["rb"],
    "cheaper armour": ["lb"],
    "ready": ["y", "start"],
    "swap players": ["back"],
    "jump": ["a"],
    "fire": ["rt"],
    "switch weapon": ["x"],
    "back to castle": ["y"],
    "ride": ["b"],
    "play again": ["a"],
}

BUTTON_LABELS = {
    "a": "A",
    "b": "B",
    "x": "X",
    "y": "Y",
    "lb": "LB",
    "rb": "RB",
    "lt": "LT",
    "rt": "RT",
    "start": "Menu",
    "back": "View",
    "up": "D-pad up",
    "down": "D-pad down",
    "left": "D-pad left",
    "right": "D-pad right",
}

# Used only when controller_map.json has no entry for the device; tools/map_controller.py writes that file.
_DEFAULT_BUTTONS = {
    "a": ["face_a"],
    "b": ["face_b"],
    "x": ["face_x"],
    "y": ["face_y"],
    "lb": ["lshoulder"],
    "rb": ["rshoulder"],
    "start": ["start"],
    "back": ["back"],
    "up": ["dpad_up", "hat_up"],
    "down": ["dpad_down", "hat_down"],
    "left": ["dpad_left", "hat_left"],
    "right": ["dpad_right", "hat_right"],
}


def load_maps():
    if MAP_FILE.exists():
        return json.loads(MAP_FILE.read_text())
    return {}


class Binding:
    """One control: a raw button, or a raw axis scaled so rest is 0 and full push is 1."""

    def __init__(self, button=None, axis=None, rest=0.0, full=1.0, hat=None):
        self.button = button
        self.hat = set(hat) if hat is not None else None
        self.axis = axis
        self.rest = rest
        self.full = full

    @classmethod
    def from_json(cls, data):
        return cls(
            button=data.get("button"),
            axis=data.get("axis"),
            rest=data.get("rest", 0.0),
            full=data.get("full", 1.0),
            hat=data.get("hat"),
        )

    def read(self, device, seen):
        if self.hat is not None:
            # d-pad directions are an exact combination of hat buttons, since this pad's hat reads rotated
            buttons = device.buttons
            pressed = {
                i
                for i, b in enumerate(buttons)
                if b.pressed and b.handle.name.startswith("hat_")
            }
            return 1.0 if pressed == self.hat else 0.0
        if self.button is not None:
            if isinstance(self.button, int):
                if self.button >= len(device.buttons):
                    return 0.0
                state = device.buttons[self.button]
            else:
                state = device.findButton(self.button)
            return 1.0 if state.pressed else 0.0
        if self.axis is None:
            return 0.0
        if isinstance(self.axis, int):
            if self.axis >= len(device.axes):
                return 0.0
            state = device.axes[self.axis]
        else:
            state = device.findAxis(self.axis)
        if not state.known:
            return 0.0
        # axes read exactly 0.0 until the controller's first report, which is not rest for 0..1 axes
        if state.value != 0.0:
            seen.add(self.axis)
        if self.axis not in seen:
            return 0.0
        span = self.full - self.rest
        return (state.value - self.rest) / span if span else 0.0


def _default_bindings(device):
    b = {}
    for name, handles in _DEFAULT_BUTTONS.items():
        b[name] = [Binding(button=getattr(GamepadButton, h)()) for h in handles]
    axes = {a.axis for a in device.axes}
    if Axis.right_x in axes:
        pairs = {
            "right_x": Binding(axis=Axis.right_x),
            "right_y": Binding(axis=Axis.right_y),
        }
        pairs["lt"] = Binding(axis=Axis.left_trigger)
        pairs["rt"] = Binding(axis=Axis.right_trigger)
    else:
        # macOS names the Bluetooth pad's right stick Z/Rz as triggers and its triggers brake/accelerator
        pairs = {
            "right_x": Binding(axis=Axis.left_trigger, rest=0.5, full=1.0),
            "right_y": Binding(axis=Axis.right_trigger, rest=0.5, full=0.0),
            "lt": Binding(axis=Axis.brake),
            "rt": Binding(axis=Axis.accelerator),
        }
    b["left_x"] = [Binding(axis=Axis.left_x)]
    b["left_y"] = [Binding(axis=Axis.left_y)]
    for name, binding in pairs.items():
        b[name] = [binding]
    return b


class Pad:
    """One Xbox controller, read once per frame with poll()."""

    def __init__(self, device, mapping=None):
        self.device = device
        if mapping is None:
            mapping = load_maps().get(device.name)
        self.from_map_file = mapping is not None
        if mapping is None:
            self._bindings = _default_bindings(device)
        else:
            self._bindings = {
                name: [Binding.from_json(b) for b in entries]
                for name, entries in mapping.items()
            }
        self._seen = set()
        self._held = set()
        self._prev = set()
        self.left = (0.0, 0.0)
        self.right = (0.0, 0.0)
        self.lt = 0.0
        self.rt = 0.0

    @property
    def connected(self):
        return self.device.connected

    def _value(self, name):
        values = [b.read(self.device, self._seen) for b in self._bindings.get(name, [])]
        return max(values, key=abs, default=0.0)

    def poll(self):
        self.device.poll()
        self.left = (_dead(self._value("left_x")), _dead(self._value("left_y")))
        self.right = (_dead(self._value("right_x")), _dead(self._value("right_y")))
        self.lt = max(0.0, min(1.0, self._value("lt")))
        self.rt = max(0.0, min(1.0, self._value("rt")))

        self._prev = self._held
        self._held = {name for name in BUTTON_NAMES if self._value(name) > 0.5}
        if self.rt > 0.5:
            self._held.add("rt")
        if self.lt > 0.5:
            self._held.add("lt")

    def held(self, name):
        return name in self._held

    def pressed(self, name):
        return name in self._held and name not in self._prev

    def action_held(self, action):
        return any(self.held(b) for b in ACTIONS[action])

    def action_pressed(self, action):
        return any(self.pressed(b) for b in ACTIONS[action])


def _dead(v):
    v = max(-1.0, min(1.0, v))
    if abs(v) < DEADZONE:
        return 0.0
    sign = 1.0 if v > 0 else -1.0
    return sign * (abs(v) - DEADZONE) / (1.0 - DEADZONE)
