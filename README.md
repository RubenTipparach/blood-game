# Two games in Blood

The site opens on a menu with two games. The rules of both are written in
[Blood](https://github.com/anomalyco/blood) 0.0.28 and compiled to WebAssembly. JavaScript draws the
picture, plays the sound and reads the input.

**Gravetide** is a turn-based campaign on a grid. The star went black, the sea gave back its dead, and
one kingdom still keeps its lamps lit. Six missions against a cult, its drowned armies and the thing
they worship.

**Evensong** is a puzzle platformer. An abandoned station exists twice, as it is now and as it was on
the night of the Rite, and you cross between them to put out eleven candles in nine rooms.

## Playing Gravetide

Tap or click a unit, then a blue tile to move or a red enemy to attack. The forecast shows exactly
what an attack will do before you commit. Drag to look around; pinch or scroll to zoom. On a keyboard:
arrows or WASD look, N next unit, E end turn, Esc back.

| Unit | Strong against | Weak to |
|---|---|---|
| Spearman | horsemen, knights | swordsmen, archers |
| Swordsman | spearmen | archers, horsemen, knights |
| Archer | spearmen, swordsmen | horsemen, knights, and anyone up close |
| Horseman, knight | everyone on foot except spearmen | spearmen |
| Ram | buildings | everyone |

Only villagers build. The town centre trains them; select one, press Build and choose a site, and it walks to
the site and raises it. Houses, barracks, ranges, stables, smithies and markets attach to the town, farms to
mills. Mills go on wheat, mines on gold, and castles anywhere away from the town. The horde follows
the same rules under other names. New buildings and new units are ready on the next turn.

A market, built in the town, swaps 30 food for 20 gold or the other way round, as often as you like.
Each turn one random mercenary waits there and can be hired for half as much again as training one.
The horde never builds one.

Cancel, or a tap on the unit or on empty ground, lets go of a unit and puts it back where it started.

## Playing Evensong

← → or A D move, Space jumps, X crosses between worlds, hold Z to rewind (even after dying), R
restarts the room, Esc lists the rooms, M mutes. Touch screens get buttons.

## Build

You need Clang 16+ and `wasm-ld` (package `lld`).

```sh
blood test --release            # rules, recorded solutions, and missions played to the end
scripts/build.sh                # writes dist/
node scripts/check-site.mjs     # finishes every room of Evensong in the built module
node scripts/check-war.mjs      # wins every mission of Gravetide in the built module
python3 -m http.server -d dist  # play at http://localhost:8000
```

| Gravetide | |
|---|---|
| `src/maps.blood` | the missions, drawn in text, with a legend |
| `src/war.blood` | movement, combat, building, income, turns |
| `src/steward.blood` | the computer's orders |
| `src/warweb.blood` | the functions the page calls |
| `web/gravetide/js/` | `field.js` the battlefield (WebGL 2), `duel.js` battle scenes, `story.js` the words, `main.js` the interface |

| Evensong | |
|---|---|
| `src/levels.blood` | the rooms, drawn in text, with a legend |
| `src/sim.blood` | movement, crates, doors, watchers, gravity |
| `src/solve.blood` | a solver that plays the real rules |
| `src/web.blood` | the functions the page calls |
| `web/evensong/` | the page |

Both states are read directly from WebAssembly memory. If you change the fields of `war.State` or
`sim.State`, change `FIELDS` in `web/gravetide/js/war.js` or `web/evensong/js/game.js` to match; the
check scripts fail if they disagree.

### Changing a mission or a room

Edit a mission in `src/maps.blood` and run the tests: the computer plays both sides and has to win.
A map can be any size up to 576 tiles in all; set its `w` and `h` to match the drawing. They grow over
the campaign, from 10 by 14 to 26 by 22.
`blood run --release skirmish.main` does the same on its own.

Edit a room in `src/levels.blood`, then ask the solver (rooms count from 0):

```sh
blood run --release solve.main -- 4            # find a solution
blood run --release solve.main -- 4 no-glyph   # look for one that skips the glyphs
```

Paste the new moves into `SOLUTIONS` in `src/sim_tests.blood`. The search merges nearly identical
positions, so a solution is exact, while `IMPOSSIBLE` is strong evidence and not a proof.

### Changing the art

Every sprite is painted by the Python scripts in `art/` (numpy, scipy and Pillow). The sheets are
committed, so building the games does not need Python.

```sh
python3 art/make.py gravetide                               # repaint web/gravetide/art/
python3 art/preview.py gravetide out.png 4 ysolde_idle      # look at named sprites, enlarged
```

Gravetide's people are paper dolls (`doll.py`, `soldiers.py`): rigid parts on bones with round joints,
posed by turning the bones, then lit and settled onto the pixel grid. The method comes from the
character kit in [high-frontier-fan-game](https://github.com/RubenTipparach/high-frontier-fan-game).
`realm.py` paints land, buildings and backdrops. `actors.py`, `world.py` and `things.py` are Evensong's.

## Deploy

`.github/workflows/pages.yml` builds and tests every push, and publishes the default branch to
GitHub Pages. In the repository settings, Pages → Source must be set to **GitHub Actions** once.
