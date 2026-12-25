# SovietGFX backlog

What is finished is in `changelog.txt`. What a base set can't do is in [engine-limits.md](guide/engine-limits.md); what was never checked in game is in
[qa.md](guide/qa.md#what-was-never-verified-12-check-these-yourself).

## 1.3: the three goals

1. **Readability at 1x.** Go through every area at 1x first, next to OpenGFX: is each thing recognisable, and does it stand out from its ground?
2. **8bpp colours.** Check every group and climate against 32bpp (`depth_table.py`, `depth_compare.py`, then in game).
3. **Consistency.** Bring the average models up to the best ones (steel mill, power station, open pits, apartment blocks) instead of polishing those further.

Before that: an independent review of the last rebuilds of 1.2 ([qa.md](guide/qa.md)), then a third round of the whole-set critic.

## 1.3: open points from the 1.2 reviews

- Toolbar icons still from OpenGFX: track and road directions, autorail, signals, convert, canal, lock and aqueduct
  (`icons.py` draws the buildings, bridges, tunnels and airports).
**Towns**
- A Stalinist town hall with columns and a spire still appears in towns of a few hundred people.
- Some sub-arctic houses have bare roofs above the snow line (a slate-roofed two-storey house, a five-storey brick block).
- Squares in big towns are still large and paved.

**Landscape and water**
- Water is one flat navy at 1x, and the lighter shallow band hardly shows. Limit: only the brightness can change ([ground.md](guide/ground.md#water)).
- Long dark bands remain on some slopes at 1x.
- Field hedges flicker at 4x: bushes that stick out sideways past the tile (134 pixels measured at one corner).
- The hedge strip round fields is flat.
- Thin snow: the game keeps roads, track, plots and houses free of snow one level below the snow line, where the ground already
  gets the quarter and half stages. Olive road verges still show there; keep those stages dark.

**Industries, airports, docks**
- Cargo ship and tanker sailing north-west (3684, 3676) are drawn 2 to 3 units further to the side than in the other three axis views
  (`SHIP_SHIFT` in jobs_rail.py): a strip of hull shows below the front quay of the ship depot. Seen in the depot compositions of 1.4.
- Flicker test with traffic right beside the steel mill, which is much taller than its bounding box.
- Airports: the apron between the buildings is one empty tile (2634, also under road depots), so big airports stay bare there; the control tower, small tower and radar are still the 1.0 models.

**Track, stations, bridges**
- The wooden bridge has trestles, but still a wide, plain deck.
- Bridge pylon against a house roof: a few flickering pixels.
- Monorail and maglev: a small gap can remain between flat track and the front of a foundation (only slope track runs on past the
  tile's edge; longer flat pieces stuck out as spikes at curves).
- Monorail and maglev: beams that run straight up the screen look like pillars, for example in front of a depot door.

**Vehicles**
- Tu-154 and Il-62 are hard to tell apart at 1x.
- Cargo ship hatch covers are entirely in company colour, which glows for a bright company.

**Tools**
- A flicker test scene with town houses and buses.
- Corner house 1460 comes out 10 px (at 4x) shorter than the committed sprite when re-rendered: compare the two before replacing it.
- Scripts that look unneeded, kept until the owner decides: the old names of `render.sh` (`climate_infra_build.sh`,
  `climate_render.sh`, `detail_render.sh`, `ind_rp.sh`, `town_render.sh`, `trams_build.sh`), `climate_build.sh`, `mono_shot.sh`
  (`saveshot.sh` does it), `water_restyle.py`, `water_zoomtest.py`.
- `black_scan.py --all` still finds dark spots on drive-through stops and three steam locomotives: look at them and fix what isn't meant.

## Future: SovietSFX (a base sounds set)
A matching base **sound** set (https://bananas.openttd.org/package/base-sounds), client-only like SovietGFX:
Soviet train horns and diesel/electric loco sounds (TE/VL/ChS), steam whistles (Su/Er), LiAZ/Ikarus/ZIL engine and
door sounds, Aeroflot-era jet and propeller aircraft, tram bells, station chimes and announcements, industry
ambience. Only our own recordings/synthesis or properly licensed (CC0/CC-BY) sounds; GPL-compatible, same release
path as SovietGFX (obs file, BaNaNaS "Base Sounds").

## Future: buildings-only NewGRF (requested by players)
Package the town houses (and maybe monuments) as a separate static NewGRF that only replaces the house sprites
(Action A replacing the base house sprite ranges), so it combines with any base set (OpenGFX, OpenGFX2, ...).
Note for players: as a NewGRF it works in single player and on servers that load it, unlike the base set.

## 1.5: town blocks that merge

Decided by the owner on 2026-12-25: the main feature of 1.5, started only after 1.4 is out. It has to be nailed.

Idea: 1x1 houses drawn so that neighbours look like one long building. A base set can only replace sprites, so the
picture cannot react to its neighbours. The effect must come from the drawing alone.

- Fill the tile to its edges: flat roof, no parapet, corner pillars or lawn strip at the joints. Windows and floor lines
  continue across the tile border; the joint reads as the seam between two panel sections.
- Every house must also look right alone, and on a slope (a step in the roof).
- One house first: look at it in the game alone, as a pair and as a row of three, in both directions, at 4x and 1x.
- If that works, a family of 3 or 4 mid-height houses with the same height, floor lines and edges, so that any two join.
  Not the tallest towers: joined they become a grey wall.
- Measure in a real save how often the chosen houses stand next to each other, and choose the house slots by that.
- Check: fixed sprite offsets per house, drawing order at the tile border, construction stages, snow versions.

Separate idea, not 1.5: a houses NewGRF ("Soviet Towns") with real 2x2 buildings and pictures that do react to neighbours.

Measured in the server save classic.sav (62,952 house tiles; share of tiles that touch a partner):

- One mid-height house type alone: 7 to 11 %, best 22 % (type 2, small block of flats).
- Best family of 4 types (2, 27, 28, 30): 36 %. Best 6 (plus 1, 13): 45 %.
- All 14 office and flat types: about 60 %, 24 % in rows of 3 or more.
- Types 6 and 26 (cottages, villas) are half of all tiles and 70 % touch each other, but they stay separate houses.

So one house or a small family is too little: use one shared system of edges, floor height and roof line for all city
blocks, with heights in two or three fixed steps. First step: two different blocks that fit together, seen in the game.

Order of work for 1.5 (agreed 2026-12-25). Stop, and drop the feature, as soon as a step fails:

1. Two different blocks that fit together, in the game: alone, pair, row, slope. Stop if the joint looks fake.
2. A setting "City blocks: separate / merged", so the old look stays. Since OpenTTD 14 a base set can have parameters
   (changelog: #11347; `extra_params` in `base_media_graphics.h`). They only reach the extra GRF, so the merged houses
   have to replace the normal ones from there. Not tested yet. Older versions show the default look only.
   If it does not work, ask the owner again whether the old look may be replaced.
3. Four blocks in a real city from the server save. The owner decides on the picture, old against new.
4. All 14 types, only after a yes to step 3.

Landmarks, churches, cinemas and cottages do not merge. The fronts must differ (colour, balconies, shops), or it
becomes one grey wall. At most two or three settings in total: each one is a second set of pictures to make and test.

Trees in town plots, parks, monuments and at the roadside (4626, 104626, 204626) still have the old round crowns; the
landscape trees were redone in 1.4. Redo them together with the houses in 1.5 (`tree_embed_scan.py` lists the sprites).

Step 1 done 2026-12-25 (branch v15-blocks, `models/cityblock.py`, sprites 1432 and 1545, temperate only, finished stage only): the
joint works in the game in both directions, in rows, corners, groups and on slopes. L plan with the courtyard at the back, both
fronts on the tile's edge. With only two similar designs a city at 1x turns into a grey carpet, and replacing the towers
costs the skyline: the family needs different wall and roof colours, and towers, landmarks and offices stay.

Second test 2026-12-25: five blocks in different colours (red brick, yellow plaster, turquoise and ochre panels, sand-lime brick), house types
1, 2, 4, 27, 28 and 30 replaced in the save, towers and landmarks kept. No longer grey, but different walls and roofs next to each other
read as neighbours rather than one building, and long rows are rare.

**Decided 2026-12-25: no merging feature and no setting.** Three of the blocks stay as ordinary corner houses: red brick (1545), turquoise
panels (1442) and a three-storey yellow one (1432, which also stands in small towns). Two of a kind may join by chance. Villas with red roofs,
towers and landmarks stay. The other part of 1.5 is new trees in the towns.
