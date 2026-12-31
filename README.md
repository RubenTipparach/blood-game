# Evensong

A 2D puzzle platformer. Twelve people aboard Evensong Station held a ritual, and then nobody
answered. You have the salvage rights.

The station exists twice: as it is now, and as it was on the night of the Rite. Walls, hazards and
watchers differ between the two, and you can cross over at any moment. Snuff every candle in the
Rite, then leave through the hatch in the Station. There are nine rooms.

| Key | |
|---|---|
| ← → or A D | move |
| Space, ↑ or W | jump |
| X or E | cross between worlds |
| hold Z | rewind, even after dying |
| R / Esc / M | restart room / room list / mute |

Touch screens get on-screen buttons.

## Build

The rules are written in [Blood](https://github.com/anomalyco/blood) 0.0.28 and compiled to
WebAssembly. JavaScript draws the picture, plays the sound and reads the keys. You need Clang 16+
and `wasm-ld` (package `lld`).

```sh
blood test --release            # rules, and a recorded solution for every room
scripts/build.sh                # writes dist/
node scripts/check-site.mjs     # finishes every room in the built module
python3 -m http.server -d dist  # play at http://localhost:8000
```

| File | |
|---|---|
| `src/levels.blood` | the rooms, drawn in text, with a legend |
| `src/sim.blood` | movement, crates, doors, watchers, gravity |
| `src/solve.blood` | a solver that plays the real rules |
| `src/web.blood` | the functions the page calls |
| `web/` | the page |
| `art/` | the scripts that paint `web/art/sprites.png` and its index |

`sim.State` is read directly from WebAssembly memory. If you change its fields, change `FIELDS` in
`web/js/game.js` to match; `check-site.mjs` fails if they disagree.

### Changing a room

Edit it in `src/levels.blood`, then ask the solver (rooms count from 0):

```sh
blood run --release solve.main -- 4            # find a solution
blood run --release solve.main -- 4 no-glyph   # look for one that skips the glyphs
```

Paste the new moves into `SOLUTIONS` in `src/sim_tests.blood`. The search merges nearly identical
positions, so a solution is exact, while `IMPOSSIBLE` is strong evidence and not a proof.

### Changing the art

Every sprite, tile and animation frame is painted by the Python scripts in `art/` (numpy and
Pillow). The sheet is committed, so building the game does not need Python.

```sh
python3 art/make.py                                    # repaint web/art/
python3 art/preview.py preview.png 4 run_s eye_r       # look at named sprites, enlarged
```

`actors.py` holds the salvager, the crew and the watchers, `world.py` the tiles, and `things.py`
everything else. Names end in `_s` for the Station and `_r` for the Rite.

## Deploy

`.github/workflows/pages.yml` builds and tests every push, and publishes the default branch to
GitHub Pages. In the repository settings, Pages → Source must be set to **GitHub Actions** once.
