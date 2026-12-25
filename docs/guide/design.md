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
  Landscape trees (`wood_trees.py`): the outline of the species, sky between the leaf masses, boughs that show, light tops and dark undersides.
  The tone of a leaf follows the form of the crown. Random light and dark leaves turn a wood into confetti at 1x.
- **Ground that repeats on every tile** (snow, grass, dirt, fields) needs low contrast and no recognisable motif. Any shape the eye can pick out becomes wallpaper.
- **Station roofs must show the train.** Roof the platform, never the track: a glazed shed over every track (up to 1.3) turned big stations into one
  dark carpet with the trains lost under it. A thing z metres up covers what lies 1.22 z further back, so canopies are low and end short of the platform edge.
- **A station tile is wallpaper.** The game has [four of them](sprite-map.md#stations). Nothing on them may be a landmark: the Stalinist vokzal with its
  spire stood eight times in a row. A ticket hut beside the stairs to the underpass may. One lamp and one bench per tile are enough, no signs, patches or
  odd roof panes: at 1x they become a grid of dots. Check with `station_sheet.py` (12 platforms, 1x, no build needed).
- **One street tree per climate.** The game has a single roadside tree sprite, with and without snow around it: no snow on the arctic one.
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
- **Painted lines need a calm ground.** The meadow grass broke up the stadium's white lines at 1x; the pitch has its own mown turf now (`turf` in `lots.py`).
- **Common buildings must bear repetition.** A house type that fills cities can't be a landmark or carry a hotel's name.
- **One scale.** Storey heights are constants (`FH*` in models/bld.py), all aircraft share one scale, and so do machines and buildings on one tile.
- **Light has a source and stays small.** Molten iron at the tap hole, a flare, a lamp on a mast: yes. Lit window rows, neon and random bright spots: no.
  How to make something glow or blink, and at which size: [glow.md](glow.md#rules).
- **Even quality.** One weak sprite beside good ones is what people notice. Bring the average ones up before polishing the best.
- **Loose material is matte and broken.** Coal, ore and rubble heaps come from `industry_coal.loose_heap()` / `stockpile()`: tipped
  loads at the angle of repose (37 degrees), a crumbly surface, angular pieces that get bigger towards the foot, dust on the yard,
  no sheen. Any gloss, metre-wide facet or ball makes coal look like plastic.
