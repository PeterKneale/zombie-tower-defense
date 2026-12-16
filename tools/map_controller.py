"""Guided setup: press each button and push each stick so the game learns this controller's real layout."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from panda3d.core import loadPrcFileData

loadPrcFileData("", "print-pipe-types #f")

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.core import InputDevice, TextNode

from castle.pads import MAP_FILE, load_maps

STEPS = [
    ("a", "Press A"),
    ("b", "Press B"),
    ("x", "Press X"),
    ("y", "Press Y"),
    ("lb", "Press LB (left bumper)"),
    ("rb", "Press RB (right bumper)"),
    ("start", "Press Menu (three lines)"),
    ("back", "Press View (two squares)"),
    ("up", "Press D-pad UP"),
    ("down", "Press D-pad DOWN"),
    ("left", "Press D-pad LEFT"),
    ("right", "Press D-pad RIGHT"),
    ("left_x", "Push the LEFT stick to the RIGHT, then let go"),
    ("left_y", "Push the LEFT stick UP, then let go"),
    ("right_x", "Push the RIGHT stick to the RIGHT, then let go"),
    ("right_y", "Push the RIGHT stick UP, then let go"),
    ("lt", "Pull LT all the way, then let go"),
    ("rt", "Pull RT all the way, then let go"),
]

AXIS_TRIGGER = 0.3
AXIS_RELEASED = 0.15
HAT_SETTLE = 0.1


class MapController(ShowBase):
    def __init__(self):
        super().__init__()
        self.setBackgroundColor(0.1, 0.1, 0.14, 1)
        self.device = None
        self.rest = []
        self.hat_indices = []
        self.rest_hat = None
        self.hat_candidate = None
        self.hat_time = 0.0
        self.step = 0
        self.mapping = {}
        self.waiting_release = False
        self.release_wait = 0.0
        self.ignore = set()
        self.axis_peak = None
        self.done = False

        self.prompt = OnscreenText(
            "", pos=(0, 0.35), scale=0.09, fg=(1, 0.85, 0.3, 1), mayChange=True
        )
        self.status = OnscreenText(
            "", pos=(0, 0.2), scale=0.05, fg=(0.8, 0.8, 0.85, 1), mayChange=True
        )
        self.log = OnscreenText(
            "",
            parent=self.a2dTopLeft,
            pos=(0.06, -0.1),
            scale=0.04,
            align=TextNode.ALeft,
            fg=(1, 1, 1, 1),
            mayChange=True,
        )
        OnscreenText(
            "Space: skip a step (if nothing happens)   Esc: quit without saving",
            parent=self.a2dBottomCenter,
            pos=(0, 0.06),
            scale=0.045,
            fg=(0.8, 0.8, 0.85, 1),
        )
        self.accept("escape", self._quit)
        self.accept("space", self._skip)
        self.taskMgr.add(self._update, "update")
        print("Controller setup started. Follow the prompts in the window.")

    def _quit(self):
        if not self.done:
            print(
                f"Quit at step {self.step + 1} of {len(STEPS)}: NOT saved. {MAP_FILE.name} is unchanged."
            )
        self.userExit()

    def _pads(self):
        return [
            d
            for d in self.devices.getDevices(InputDevice.DeviceClass.gamepad)
            if d.connected
        ]

    def _update(self, task):
        if self.done:
            return task.cont
        if self.device is None:
            self._choose_device()
            return task.cont

        dt = self.clock.getDt()
        self.device.poll()
        raw = [b.pressed for b in self.device.buttons]
        buttons = {
            i
            for i, pressed in enumerate(raw)
            if pressed and i not in self.ignore and i not in self.hat_indices
        }
        hat = frozenset(i for i in self.hat_indices if raw[i])
        axes = [a.value for a in self.device.axes]
        axes_at_rest = all(abs(v - r) < AXIS_RELEASED for v, r in zip(axes, self.rest))
        if hat != self.hat_candidate:
            self.hat_candidate = hat
            self.hat_time = 0.0
        else:
            self.hat_time += dt
        hat_steady = self.hat_time >= HAT_SETTLE

        if self.waiting_release:
            self.release_wait += dt
            if self.release_wait > 3:
                # some controllers report a button as permanently held; stop waiting on it
                self.ignore |= buttons
            if (
                self.rest_hat is None
                and not buttons
                and axes_at_rest
                and self.hat_time > 0.3
            ):
                # this controller's d-pad can report a direction even at rest, so learn what rest looks like
                self.rest_hat = hat
            if not buttons and axes_at_rest and hat == self.rest_hat:
                self.waiting_release = False
                self.release_wait = 0.0
            return task.cont

        name, text = STEPS[self.step]
        self.prompt.setText(text)
        self.status.setText(f"Step {self.step + 1} of {len(STEPS)}")

        if self.axis_peak is not None:
            index, peak = self.axis_peak
            if abs(axes[index] - self.rest[index]) > abs(peak - self.rest[index]):
                self.axis_peak = (index, axes[index])
            elif abs(axes[index] - self.rest[index]) < AXIS_RELEASED:
                self._record(
                    name,
                    {
                        "axis": index,
                        "rest": round(self.rest[index], 3),
                        "full": round(peak, 3),
                    },
                )
            return task.cont

        if buttons:
            self._record(name, {"button": min(buttons)})
            return task.cont
        if hat != self.rest_hat and hat_steady:
            self._record(name, {"hat": sorted(hat)})
            return task.cont
        for index, (v, r) in enumerate(zip(axes, self.rest)):
            if abs(v - r) > AXIS_TRIGGER:
                self.axis_peak = (index, v)
                return task.cont
        return task.cont

    def _choose_device(self):
        pads = self._pads()
        self.prompt.setText("Let go of everything, then press A")
        self.status.setText(f"{len(pads)} controller(s) found. Use just one of them.")
        for d in pads:
            d.poll()
            if any(b.pressed for b in d.buttons):
                self.device = d
                self.hat_indices = [
                    i
                    for i, b in enumerate(d.buttons)
                    if b.handle.name.startswith("hat_")
                ]
                # the button press carries a full report, so these are the true resting values
                self.rest = [a.value for a in d.axes]
                self.waiting_release = True
                self.log.setText(f"Setting up: {d.name}\n")
                print(f"Setting up: {d.name}")
                return

    def _record(self, name, binding):
        self.mapping[name] = [binding]
        if "button" in binding:
            how = f"button #{binding['button']}"
        elif "hat" in binding:
            how = f"d-pad buttons {binding['hat']}"
        else:
            how = f"axis #{binding['axis']} ({binding['rest']:+.2f} -> {binding['full']:+.2f})"
        self.log.setText(self.log.getText() + f"{name:<8} {how}\n")
        print(f"  {name:<8} {how}")
        self._next()

    def _skip(self):
        if self.device is None or self.done:
            return
        name, _ = STEPS[self.step]
        self.log.setText(self.log.getText() + f"{name:<8} skipped\n")
        print(f"  {name:<8} skipped")
        self._next()

    def _next(self):
        self.axis_peak = None
        self.waiting_release = True
        self.step += 1
        if self.step >= len(STEPS):
            self._save()

    def _save(self):
        maps = load_maps()
        maps[self.device.name] = self.mapping
        try:
            MAP_FILE.write_text(json.dumps(maps, indent=2) + "\n")
        except OSError as e:
            print(f"NOT saved: could not write {MAP_FILE}: {e}")
            self.prompt.setText("Could not save!")
            self.status.setText(str(e))
            self.done = True
            return
        print(f"Saved: {MAP_FILE}")
        self.done = True
        self.prompt.setText("All done!")
        self.status.setText(
            f"Saved to {MAP_FILE.name}. Check it with: uv run tools/pad_test.py   (Esc to close)"
        )


MapController().run()
