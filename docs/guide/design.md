# Design rules (from the feedback on 1.0 to 1.2)

**1x first.** Most people play at 1x. A sprite must be recognisable there before any detail at 4x counts: one clear shape, a few areas of clearly
different brightness, and no texture finer than a pixel.

- **People are sculpted, never put together from tubes and balls.** The first company statue looked like two shop-window dummies. Build a
  figure from many body masses melted into one skin, with hands, a face and heavy folds (`models/sculpt_a.py`, `mon_memorial.py`,
  `mon_square.py`), and check the black silhouette at 4x and 1x before any detail: a figure is only 20 pixels tall at 1x.
- **No bare geometry.** Every box, cylinder and cone needs something that says what it is: a door, a ladder, a pipe, a railing, vents, a sign. A plain grey box
  on a roof reads as a mistake; with a door and louvres it is a machine room (`industry_detail.py` has such parts).
- **Roofs by real material.** Flat roofs: a mix of weathered grey felt, gravel, dull aluminium paint and only some fresh black bitumen (`ROOF_OF`). Pitched roofs: grey slate, or iron painted red-brown or green.
  Not one colour for all ([ROOF_RESEARCH.md](../design/ROOF_RESEARCH.md)).
- **No sphere trees or bushes,** anywhere. Use leaf cards from `treeplace.py`, uneven shapes, and a colour per species.
  Landscape and town trees (`wood_trees.py`, tables TREES and TOWN): the outline of the species, sky between the leaf masses, boughs that show, light tops and dark undersides.
  The tone of a leaf follows the form of the crown. Random light and dark leaves turn a wood into confetti at 1x.
- **Ground that repeats on every tile** (snow, grass, dirt, fields) needs low contrast and no recognisable motif. Any shape the eye can pick out becomes wallpaper.
- **Station roofs must show the train.** Roof the platform, never the track: a glazed shed over every track (up to 1.3) turned big stations into one
  dark carpet with the trains lost under it. A thing z metres up covers what lies 1.22 z further back, so canopies are low and end short of the platform edge.
