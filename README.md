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
| Right stick | up: buy a better sword, down: sell it back a step | look |
| A | build a wall (5 coins) | jump |
| X | build a shooting tower (30 coins), or on your own tower set it on fire (25 more) | switch crossbow / sword / spear (spear only on your horse) |
| RT | place an iron golem (40 coins) | fire the crossbow or swing the sword |
| LT | place your horse, which comes with a spear (50 coins) | |
| B | remove your own piece (refund) | get on or off your horse |
| RB | buy better armour | |
| LB | sell armour back a step (refund) | |
| Y | ready (both players) | back to the castle roof |
| View | swap Blue and Red | |

## Rules

- Goblins are worth 5 coins and need two hits. Zombies are slower, need three hits and are worth 10.
- Extra baddies turn up at random, each with its own look and sound:
  - **Giant spider** (purple, six red eyes, skitters and hisses): fast, and climbs straight over walls and towers instead of smashing them, so walls won't stop it. Two hits, worth 8 coins.
  - **Slime** (pink jelly cube, boings as it hops): 3 hits and 6 coins. Squash it and it splits into two small slimes that are faster, with 1 hit and 3 coins each.
  - **Ghost** (pale and floaty, goes "wooo"): drifts straight through walls. Every few seconds it fades away for 2 seconds, and while it's see-through arrows, swords and towers can't touch it. 3 hits, worth 10 coins.
  - **Troll** (big, mossy, with tusks and a club, grunts): slow but tough. It smashes walls four times faster than a goblin and its club hits for 2 hearts. 10 hits, worth 20 coins.
- **Power-ups:** every 12 seconds of a fight a glowing orb pops up somewhere on the ground (white dots on the mini-map, up to 3 at once). Run through it to grab it. Red refills your hearts and shields, green gives super speed and orange gives triple damage for every weapon. Speed and power last 10 seconds, counting down under your weapon.
- **Fire towers:** press X on one of your own towers in the build stage to set it on fire for 25 coins. Its bolts trail flames and set baddies alight: they burn for 3 seconds, losing 1 heart a second, with the coins going to the tower's owner. Removing it refunds all 55 coins.
- Three gold **treasure chests** appear around the map every fight (orange squares on the mini-map). Bash one with your sword, spear or crossbow (3 damage opens it) and 15 to 40 coins spill out as a pile. Baddies can grab the pile too, so be quick.
- Near the end of every wave comes the mega boss, the **Piggy Piggy**: a gigantic pig (even taller than the Zombie King) in a gold helmet with a red plume, swinging a massive gold sword. It oinks as it arrives and snorts when it spots you. Its sword takes 5 hearts a swing, it pounds the castle for 15 and smashes walls fast. It has 60 hearts (10 more each wave, shown in a pink bar at the top) and is worth 60 coins.
- Two **spider riders** come every wave: a skeleton archer on a giant purple spider that rattles as it arrives. The skeleton shoots arrows at players on the ground (2 hearts each, from up to 9 squares away), the spider bites (3 hearts), and like the small spiders it climbs over walls. It takes 20 hits, and when it falls it drops a pile of 35 coins for whoever grabs it first. The castle roof is out of its arrows' reach.
- Halfway through every wave the Zombie King arrives: a big boss with lots of hearts who chases players on the ground, pounds the castle and brings a thunderstorm. As you hurt him his arms fall off, then his legs: on one leg he hops more slowly, and with none he drags himself along the ground.
- Each player has 10 hearts. Baddies that reach you hurt you, and zombies (and goblins, a little closer) chase anyone who comes near. Walls are only 1 block high, so you can jump onto them, but baddies can still get you there. Only the castle roof keeps you safe. Lose all your hearts and you're back on the roof after a few seconds.
- Armour, from worst to best: leather, gold, stone, iron, diamond. It gives you shield hearts (2, 3, 4, 6 or 8) that take hits before your real hearts and refill each wave and when you're back on the roof. Everyone can see the armour you're wearing, and you keep it even if the castle falls. Each step up costs the difference in price, so diamond costs 75 coins in all.
- Lose all your hearts and you drop all your coins in a spinning pile. Piles stay on the map into the next battle, and whoever walks over one gets every coin in it. A goblin or zombie that finds a pile carries the coins in its hand, and when it meets a player it builds green baddie towers (one for every 30 coins, up to 3) that shoot at players on the ground. Break a baddie tower with your crossbow or sword to win its coins back. Kill a coin carrier and it drops the pile again.
- A giant catapult rolls in a quarter of the way through each wave, steered by a zombie in front and pushed by a dozen goblins. Once it's in range it lobs flaming boulders at the castle, which also hurt anyone standing where they land. Kill the zombie driver and it stops dead, but its goblins run at the castle. Break the catapult itself for 40 coins.
- Each player can buy one horse in their own colour. It waits where you put it, and only you can ride it: walk up and press B. Riding is almost twice as fast, and it's the only way to use the spear, which reaches about 3 squares straight ahead and does 3 damage. While you ride, the horse takes the hits for you (it has 5 hearts, shown under yours). Baddies also go after a horse nobody is riding. If it runs out of hearts it runs away, and it's back at its spot next wave.
- An iron golem, in its owner's colour, guards the spot where you put it. In the fight it stomps over to any baddie it can see and punches it (3 damage, enough for a goblin or zombie in one hit), then walks back home. Every kill wears it down: it cracks after 3 kills, cracks more after 6 and 8, and crumbles after 10. It keeps its cracks between waves, and selling it back with B refunds less the more worn it is.
- The sword only reaches about 2 squares in front of you, but hits harder than the crossbow's 1. Everyone starts with a wood sword (2 damage). Better ones, from worst to best: rock 2.5, copper 3, metal 3.5, iron 4, emerald 5, diamond 6 and netherite 8. Like armour, each step up costs the difference in price (netherite is 100 coins in all), the blade shows the material's colour, and you keep it if the castle falls.
- Waves get harder: 5 more baddies each wave, more of them zombies, one more side of the map to come from (until they come from every side) and an extra catapult every other wave (up to 4). The banner says where they come from, and red lines on the mini-map mark those sides.
- The mini-map at the bottom shows both players, every baddie and the castle.
- Coins go to whoever (or whose tower) made the kill, and can be spent in the next build stage.
- Win a wave: keep your walls, towers and coins, and the next wave has 5 more baddies.
- Lose: the castle starts fresh with 100 coins each plus whatever you earned in that fight.

Tuning numbers (costs, coins, goblin count, speeds, `SFX_VOLUME`) live in `castle/config.py`.

Sound effects and music are synthesised in `castle/sfx.py` and written to `.cache/sfx/` (music loops
are kept there between runs). Player 1's sounds play from the left speaker, player 2's from the right.
The music is a calm tune while building and a marching one in the fight. When the Zombie King comes
it stops for a gong, then a dark drum and storm that grow more hopeful as his arms and legs fall off.

Each controller keeps its colour between games (saved in `.cache/players.json`). The View button
swaps them in the build stage. A "What's new" card shows at startup; edit `NEWS` in `castle/news.py`.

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
