# Ground: repainting it, and everything that contains it

Ground is painted by Python, without Blender. But roads, track, crossings, tunnel portals, shores, house plots, airport lawns and icons
contain a **copy** of it. So a repaint is always two steps: the ground itself, then everything drawn on it.

## From "I changed ground X" to commands

```bash
. tools/sgfx/env.sh
python3 tools/sgfx/climate_terrain.py a_grass               # 1. paint only the ground (or terrain_gen.py grass, see the table)
python3 tools/sgfx/climate_tilepreview.py qa/flat.png 103981 --n 20      # 2. a flat field at 1x
python3 tools/sgfx/terrain_preview.py qa/hills.png 103981 1              #    the same on hills (not concrete: no slopes)
                                                            #    both are 8bpp at 1x; for a small change of colour --z 2, or 2 for the 1 (32bpp)
# 3. repeat 1 and 2 until it looks right. Then build and look at a large flat area in the game, at 1x
python3 tools/sgfx/reground.py a_grass --dry-run            # 4. shows what else is due
python3 tools/sgfx/reground.py a_grass                      # 5. does it, and checks that nothing is stale
```

**Don't run step 5 before the ground is right:** grids, blobs and wrong brightness only show on a large flat area, and step 5 can take an hour.

| Material | Ids | Paint with |
|---|---|---|
| `grass`; `bare0` bare earth, `bare1` `bare2` regrowing | 3981–3999; 3924–3942, 3943–3961, 3962–3980 | `terrain_gen.py` (looks: `terrain_grass.py`, `terrain_meadow.py`) |
| `rough0`–`rough4`; `rocks`, `rocksb` | 4000–4022; 4023–4041, 4042–4060 | `terrain_gen.py` (looks: `terrain_rough.py`) |
| `concrete` | 1420 and the paved plots | `terrain_gen.py` |
| `field0`–`field8` | 4126–4296, 19 each | `climate_terrain.py` (looks: `terrain_fields.py`) |
| `a_grass` tundra, `a_bare1`, `a_bare2`, `a_rough0`–`4`, `a_rocks`, `a_rocksb` | 100000 + the temperate id | `climate_terrain.py` |
| `snow0`–`snow3` (quarter, half, three quarters, full) | 4493, 4512, 4531, 4550, 19 each | `climate_terrain.py` |
| `t_grass` steppe, `t_bare1`, `t_bare2`, `t_rough0`–`4`, `t_rocks`, `t_rocksb` | 200000 + the temperate id | `climate_terrain.py` |
| `desert0`–`desert3` (`desert3` is all sand) | 204493, 204512, 204531, 204550, 19 each | `climate_terrain.py` |

A set has 19 sprites: slopes 0 to 14, then the steep N, S, W and E slopes. The first id is the flat tile.

## What contains a ground, and in which order it is redone

`reground.py` does all of this. The order matters when you do it by hand:

1. **The ground,** and rough and rocky land with its grass: they are `grass()` with things on it.
2. **Shores, river banks, dikes** (`water_gen.py`, `climate_water.py`).
3. **Roads, track and crossings,** also monorail and maglev: composited again (`infra_post.py`, `mono_post.py`, through `render.sh`).
4. **Tunnel portals with their hoods:** rendered again, compositing is not enough. `infra_tunnel.surface()` maps the painted ground sprite (3981, 4550
   and the climate copies, plus the slope) onto the hillside, the cutting floor and the mound. Always render *all* portals of that climate,
   monorail and maglev included.
5. **Plots, yards, lawns** (`grass_half.py` for the airport's half tiles, `lots.py` for the rest), then **icons** (`icons.py`), then the checks.

- Only *full* snow (4550-4568) is baked into track, roads, crossings and tunnel portals; the game draws those as fully snowed at any
  density. Quarter, half and three-quarter snow are baked into the river banks only
  (`climate_water.py river_snowquarter river_snowhalf river_snowthree`).
- A change of `slope_light()` also shades roads, track and plates on slopes (`infra_post.slope_shade`), shores and banks.

If it is forgotten, the old ground shows as a strip along every line. 1.2's new snow needed the whole round twice.

**Light on slopes** (`terrain_gen.slope_light`): the sunlit side stops at about 1.18 times the flat tile's screen brightness (`LIT_MAX`, and `LIT_CAP` for snow and
sand), as in OpenGFX; the shaded side goes down to 0.75. At 1.43 (up to 1.4) sunlit hillsides looked like strips of another material. `infra_tunnel._light` has the
same numbers.