- **A station tile is wallpaper.** The game has [four of them](sprite-map.md#stations). Nothing on them may be a landmark: the Stalinist vokzal with its
  spire stood eight times in a row. A ticket hut beside the stairs to the underpass may. One lamp and one bench per tile are enough, no signs, patches or
  odd roof panes: at 1x they become a grid of dots. Check with `station_sheet.py` (12 platforms, 1x, no build needed).
- **One street tree per climate.** The game has a single roadside tree sprite, with and without snow around it: no snow on the arctic one.
  Eight of them stand on one road tile: keep the crown narrow (under 8 m), or the row hides houses and vehicles.
- **It must be obvious which track is connected.** No ballast, shadow or beam where no track is built, and clean ends. Test with
  the connection patch and a blind test ([qa.md](qa.md)).
- **Future transport looks as if the Soviet Union had built it:** precast concrete beams on piers, brutalist stations, steel, tiles and mosaics, not glossy
  science fiction. Railway, monorail and maglev must be told apart at a glance ([MONO_DESIGN.md](../design/MONO_DESIGN.md)).
- **Yards show people, not a colour.** The lawn is the landscape's; what makes it a yard is a path to the door, bare earth where one walks, a bed, a
  woodpile, a bench. Few things, different for each house type, soft edges ([lots](ground.md#lots-lawns-and-yards-that-belong-to-the-landscape)).
- **Slopes must read.** The player has to see hills at 1x, as in OpenGFX, but as soft shading, without hard bands or burnt-out white.
- **Signs say something real,** in correct Russian, and rarely the same thing twice in view. Empty boards and random mosaics look cheap at once.
- **At most one slogan and one flag per industry.** OpenTTD repeats tiles: a slogan on a tile that a layout uses twice hangs there twice. So a slogan, flag
  or star only goes on a tile that occurs once in every layout (count them in OpenTTD's `build_industry.h`); repeated tiles get a working sign
  (`industry.sign()`): the department, a safety notice. No number either, or both shafts are "No. 1".
- **Signal boards belong on one side.** A one-way path signal's no-entry board faces only the trains coming from behind; from the front one sees its bare
  back plate, square on the mast. Compare every direction with OpenGFX.
- **Tall industry needs structure up to the top.** The steel mill was sent back for plain one-coloured shapes, mostly on the roofs. Platforms, railings, pipes,
  hoists and bands fixed it; judge the top third of a building first, that is what players see.
- **Engines differ in outline, roof and light band.** At 1x a stripe under 0.45 m does not exist. No two engines that can be bought in the same
  climate share the same row of the [table below](#how-the-engines-differ); company colour keeps the largest painted area.
- **Painted lines need a calm ground.** The meadow grass broke up the stadium's white lines at 1x; the pitch has its own mown turf now (`turf` in `lots.py`).
- **Common buildings must bear repetition.** A house type that fills cities can't be a landmark or carry a hotel's name.
- **One scale.** Storey heights are constants (`FH*` in models/bld.py), all aircraft share one scale, and so do machines and buildings on one tile.
- **Light has a source and stays small.** Molten iron at the tap hole, a flare, a lamp on a mast: yes. Lit window rows, neon and random bright spots: no.
  How to make something glow or blink, and at which size: [glow.md](glow.md#rules).
- **Even quality.** One weak sprite beside good ones is what people notice. Bring the average ones up before polishing the best.
- **Loose material is matte and broken.** Coal, ore and rubble heaps come from `industry_coal.loose_heap()` / `stockpile()`: tipped
  loads at the angle of repose (37 degrees), a crumbly surface, angular pieces that get bigger towards the foot, dust on the yard,
  no sheen. Any gloss, metre-wide facet or ball makes coal look like plastic.

## How the engines differ

What a player sees at 1x. Check a change with `cc_sheet.py`, all engines of the climate side by side, in a dark, a bright and a pale company colour.
CC = company colour. T = temperate, A = sub-arctic and sub-tropical, all = every climate with monorail and maglev.

| First id | Prototype | Climate | Roof | Light paint | Outline |
|---|---|---|---|---|---|
| 2929 | M62 (two engines) | T | black, two fans | yellow belt, V on both fronts | square box |
| 2933 | TEP60 | T | CC | cream upper body with portholes, moustache | both noses round |
| 2941 | 2TE10L | T | light grey, black chamber with one huge fan | yellow under the roof, yellow nose | short blunt nose |
| 2949 | D1 | T | aluminium, ventilators | cream belt under the windows | round front |
| 2957 | DR1A | T | grey, black radiator box | white window zone | raked front, black mask |
| 2937 | VL10 (two engines) | T | red oxide, resistors | yellow sill belt | two pantographs, sunk machine roof |
| 2973 | ER2 | T | grey, ventilator boxes | yellow front panel, thin cream belt | flat front, one pantograph |
| 2965 | ER200 | T | CC | white belt and nose, black ribbon | long wedge, one pantograph |
| 3065 | ChME3 | A | light cab roof | yellow belt and railings | low hood, tall cab |
| 3033 | TE3 | A | CC | yellow belt round the bonnet | bonnet nose |
| 3017 | 2TE116 | A | black, light chamber with three fans | cream arrow | raked nose |
| 3025 | 2TE121 | A | dark, chamfered, four fans | light grey lower body | angular, black screen |
| 3049 | TEP70 | A | grey, four fans | white upper body, white beak | raked beaks |
| 3053 | GP1 | A | CC, aluminium turbine housing | cream moustache | round nose |
| 3061 | TE109 | A | bright aluminium, two grilles | cream belt | square box |
| 2981 | X2001 | all | white | none, black ribbon round the ends | capsule |
| 2985 | Millennium Z1 | all | CC | white nose and window zone | bullet |
| 3009 | Lev1 | all | black, two grilles | yellow ends, black ribs | armoured box |
| 3013 | Lev2 | all | CC, walkway | white domes with one lamp | barrel |
| 2993 | Lev3 | all | CC | white flank and nose | wedge with tail fins |
| 3001 | Lev4 | all | white, CC spine | white back, black belly | the Buran orbiter |

## How the aircraft differ

At 1x a fuselage is 4 to 9 pixels thick: only the outline and the large areas of white, bare metal and company colour (CC) count. No two types share both.

| First id | Type | Paint | Outline |
|---|---|---|---|
| 3773 | Li-2 | bare metal, CC line and rudder | straight wing, two radials |
| 3805 | Il-14 | white / CC / metal, CC cowls, white fin with a CC band | the same, larger |
| 3765 | An-24 | CC tail and outer wings (polar air service) | high wing |
| 3741 | Yak-40 | CC lower half | stubby, straight wing, three tail jets |
| 3853 | Il-114 | CC keel and cowls, white wing | low wing, turboprops |
| 3885 | An-38 | CC body, white wing | tiny, twin fins |
| 3845 | An-180 | CC fin | propfans at the tail |
| 3781 | Tu-134 | thin CC line, CC fin, grey tailplane | slim, glass nose, wheel pods |
| 3861 | Tu-334 | whole tail and engines CC | short and fat |
| 3797 | Tu-154 | CC fin and middle engine in one block | three tail jets, wheel pods |
| 3749 | Il-62 | white fin with a CC band, CC engine rings, bare lower half | four tail jets, long |
| 3789 | Il-86 | CC line and fin, bare engines | four wing jets |
| 3829 | Il-96 | CC lower half | four white wing jets, winglets |
| 3877 | Tu-304 | whole tail CC, no line | two huge engines |
| 3757 | Tu-144 | all white, thin CC line, fin band | double delta, canards |
| 3837 | Tu-244 | bare metal delta, CC fin | the longest |
| 3821 | Tu-444 | CC back, dark delta | small, T-tail |
| 3869 | Tu-2000 | black nose and edges, CC twin fins | wedge |
| 3813 / 3893 | Mi-8 / Mi-38 | CC below / CC above | round pod / long, T-stabiliser |

Both helicopters are centred on their mast (`MAST_X`), not on their outline: the game draws the one rotor sprite (3901-3904) over the vehicle's centre in all eight directions.
