# Rules that keep sprites lining up

## Camera, ground tiles, houses

- **Camera:** orthographic at (60°, 0, 135°), tile = 16 × 16 m; one tile side = 45.25 px at 1x, rendered at 4x.
  - The world origin is the tile's north corner (the top vertex of the diamond).
  - Only the +X face (lower left), the +Y face (lower right) and the tops are visible: put the detail there.
- **Ground tiles:** OpenGFX's exact 64 × 31 diamond at offset (−31, 0), with the same outline on every one
  of the 19 slope shapes. Painted generators copy OpenGFX's outlines pixel for pixel. Ground jobs rendered
  in Blender need `alpha=200`.
- **House table:** each house sprite has a dx/dy offset and a bounding box in `town_land.h`. Shift the model
  to match (for example `stalin_spire(ox=…)`). Multi-tile buildings are cut into tile parts with
  `part=(px, py)` (see models/town.py).
- **Thin details at 1x:** wires and cables come out 2–3 px wide in 8bpp. Accept that, or draw them as single pixels.
- **Faces in one plane render pure black.** Where two boxes overlap and share a face plane (parapet corners, coping lines, a sign on
  a wall, two decals in one place), each hides the light from the other in Cycles. `decoplanar()` in models/industry.py moves
  such faces 0.2 mm apart at the end of a build. Industry models call it themselves; any other builder gets it with the decorator
  `@site.apart` on its `build()`. Use it in new model modules.
  Check with `black_scan.py` after rendering (`--all` for every sprite). Tunnel mouths and steam locomotives are meant to be dark.
- **Cutting a model at a tile edge:** `town._clip()` closes the cut with a face. On foliage made of thousands of leaf cards that gives
  big black polygons, so leaf materials and objects carry `open_cut` and are cut but never closed. Set it on new foliage.

## Company colour