**Slopes that rise straight towards the viewer** (2, 7, 16) are 8 pixel high strips on screen. As dark as the others they ran through the hills as long
dark bands; `terrain_gen.BAND` gives them half the shade. No track or road can lie on them, so only grounds, shores and rocks follow.

**Fields** (`terrain_fields.py`): one picture per stage on every tile, so whatever has an outline becomes a grid. Rows, drill passes and windrows run along x
and join; haystacks were tried twice and gave dots. The stages differ in colour first: dark earth, brown with a green haze, green, yellow, gold, strips, straw.

## Checks after a repaint

- `python3 tools/sgfx/stale_ground.py REV` compares every baked copy with today's ground at 1x, 2x and 4x. REV is a commit from before the repaint; without
  it, portals and river banks are not checked. On portals 2421, 202393 and 202395 it raises a false alarm.
- `python3 tools/sgfx/stale_ground.py --find REV` looks through *all* sprites for pixels of the grounds as they were in REV.
- It doesn't notice a stale portal *hood* (the sprites with even ids, which hold no whole ground tile): 1.2 nearly shipped with old grass on
  them. Look at the portals in the game.
- **After merging ground branches,** repaint everything and compare with the committed sprites: it must be pixel-identical. That is how we
  noticed two branches that each defined their own `even_points` and `ROUGH` in `climate_terrain.py`; git had merged them without a conflict.

## Lots: lawns and yards that belong to the landscape

A plot must never have a lawn colour of its own: a hard green diamond makes every house look pasted on. `tools/sgfx/lots_spec.py` lists
every sprite that shows lawn or yard, with the ground it stands on (`base`), painted **traces** (trodden paths, bare earth, beds, ruts, puddles)
and **props** (bench, woodpile, washing, well: `models/lots.py`). Coordinates are the tile's metres. `tools/sgfx/lots.py` puts three layers
together at 1x, 2x and 4x: the base ground's own pixels at the same screen spot, the traces (their colours are pixels of other
landscape grounds: bare land, concrete, desert), and the render with its shadow. The render is kept in `sprites/soviet/lots/`.

- After a ground repaint, `lots.py` alone re-makes all lots (no Blender, 10 s); `reground.py` and `rebuild_all.sh` call it.
  `lots.py --check` and `stale_ground.py` say whether it is due.
- Changing a trace needs `python3 tools/sgfx/lots.py ID`; changing a prop, a house or its shadow needs `tools/sgfx/render.sh ID`.
- `flat=True`: a ground sprite of its own under the house. Such a house sprite draws no lawn, and at stages 1-2 the game shows bare land there.
  `flat=False`: the house sprite brings its whole plot, because the game puts the house on concrete, on bare land, or (snowy houses) on the summer ground.
