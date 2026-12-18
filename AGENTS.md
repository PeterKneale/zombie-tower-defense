# AGENTS.md

A 2-player co-op castle defence game, made for two kids (aged 6 and 9) playing side by side on two
Bluetooth Xbox controllers on macOS. Panda3D, Python 3.13, uv. Player-facing rules and controls are in
`README.md`.

## Design rules

- Controllers only. The keyboard is only for dev tools: Esc quits the game, and Space skips a step in the mapper.
- On-screen words are fine (the 6-year-old reads well). Keep them short.
- One shared castle and team play. Each player has their own coins, cursor and screen half (player 1 left, player 2 right, sound panned the same way).
- Build stage: isometric, shared view. Fight stage: first-person, Minecraft-style voxels, left/right split screen.
- Every gameplay number lives in `castle/config.py`. Tune there, not in the code that uses it.
- Changes come from play-testing requests. Ship each feature small and say when it is ready to try.
- When a feature ships, rewrite `NEWS` in `castle/news.py`: the "What's new" card the kids see at startup.

## Controllers

macOS misreports the Xbox pad: the right stick comes through as the trigger axes, button numbers are
shifted, and the d-pad hat reads rotated with `hat_up` held at rest. `tools/map_controller.py` records
the real layout into `controller_map.json` and `castle/pads.py` reads it, falling back to Panda3D's
names when there's no map for that device.

- `ACTIONS` in `castle/pads.py` is the single source of truth for which button does what. Game code
  asks `pad.action_pressed("jump")`, never a raw button. Buttons can be reused across stages (A is
  "build wall" and "jump").
- `tools/pad_test.py` lists every action live, so you can check a new binding on real hardware.

## Panda3D gotchas

- `self.accept("window-event", ...)` in `Game` replaces ShowBase's own handler, so `_window_event`
  must call `self.windowEvent(win)` or `aspect2d` goes stale on resize or fullscreen.
- Anchor HUD items to the per-half nodes in `FightStage.anchors` (moved every frame by `_layout`). An
  x position computed once breaks on wide or resized windows. Full-half overlays go on `render2d`, which is always -1..1.
- Use `OnscreenText.setTextPos` to move text; `setY` does nothing in 2D.
- Read `InputDevice` through `device.buttons[i]` and `device.axes[i]`; there is no `getButton`.
- Shadows come from the sun's camera mask `SHADOW_MASK`. Hide particles, plants and sky from it.
- Per-player camera masks are `BitMask32.bit(i + 1)`, used to hide your own body from your own view.

## Layout

- `castle/game.py`: ShowBase app, lights, cameras, stage switching, per-frame update of shared effects and the storm.
- `castle/build_stage.py`, `castle/fight_stage.py`: the two stages. A stage has `update(dt)` and `exit()`.
- `castle/world.py`: voxel blocks, walls and towers, castle decor, baddie flow field.
- `castle/goblins.py`: goblins, zombies and the Zombie King (`KINDS`), with chasing, attacking and smashing.
- `castle/catapult.py`: the catapult (a `Goblin` subclass that moves its driver and crew) and its boulders.
- `castle/horse.py`: players' horses, kept in `World.horses`; riding and the spear live on `Player` in `fight_stage.py`.
- `castle/baddies.py`: extra baddies (`Goblin` subclasses) spawned at random from `C.SPECIALS`; `make_baddie` builds any kind.
- `castle/powerups.py`: power-up orbs; picking them up and their effects live in `fight_stage.py`.
- `castle/chest.py`: treasure chests, kept in `World.chests` only during a fight.
- `castle/music.py`: music and ambience layers; it polls the stage like `Storm` does, so stages don't call it.
- `castle/news.py`: the "What's new" card; skipped offscreen so the sims run.
- `castle/golem.py`: players' iron golems, kept in `World.golems` so they last between waves.
- `castle/scenery.py`, `castle/textures.py`, `castle/voxels.py`, `castle/effects.py`, `castle/weather.py`: graphics. Textures and sounds (`castle/sfx.py`) are generated in code, so there are no asset files.

## Checking changes

No unit tests. `sims/` holds headless simulations that drive the real game offscreen with fake pads
and a fixed 60 fps clock, then print what happened. Run the ones that cover your change, and add one
for a new feature:

```sh
uv run sims/smoke.py    # build, fight, win and lose flow; falling through the ground
uv run sims/boss.py     # Zombie King spawn and player damage
uv run sims/towers.py   # towers defending alone
uv run sims/aggro.py    # baddies chasing, giving up and wall-top safety
uv run sims/storm.py    # boss storm, lightning and frame time
uv run sims/sword.py    # sword reach, arc and damage
uv run sims/armour.py   # buying and selling armour, shield hearts, keeping it after a loss
uv run sims/coins.py    # dropped coin piles, carriers, baddie towers shooting and breaking
uv run sims/golem.py    # placing and selling golems, punching, cracks and crumbling
uv run sims/king.py     # the Zombie King's limbs falling off, limping and crawling
uv run sims/catapult.py # catapult crew, smashing through walls, boulders, stopping and breaking it
uv run sims/horse.py    # buying, riding, the spear, horses taking hits and running off
uv run sims/waves.py    # wave size, sides, zombie share and catapults per wave
uv run sims/music.py    # music layers for build, fight, the King's arrival, limbs and defeat
uv run sims/swords.py   # buying sword materials, panel fit, damage and keeping them after a loss
uv run sims/powerups.py # power-up orbs popping up, hearts, speed and triple damage wearing off
uv run sims/fire.py     # setting a tower on fire, refunds, flaming bolts and burning baddies
uv run sims/chaos.py    # several waves of every baddie against wandering players: catches crashes
uv run sims/chests.py   # chests placed each fight, opened by sword or crossbow, spilling a coin pile
uv run sims/troll.py    # trolls breaking walls fast, clubbing and their reward
uv run sims/ghost.py    # ghosts drifting through walls, fading out, and weapons passing through them
uv run sims/piggy.py    # the Piggy Piggy: one per wave, size, sword damage, pounding the castle, defeat
uv run sims/rider.py    # spider riders: two per wave, arrows, bites, climbing and the 35-coin drop
uv run sims/slime.py    # slimes hopping, splitting into small ones, rewards and chasing
uv run sims/spider.py   # spiders climbing walls and towers, chasing, being shot up high; the news card's 5 s wait
uvx ruff check castle tools && uvx ruff format castle tools
```

Ask before taking screenshots of the game. With approval, `uv run tools/screenshots.py` re-renders the
README images in `docs/` offscreen; look at them before committing, since the fight scene varies.

## Code style

Comments are rare and one line: only for what the code can't say.