Paint the part magenta (#a800a8 / #ff00ff) AND set `cc=True` on the job (small cloths and stripes: also `cc_clean=True`, or their
edges keep purple pixels in every company's colour). Without the
flag the magenta stays raw in 32bpp; [a scan](testing.md#all-checks-at-once) catches it. Only for things a company owns (vehicles, HQ,
stations, airports, docks, depots): industries have no owner, so OpenTTD paints their mask in a random bright colour.

## Vehicles

- Build them driving towards +X, centred on the origin.
- The jobs give `dir` 0–7 (N, NE, E, SE, S, SW, W, NW) and `scale`.
- Trains are 8 m long and stretched by √2 on the diagonal views.
- Per-direction shifts must match OpenGFX's, or wagons float above the rails (see jobs_rail.py).

**Vehicles in the wrong lane.** A vehicle's lane comes from its game position, but where it appears comes
from the sprite's offsets. Rotating a model around the origin is not enough. Measure every vehicle sprite
against OpenGFX's per direction (horizontal centre and bottom edge): `tools/sgfx/roadshift.py --write` writes
`veh_shift.json`, jobs pass it as `wshift`, and render.py applies it. Trains have the same
correction (jobs_rail.py); ships follow the game's own box ([below](#ships)). Re-measure after re-rendering: every direction should be within
0.5 px. The measure follows the outline, so a new hull shape can move it although the ship is centred: look before you write
the result back with `--write`.

**Contact shadow.** Road vehicles (jobs with `shadow=True`) get a soft dark patch under them: render.py writes the vehicle's outline on the road
(`qa/r/foot/`), palettize.py lays the shadow under the finished sprite at every zoom (`veh_shadow.py`: darkness, blur). The vehicle's own opaque
pixels and its company-colour mask stay the same. The sprite gets 1-2 px bigger, so tools that measure where the vehicle stands read `body` from its meta
file, not `base`. 8bpp has no half-transparent pixels: there only the gap under the vehicle is filled, in one dark grey.
A road vehicle has one sprite per direction, flat or on a slope, so the shadow can't tilt with the road.

## Road and rail depots

`models/depots.py`: garage, engine shed, monorail and maglev hall. With the gate towards the viewer (SE, SW) a depot is two sprites with the vehicle between
them, with the gate behind (NE, NW) one sprite over the vehicle.
- *back* owns all that a vehicle hides: floor, far wall, and the far jamb and leaf of the gate. *front* owns roof, lintel, near jamb and leaf, near wall. Each is
  rendered with the other casting its shadow, so the inside is dark. The far jamb in *front* would lie over a train leaving the gate.
- Everything stays inside the tile, also open gate leaves. A hall must be closed from u = 1.5 on (rail): a vehicle vanishes only when it is that deep inside.
- A catenary mast stands at the gate, and the game can't sort it against *front*. The outermost screen columns therefore belong to *back* (`depots.after()`).
- `garage_ai` is the test yard: every rail and road type, four directions, vehicles going in and out.

## Ship depot

Two tiles, three sprites per axis (`ship_depot` in models/industry_airport.py): *back* (box along the rear edge of the south tile), *north* and *front*
(boxes along the front edges of the two tiles). Ships are drawn after back and before north and front, on both tiles.
- The north tile has no back sprite: whatever north shows covers the ship. So the hall there is cut open at its gateway, and its dark inside belongs to
  *back*, which reaches over into the north tile.
- The game has no fixed order for *north* and *back* (one is behind along x, the other along y). No pixel may be in both, or it flickers when a ship
  passes: each is rendered with the other as a holdout, and `bridge_joints.py` gives the soft edge pixels that are left in both to one of them. `depot_ai` is the test yard ([testing.md](testing.md#test-games-by-subject)).
- Ships appear and vanish at the middle of the north tile. Their hulls lie on the middle of the basin (below).

## Ships

The origin of a vehicle's sprite is the corner of its bounding box, not its position: for ships 3 units back on both axes on the diagonal views and 16 units
back along the axis on the axis views. `jobs_rail.ship_shift` undoes that and puts the middle of the hull on the same point in all eight views. Do not match
OpenGFX's offsets view by view, as 1.4 did: they differ by up to 5 units, so a ship jumped when it turned, and the north-west view hung over the parapet of an
aqueduct and under the front quay of the depot. A long ship at a dock still reaches some units into the dock's tile when it lies head on: it is longer than a tile.
Test yard with all headings, docks on four sides, locks and aqueducts: `LAND=generated YEAR=1990 yard.sh BUNDLE OUT tools/sgfx/ship_ai`.

## Track, crossings, junctions

**Level crossings.** Build the crossing's rails from the plain track's own geometry, not a copy. A copy drifts
(ours sat 0.5 m low), and in the isometric view a height error looks like a sideways shift.

**Junctions.** A rail tile is one combined ground sprite plus rails-only overlays drawn on top. An overlay must
never draw sleepers over a rail of a track drawn earlier: move those sleeper pixels into the junction ground
sprites. `track_sheet.py` / `track_check.py` check all 63 flat combinations (0 covered rail pixels).
A junction ground is shared by many combinations, so whatever it holds of a piece also shows where that piece
isn't built. For raised track (monorail, maglev) keep it empty and shape the beam so the overlays need no
help: thin where pieces meet or cross, deep only over the piers (`infra_mono.haunch`, `mono_check.py`).

**Raised beams beside a foundation.** Foundations are drawn after their flat neighbours, so their ground covers whatever sticks up
across the shared edge, such as a raised beam. Straight monorail and maglev track on slopes therefore runs on a little past its tile
(`PAST` in `models/infra_mono.py`). Don't do that for flat, curved or junction pieces: the ends stick out as spikes where the next piece turns off.
What remains visible: [engine-limits.md](engine-limits.md#track).

## Bridges

- **Rail bridge heads end at the tile's edge,** where the camera sees it (`cut_at_edge` in `models/infra_bridge.py`), and use the plain track's exact
  geometry (`ballast()`, `sleepers_rails()`), never a copy. A head is drawn after the flat tile in front of it, so rails that ran 1.4 m past the
  edge covered the first piece of *diagonal* track there (found by the owner in 1.2.1). Test with
  [diagonal track in front of everything](testing.md#diagonal-track-in-front-of-everything).
- **Bridge colours come from the game.** OpenTTD draws bridge types 3, 5, 7, 8, 11 and 12 with the recolour sprites 796-801 (`sprites/base/base-0775-recolor.pnml`), which
  remap 0x46-0x4F. Bridge jobs with `paint=True` render their steel magenta; palettize.py puts it on that ramp (32bpp: a mask with 0x4A and the light as brightness).
  Unmapped it is red oxide (types 4, 6, 10); CONCRETE is grey (3, 12), YELLOW our weathered green (5, 11), BROWN brown (7), RED ochre (8). Town houses use the same
  recolours, and so do the bridge pictures in the build menu. finish.py keeps every other bridge pixel off the ramp (`OFF_PAINT`).
- **Suspension bridge pieces.** Pylons stand where the engine puts the pillars: at the south end of A and D, the north end of B and C, both ends of E. The cable is at the deck
  between C and D, because lengths 7, 11, 15 ... put the plain concrete deck there.
- **Piers stand at the joints of the tiles.** The engine draws one pier sprite per tile and, where the ground slopes, only its northern or southern half
  (`half_pillar_sub_sprite`). So types 1, 2 and 9 have half a pier at each end of the tile, cantilever and tubular bridges (which get no pier in the first tile) a whole one at
  the north end, the wooden bridge half a trestle bent at each end; the aqueduct uses the concrete bridge's piers (93406, 93407: re-render them with 2505, 2506). A track or road
  that crosses below runs through the middle of its tile, so a pier in mid-tile stands on it, and on slopes it was cut in two. Nothing may reach past the tile's edge or join
  the two ends. The segments repeat every level: no collars or caps. Test with `under_yard.sh` ([testing.md](testing.md#bridges)).
- **One front piece for rail and road.** 2549/2550, 2497/2498 ... are shared, so the deck's front edge must be at the same place for both (`W1` for the wooden deck).
- **Bridge joints:** the engine can't sort a front girder against the southern ramp or the next far girder. The overlap that closes the
  seams flickered there, so `bridge_joints.py` gives every shared pixel to one sprite.

## Signals

OpenTTD's signal slots are named by the direction of the train they protect
(OpenGFX's `tmpl_signals` comments: "ne-sw", "sw-ne", ...). For every slot the lamps must face that approaching
train, exactly like OpenGFX's sprite for that slot. Our two Y-axis slots were mirrored, so players read the
travel direction backwards. Check every slot side by side with OpenGFX in game (`signal_ingame.sh`,
`signal_sheet.py`). Different signal types (path vs one-way path) must be distinguishable at a glance.
Which side of the track they stand on is the player's setting, not the set's ([engine-limits.md](engine-limits.md)).

## Smoke

Industry smoke and sparks spawn at positions fixed in OpenTTD's code
(industry_cmd.cpp): the power station plume at tile (15, 14) and 59 px up, the copper mine puff at (6, 6)
and 43 px up. Either put the chimney there or start the smoke sprite at your chimney (the plume sprites'
own offsets). Smoke sprites shared with crash smoke can't move, so move the model instead.

## Snow on sub-arctic industries

One rule, set by where the game founds each industry (`old_snow` in `models/climate_industry_common.py`):

- Forest: always above the snow line, so deep in snow.
- Farm: always below the snow line, so no snow at all, buildings or grounds.
- Gold mine, paper mill, printing works and the arctic copy of the oil wells: either side of the line with one
  set of sprites, so a thin old dusting in patches on roofs, over bare yards. Never closed white sheets.
- Sprites shared with the other climates (coal mine, power station, food plant...): bare.
