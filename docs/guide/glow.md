# Lights and glow

What flickers, blinks or glimmers in the game: flames, molten iron, warning lamps, the lamps of a closed level crossing.

## How it works

- OpenTTD changes some palette colours all the time. A pixel with such a colour moves without any redraw, so light can't cause flicker in the sense of
  [testing.md](testing.md#flicker-test). In 8bpp the pixel has the index itself. In 32bpp the mask (`z*/ID_m.png`) has the index and the picture a grey for the
  brightness; 128 is the palette's own colour.
- A model marks a glowing part with `kit.glow(objects, kind)` or adds a lamp with `kit.blinker(x, y, z, r, kind)`. `render.py` then makes a second, tiny render
  of only these parts (`qa/r/glow/ID.png`), with everything else in front of them as it should be.
- `glow.py` puts that into the finished sprite at 1x, 2x and 4x. `render.sh` and `rebuild_all.sh` run it by themselves, so a re-render keeps the light.
- `glow.py --render ID ...` when only the light changed: the rest of the sprite stays as it is, byte for byte.
- Two scripts re-use finished sprites: `lots.py` carries the light over (`glow.keep`), `icons.py` draws the lamps lit (`glow.lit`).
- `set_check.py glow` (part of `check_all.sh`) fails if OpenGFX animates a sprite and ours has no animated pixel, in 8bpp or in any 32bpp mask, also for the
  climate copies. Exceptions with their reason: `STATIC` in `glow.py`. Sprites that glow only in our set: `OURS`; add new ones there.

| Kind | Index | What the game does | We use it for |
|---|---|---|---|
| `fire` | 232-238 | red to yellow, the bright step runs along the wave (`axis`, `wave`: length in metres) twice a lamp round | flares, tapped iron, slag, furnace doors, the cinema's bulbs |
| `red_a`, `red_b` | 239, 240 | red, about half of the time on, the two take turns | crossing lamps, masts, towers, crane and derrick tops |
| `lamp0` … `lamp3` | 241-244 | yellow, one of the four is on, the others are **black** | lighthouse, roof lamps. **Not** runway and helipad edges: a row of them is three quarters black dots |

A round of the lamps takes 32 steps, a little under a second. The colours themselves can't be changed. Blitters without palette
animation (32bpp-optimized) show one fixed step.

## Rules

- **A light needs a source.** A tap hole, a burner, a lamp on a mast. No bright spots on walls and no lit window rows.
- **At 1x a lamp is one or two pixels.** Smaller vanishes, larger looks like a traffic light. Off lamps are black: put them on something dark, or small,
  and never in a row on concrete (runway and helipad edges are painted lamps that stay lit, the red ones at the ends too: `red_a` and `red_b` are black when off as well).
- **Fire needs a long wave.** With all seven colours within a few pixels it is noise. Let the wave run the way the thing moves: up a flame, along a runner.
- **Below 0.8 brightness yellow turns olive.** Keep glow bright and make it smaller instead. Nothing glows on a building site.
- **Restraint.** One or two glowing places per industry tile. The palace of culture and the shop signs stay dark on purpose.

## Look at it

A screenshot shows one step only, so film it ([testing.md](testing.md#test-games-by-subject)):

```bash
YEAR=2024 tools/sgfx/yard.sh BUNDLE qa/cross tools/sgfx/glow_ai                    # crossings with trains: qa/cross/yard.sav
WAIT=17 tools/sgfx/glow_film.sh BUNDLE qa/cross/yard.sav qa/glow cross:28:20 cross4:28:20:big
python3 tools/sgfx/glow_diff.py qa/glow/cross.mkv qa/glow/cross          # numbers, a map of what changes, a GIF
```

`BLITTER=8bpp-optimized` shows the 8bpp sprites. In the map only lights, flames, water and things that drive may be white; fields and radar change too.

A lamp on top of a thin mast: the 8bpp sprite drops parts thinner than about half a pixel at 1x and is cut to what is left, so a lamp above it is lost
(`set_check.py glow` says so). Make the mast 0.4 m thick and the lamp a solid ball with `kit.glow`, not `kit.blinker`.
