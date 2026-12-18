# Castle Defenders

A 2-player team game for two Xbox controllers. Build walls and towers on an isometric map, then defend the castle against goblins in first-person split screen.

**Build:** both players place walls and towers around the castle on a shared isometric map.

![Build stage: an isometric voxel castle ringed by walls and towers](docs/build.jpg)

**Fight:** first-person split screen, crossbow or sword, while the Zombie King brings a storm.

![Fight stage: split screen with a goblin on the left and the Zombie King on the right](docs/fight.jpg)

```sh
uv run tools/map_controller.py   # one-off: teach the game your controller's layout
uv run tools/pad_test.py         # checklist: which button does which game action
uv run main.py                   # play (Esc quits)
```

macOS reports the Bluetooth Xbox controller's buttons under the wrong names, so run the setup once
per controller model. It saves `controller_map.json`, which the game reads.

## Controls

| | Build stage | Fight stage |
|---|---|---|
| Left stick / d-pad | move cursor | walk |
| Right stick | | look |
| A | build a wall (5 coins) | jump |
| X | build a shooting tower (30 coins) | switch crossbow / sword |
| B | remove your own piece (refund) | |
| RB | buy better armour | |
| LB | sell armour back a step (refund) | |
| RT | | fire the crossbow or swing the sword |
| Y | ready (both players) | back to the castle roof |

## Rules

- Goblins are worth 5 coins and need two hits. Zombies are slower, need three hits and are worth 10.
- Halfway through every wave the Zombie King arrives: a big boss with lots of hearts who chases players on the ground, pounds the castle and brings a thunderstorm.
- Each player has 10 hearts. Baddies that reach you hurt you, and zombies (and goblins, a little closer) chase anyone who comes near. Standing on a wall or the castle keeps you safe. Lose all your hearts and you're back on the roof after a few seconds.
- Armour, from worst to best: leather, gold, stone, iron, diamond. It gives you shield hearts (2, 3, 4, 6 or 8) that take hits before your real hearts and refill each wave and when you're back on the roof. Everyone can see the armour you're wearing, and you keep it even if the castle falls. Each step up costs the difference in price, so diamond costs 75 coins in all.
- The sword does 2 damage instead of the crossbow's 1, but only reaches about 2 squares in front of you.
- The mini-map at the bottom shows both players, every baddie and the castle.
- Coins go to whoever (or whose tower) made the kill, and can be spent in the next build stage.
- Win a wave: keep your walls, towers and coins, and the next wave has 5 more baddies.
- Lose: the castle starts fresh with 100 coins each plus whatever you earned in that fight.

Tuning numbers (costs, coins, goblin count, speeds, `SFX_VOLUME`) live in `castle/config.py`.

Sound effects are synthesised in `castle/sfx.py` at startup and written to `.cache/sfx/`. Player 1's
sounds play from the left speaker, player 2's from the right.

## Future ideas

Ideas borrowed from other kinds of games, roughly in order of how well they fit.

- **Traps** (action tower defence): spikes, sticky tar, bounce pads and rolling logs placed in the build stage.
- **Revive your teammate** (co-op shooters): out of hearts means you fall down until the other player holds B to pick you up.
- **Upgrade cards between waves** (roguelites): pick one of three, like "bolts go through baddies", "sword sets things on fire" or "+2 hearts".
- **Build and mine during the fight** (Minecraft and Fortnite): chop trees or mine stone for blocks, then drop a wall in front of you.
- **Tower types and upgrades** (classic tower defence): cannon for groups, ice tower that slows, fire tower that burns.
- **A pet** (Minecraft's tamed wolves): a dog that follows you and bites baddies, with armour to buy.
- **Weapons you jump into** (siege games): a catapult or giant crossbow on the castle walls.
- **Day and night** (survival games): build by daylight, the baddies come at sunset, and each night is darker.
- **A map of levels** (level-select strategy games): snow, desert and swamp islands, each with its own baddie, such as skeleton archers or wall-climbing spiders.
- **Stickers and trophies**: "Beat the Zombie King with only swords" or "Win without losing a heart", collected in a sticker book.