- One sprite, one ground: houses that several climates build (1565, 4442) stand on concrete with trodden earth and beds, the large HQs
  (2618-2631) have planted beds. The tiny to medium HQ grounds, the farm grounds and the airport lawns have climate copies (`src=` shares the
  render; the airport's go through the extra grf, see [build.md](build.md)). The game never draws snow on an airport.
- In a model, `kit.LOT` is true while a lot renders: draw no lawn and no soil then. render.py adds a shadow catcher instead.
- finish.py treats pixels in which the ground shows as ground (no grade, the ground's 8bpp dither in step with the tiles around).

## How the grounds are painted

- **Ground that covers the map:** a tile sprite repeats, so any blob with an outline (snow patch, dome, haystack) turns into
  a pattern. Judge a 20 x 20 field at 1x first, then hills. The opposite fails too: detail finer than a 1x pixel
  averages out, and white crumbs on olive came out as concrete grey; sharp or bold patches turned into camouflage, and a closed grey
  three-quarter cover drew a hard band round every hilltop. What works (climate_terrain.py): closed,
  clean bluish-white drifts of a quarter to an eighth of a tile with warm straw tips standing out of them, so that the two differ in hue and
  the mean is a warm white, not grey (`SNOW_LOOK`); slow waves held to a budget, least for those that line up from tile to tile (`calm_waves`, `SNOW_BUDGET`); and a snow cover that follows the *height* on slopes
  (`terrain_gen.HEIGHT_LEVELS`): the foot of a slope has its own density, its top edge the next one, as the tiles above have, so the snow line has no
  edges above the first quarter. River banks take the same mix (`water_gen.land_at`).
  On the sunlit side of snow the crest and toe lines of slopes drew a white lattice of tile outlines: `terrain_gen.CAP_CREASE` weakens them there.
- **Boulders on rocky tundra** are terrain_rough's, darker and with snow on their backs (`climate_terrain.boulder_layer`). The overlays for rocks
  under snow (`climate_water.py landrocks`) come from the same function: change both together. Many small stones with white tops read as litter at 1x.
  Regrowing land (bare1, bare2 and the climate copies) uses the same method (`terrain_gen.even_field`, `REGROW`): the stages differ in their mean
  colour, the patches have soft edges and never show pure soil or pure grass.
- **How the full grass is made:** `terrain_meadow.py` paints tufts and undergrowth blade by blade on the screen's 1x pixel lattice (so a stroke
  survives the shrink to 1x), then `terrain_grass.py` lowers the contrast a little (`CALM`) and sets the slow waves to `GRASS_BUDGET`. What gives the
  tile grid away is the few longest waves, not detail: waves of 1 to 2 per tile and those along the tile's directions get almost nothing. Hue may
  drift far less than lightness, or the meadow gets rusty and teal patches. Tufts in loose groups on open turf were tried and dropped: one gap
  per tile, and the eye finds it on every tile. Judge a ground on a large flat area at 1x first, then at 4x, never on a single tile.
- **Lines from nowhere:** a repeated tile also repeats every chance row of plants: along the tile edges and straight up, down or across the screen such a
  row runs on through the whole map as a line. `climate_terrain.even_light` takes out those rows and all waves longer than a quarter tile.
- **Rough and rocky land** (`terrain_rough.py`) is `grass()` plus single plants, stones and a log drawn at their height; each keeps clear of the tile edge by its
  own size (`fits`). After changing `grass()`, repaint them (`terrain_gen.py rough0 rough1 rough2 rough3 rough4 rocks rocksb`). OpenTTD draws 4000, 4019 and 4020 twice
  as often as 4021 and 4022.
- **Rocky land** has two sets on a chessboard of tiles, 4023-4041 and 4042-4060, switched on in `extra-rocks.pnml` for all three climates. The
  climate copies of the second set (`a_rocksb`, `t_rocksb`) come through the extra grf (`climate_extra.pnml`), because the base set's climate files
  can't hold those ids. A landscape NewGRF that replaces 4023-4041 but not 4042-4060 would get half of our rocks between its own: add its id to the
  list in `extra-rocks.pnml`. Rocks in the desert and under snow are one overlay per slope: the engine has no second picture there.
- **Laying out stones** (`terrain_rough.scatter`): what shows the repeat is one large or oddly shaped stone, a gap in the same place, or a row
  running on over the tiles. So: many stones of middling size, gaps measured over the tile edges, the second set kept off the lines of the first.
  The flat tile's seed is the best of 18: the one where, blurred at 1x, no spot stands out. Then look at a whole field. No stone may hang over the tile's outline: it would be cut there.
- **Desert rocks** (`ledge`, `shard`): tilted, eroded beds of sandstone with a soft skirt of sand and a shadow. Straight, even beds read as sandwiches.
  The same function paints the overlays (`climate_water.py desertrocks`) and the rocky steppe.
- **Desert sand** (`climate_terrain.sand`): fine warped ripples and grain, and hardly any slow drift (`DRIFT_SAND`). Broad ripples made wallpaper.
  `loose_sand` is the older, coarser sand, still used between the steppe's plants.
- **Slope light:** lit slopes are capped per material (terrain_gen.LIT_CAP; for pavement and asphalt infra_post.LIT_CAP_*), and the shade has a
  soft floor (`shade_floor`): the steepest slope keeps about 0.68 of the flat tile's screen brightness, the others lie in order above it
  (0.75, 0.80, 0.90), so hills read without black wedges. `infra_tunnel._light` repeats the formula, because Blender's Python can't import it.

**Thin snow must stay dark.** The ground gets its quarter and half snow one level below the snow line, but the game keeps roads, track, plots and
houses there free of snow. In white half snow they look like dark islands. Brightness at 1x: tundra 93, quarter 124, half 170, three quarters 220, full 226.
Soft edges, too: crisp little snow patches looked like gravel. Industries have one sprite for all heights:
[alignment.md](alignment.md#snow-on-sub-arctic-industries) says which are snowy.

## Ground in 8bpp, and outlines at 4x

- **8bpp of ground** (`finish._solve_ground`): the hue is fixed first (only palette entries near the colour's own hue, no blue-greys), then a regular
  4 x 4 dither of two entries, usually one tinted and one grey of the same lightness, meets lightness and chroma. Desert sand (`sandground`) takes
  two sand colours and no grey: the greys drew a grid of dots over large deserts. Nearest colour alone turned tundra
  mustard, ploughed soil slate and green fields teal. Water edges use it too, and the untouched ground round roads and track gets exactly the
  tile's own indices (`on_ground`).
- **Ground outlines at 4x:** ground tiles copy OpenGFX's 1x outline, which blown up is an 8 x 4 px staircase
  wherever two different grounds meet. finish.py fills the stair notches at 2x/4x (outline only grows, so no
  gaps). Unreplaced OpenGFX grounds that are copies of one we replaced (the paved plot of the palace, cinema,
  offices) get our sprite automatically (`palettize.ground_aliases`). Overlays cut by a tile outline (track
  and tram overlays, junction pieces) get the same notches filled from their uncut render
  (`infra_post.fill_notches`, run by `infra_post.py --zooms`). Only ever add pixels: smoothing the foundations by removing some made them flicker.

## Water

- Water pixels must keep OpenGFX's animated palette indices (217–223); 32bpp water carries an
  8bpp mask with those indices (water_gen.py). An animated pixel can only change the *brightness* of OpenTTD's navy,
  never its hue.
  - Every water pixel animates. Mixing in still, grey pixels to get another water colour read as noise at 4x and in canals;
    the code is still there for experiments (`STILL_WATER=1`). The lighter shore band is a soft brightness lift
    (`SHALLOW_LIFT`),
    almost a quarter tile wide (`W0`). More lift than about 0.6 turns it into a bright blue halo. Ripples or stronger swell on the open sea were tried
    for 1.5 and dropped: one sea sprite repeats on every tile, so any stroke the eye can pick out becomes wallpaper.
  - Sprites that hold water have their own zoomed-out levels (below).
  - palettize.py writes an aqueduct's meta without them: run trams_water.py after it (`render.sh` and `rebuild_all.sh` do). Never run `water_restyle.py` on aqueducts.

**Zoom levels.** OpenTTD makes zoomed-out views by point-sampling the 1x sprite, so per-pixel detail
sparkles there. Give water sprites explicit out-2x/4x/8x levels (palettize `OUT_ZOOMS`, `water_zoomout.py`)
with the detailed pattern point-sampled from 1x: animated at out 2x, frozen at out 4x / 8x (palette
animation frame 0 baked into RGB, no mask; 8bpp: nearest non-animated colour), so the far view does not move. Only sprites that contain water get
out levels; giving them to land overlays (banks, dikes, rocks) produced a dotted blue line along river banks.
