import json
import math
from pathlib import Path

from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    AmbientLight,
    AntialiasAttrib,
    BitMask32,
    Camera,
    DirectionalLight,
    Fog,
    FogAttrib,
    InputDevice,
    OrthographicLens,
    PerspectiveLens,
    RenderState,
    loadPrcFileData,
)

from . import config as C
from .build_stage import BuildStage
from .effects import Ambience, Particles, Shockwaves, Vignette
from .fight_stage import FightStage
from .music import Music
from .news import News
from .pads import Pad
from .scenery import HORIZON, SHADOW_MASK, Scenery
from .sfx import Sfx
from .textures import make_atlas, make_water
from .weather import Storm
from .world import World

loadPrcFileData(
    "",
    f"""
    window-title Castle Defenders
    print-pipe-types #f
    win-size {C.WINDOW_SIZE[0]} {C.WINDOW_SIZE[1]}
    sync-video #t
    framebuffer-multisample 1
    multisamples 4
    """,
)

VERTICAL_FOV = 70
# which controller (by serial number) is Blue (0) and which is Red (1)
SEATS_FILE = Path(__file__).resolve().parent.parent / ".cache" / "players.json"


class Game(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(*HORIZON)
        self.render.setAntialias(AntialiasAttrib.MAuto)
        self.render.setShaderAuto()
        self._setup_lights()
        self._setup_cameras()
        self.atlas = make_atlas()
        self.scenery = Scenery(
            self.render,
            self.atlas,
            make_water(),
            self.sun.getQuat(self.render).getForward(),
        )
        self.sfx = Sfx(self.loader)
        self.particles = Particles(self.render)
        self.shockwaves = Shockwaves(self.render)
        self.ambience = Ambience(self.render)
        self.vignette = Vignette(self.render2d)
        self.storm = Storm(self)
        self.music = Music(self)
        self._fire_clock = 0.0

        self.pads = [None, None]
        self._seats = json.loads(SEATS_FILE.read_text()) if SEATS_FILE.exists() else {}
        # seat remembered controllers first, so a new one can't take their colour
        for device in sorted(
            self.devices.getDevices(InputDevice.DeviceClass.gamepad),
            key=lambda d: d.serial_number not in self._seats,
        ):
            self._connect(device)
        self.accept("connect-device", self._connect)
        self.accept("disconnect-device", self._disconnect)
        self.accept("escape", self.userExit)
        self.accept("window-event", self._window_event)

        self.world = None
        self.stage = None
        self.wave = 1
        self.coins = [C.START_COINS, C.START_COINS]
        # index into C.ARMOUR; kept when the castle falls
        self.armour = [0, 0]
        self.sword = [0, 0]  # index into C.SWORDS; kept when the castle falls
        self.start_build()
        self.news = News(self)
        self.taskMgr.add(self._update, "game-update")

    def start_build(self, coins=None):
        """A fresh castle at wave 1."""
        if self.stage:
            self.stage.exit()
        if self.world:
            self.world.destroy()
        self.world = World(self.render, self.atlas)
        self.wave = 1
        self.coins = coins or [C.START_COINS, C.START_COINS]
        self.stage = BuildStage(self)

    def next_wave(self):
        """Keeps the surviving walls and towers and everyone's coins."""
        self.stage.exit()
        self.wave += 1
        self.stage = BuildStage(self)

    def retry(self, earned):
        self.start_build([C.START_COINS + e for e in earned])

    def wave_size(self):
        return C.WAVE_SIZE + C.WAVE_GROWTH * (self.wave - 1)

    def start_fight(self):
        self.news.close()
        self.stage.exit()
        self.stage = FightStage(self)

    def set_split_screen(self, on):
        self.build_region.setActive(not on)
        for region in self.fight_regions:
            region.setActive(on)
        self.vignette.set_split(on)
        self._fit_lenses()
        if not on:
            self.storm.clear()

    def set_haze(self, colour):
        for fog, region in zip(self.fogs, self.fight_regions):
            fog.setColor(*colour)
            region.setClearColor((*colour, 1))

    def _update(self, task):
        dt = min(self.clock.getDt(), 0.05)
        self.sfx.tick(dt)
        self.scenery.update(dt)
        for pad in self.pads:
            if pad:
                pad.poll()
        if not self.news.update(dt, self.pads):
            self.stage.update(dt)
        self.world.update(dt)
        self._update_fires(dt)
        self.particles.update(dt)
        self.shockwaves.update(dt)
        self.ambience.update(dt)
        self.storm.update(dt, getattr(self.stage, "boss", None) is not None)
        self.music.update(dt)
        return task.cont

    def _update_fires(self, dt):
        self._fire_clock += dt
        while self._fire_clock > 1 / 30:
            self._fire_clock -= 1 / 30
            for pos in self.world.fires:
                self.particles.flame(pos)
            for pos in self.world.tower_fires.values():
                self.particles.flame(pos, 1.4)
            for pos in self.scenery.fires:
                self.particles.flame(pos, 1.8)

    def _connect(self, device):
        if device.device_class != InputDevice.DeviceClass.gamepad:
            return
        if any(p and p.device == device for p in self.pads):
            return
        seat = self._seats.get(device.serial_number) if device.serial_number else None
        if seat is None or self.pads[seat] is not None:
            seat = next((i for i, p in enumerate(self.pads) if p is None), None)
        if seat is None:
            return
        self.pads[seat] = Pad(device)
        self._remember_seats()

    def swap_players(self):
        """Swaps which controller is Blue and which is Red, and remembers it."""
        self.pads.reverse()
        self._remember_seats()

    def _remember_seats(self):
        for i, pad in enumerate(self.pads):
            serial = getattr(getattr(pad, "device", None), "serial_number", "")
            if serial:
                self._seats[serial] = i
        SEATS_FILE.parent.mkdir(parents=True, exist_ok=True)
        SEATS_FILE.write_text(json.dumps(self._seats))

    def _disconnect(self, device):
        for i, p in enumerate(self.pads):
            if p and p.device == device:
                self.pads[i] = None

    def _setup_lights(self):
        ambient = AmbientLight("ambient")
        ambient.setColor((0.4, 0.43, 0.58, 1))
        sun = DirectionalLight("sun")
        sun.setColor((1.0, 0.84, 0.64, 1))
        sun.setShadowCaster(True, 2048, 2048)
        sun.setCameraMask(SHADOW_MASK)
        lens = sun.getLens()
        lens.setFilmSize(56, 56)
        lens.setNearFar(1, 200)
        self.sun = self.render.attachNewNode(sun)
        self.sun.setHpr(35, -44, 0)
        centre = (C.MAP_SIZE / 2, C.MAP_SIZE / 2, 0)
        self.sun.setPos(centre[0], centre[1], 0)
        self.sun.setPos(self.sun, 0, -90, 0)
        self.ambient = self.render.attachNewNode(ambient)
        self.render.setLight(self.ambient)
        self.render.setLight(self.sun)

    def _setup_cameras(self):
        self.build_region = self.camNode.getDisplayRegion(0)
        self.build_lens = OrthographicLens()
        self.build_lens.setNearFar(1, 400)
        self.cam.node().setLens(self.build_lens)
        # isometric: looking diagonally across the map from the south-west corner
        centre = (C.MAP_SIZE / 2, C.MAP_SIZE / 2, 1)
        self.cam.setPos(centre[0] - 100, centre[1] - 100, centre[2] + 100)
        self.cam.lookAt(*centre)

        self.fight_cams = []
        self.fight_regions = []
        self.fogs = []
        for i, (left, right) in enumerate(((0, 0.5), (0.5, 1))):
            node = Camera(f"player{i}-cam")
            lens = PerspectiveLens()
            lens.setNearFar(0.05, 1200)
            node.setLens(lens)
            node.setCameraMask(BitMask32.bit(i + 1))
            fog = Fog(f"haze{i}")
            fog.setColor(*HORIZON)
            fog.setLinearRange(70, 260)
            self.fogs.append(fog)
            node.setInitialState(RenderState.make(FogAttrib.make(fog)))
            cam = self.render.attachNewNode(node)
            region = self.win.makeDisplayRegion(left, right, 0, 1)
            region.setCamera(cam)
            region.setClearColorActive(True)
            region.setClearColor((*HORIZON, 1))
            region.setClearDepthActive(True)
            region.setActive(False)
            self.fight_cams.append(cam)
            self.fight_regions.append(region)

    def _window_event(self, win):
        # accepting window-event here replaces ShowBase's handler, so call it too
        self.windowEvent(win)
        self._fit_lenses()

    def _fit_lenses(self):
        w, h = self.win.getXSize(), self.win.getYSize()
        if not w or not h:
            return
        aspect = w / h
        view_h = max(36, 54 / aspect)
        self.build_lens.setFilmSize(view_h * aspect, view_h)
        half = (w / 2) / h
        hfov = math.degrees(
            2 * math.atan(math.tan(math.radians(VERTICAL_FOV / 2)) * half)
        )
        for cam in self.fight_cams:
            cam.node().getLens().setFov(hfov, VERTICAL_FOV)
