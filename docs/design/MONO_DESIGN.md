# Monorail and maglev: design evaluation

The pictures named here (`qa/mono/...`) are not in the repo.

Owner's asks (2026-12-23): replace every OpenGFX monorail/maglev sprite; don't repeat the railway's traps
([alignment.md](../guide/alignment.md#track-crossings-junctions)); the diagonal and half-tile pieces must not form "triangles" that hide whether track
is connected; build it as if the Soviet Union had built these networks itself ("probably more concrete");
monorail, maglev and railway must be told apart at a glance. Acceptance test: in a screenshot of random
connected and deliberately disconnected pieces a player sees at once which are connected.

## 1. How OpenTTD draws these rail types (rail_cmd.cpp, OpenTTD 16.0)

`DrawTrackBits()` (base rail types, no NewGRF overlay):

- One track bit, X+Y, N+S, W+E on flat ground: ONE combined sprite (`track_y + 0..6`, `track_ns + 0/1`):
  ground and track together.
- Every other flat combination: a **junction ground** sprite chosen only by the tile edge that no track
  reaches (`GetJunctionGroundSpriteOffset`: NE, SW, NW, SE free, or all reached; 5 sprites shared by 50
  combinations), then one **overlay** per piece in the fixed order X, Y, N, S, W, E (`single_x ..`).
- Slopes: one sprite per slope (`_track_sloped_sprites`), one track only. Half-tile foundations: the lower
  part with the plain sprite, the upper part is a sloped sprite clipped by `_halftile_sub_sprite`.
- Snow / desert: + `snow_offset` (26); bare land: the grass sprite recoloured.
- Stations use the plain X/Y piece as ground; depots SE/SW too (NE/NW stand on grass).

Why OpenGFX's (and our first draft's) junctions show triangles: the junction ground must carry the bed
(ballast) of every piece that **may** lie on it, because overlays drawn later must not paint ground-level
bed over the raised track of pieces drawn earlier. So a tile with X and N shows the bed of the W piece
too: X, N and the phantom W bed close a triangle, and the eye reads a closed loop that isn't there. A
diagonal piece alone sits on its triangular half of the tile. Sheet of the first draft:
`qa/mono/design_A_junctions.png` (beds in the junction grounds).

## 2. Options

| Option | Junction ground | Connection clarity | Cost |
|---|---|---|---|
| A. Bed (gravel / footing strip) + beam, like the railway | beds of the whole class: triangles, hexagons | poor: phantom beds look like track | done (first draft) |
| B. **Beam on piers over the plain ground, no bed** | plain ground, nothing else | the beam is the only mark; ends visible | chosen |
| C. Bed only under its own piece, in the overlay | impossible: a later overlay's bed would cover earlier beams (draw order) | - | - |
| D. Low contrast bed (grass-coloured) + beam | still triangles, only fainter; wrong colour on snow / desert / tundra | medium | |

Chosen: **B**. Details that make connections readable:

- Every piece ends exactly on the tile edge, cut along it (no run-on past the edge): two pieces meeting
  at an edge join flush (same height, the beam's joint line on top), a piece without a partner shows a
  bare beam end. The raised beam near the upper tile edges is kept above the tile outline (`keep_above`,
  as the level-crossing barriers), so the joint is not cut away.
- Expansion joints (dark lines on the top) at both tile edges and in the middle of straight pieces: the
  joint pattern repeats along a connected line and stops at a loose end.
- **Junction grounds are the plain ground, nothing else.** A junction ground is shared by up to 26
  combinations, so whatever it holds of a piece also shows on tiles where that piece isn't built. The first
  version put cut-out flank bits there; the review found them in game as grey wedges, floating footings and
  dark ticks beside the beams (7162 px mono, 6149 px maglev at 4x over all combinations, up to 533 px on one
  tile; this file used to call them "a few pixels each", which was wrong). They are gone (0 px).
- **Haunched beams instead of cut-out bits.** A later overlay's flank must not cover the top of an earlier
  beam, so that part of the flank is cut out of the overlay (`mono_post.py`, the notch). If the earlier piece
  isn't built, the notch stays open and the ground shows through. The beams are therefore deep only over
  their piers and thin (0.3 m) at the tile edges and in the middle of straight tiles, exactly where pieces
  meet or cross (`infra_mono.haunch`): the open notch is a hair line under the top edge. `mono_check.py`
  counts it honestly as "open" (see section 6). Beam tops covered by something drawn later: 0 px.
- **Shared tops at crossings (1.2.1).** The overlays are stacked in a fixed order, so with full edges and lanes on every
  piece the last one cut straight across the others. Now a piece looks different where its top lies on the top of a piece
  drawn *before* it (`mono_post.joined_top`): bare concrete, its own lanes, the other piece's lanes (`LANE`: 0.7 monorail,
  0.5 maglev) and only a trace of its own edges and joints (`FAINT`). Later pieces need no care, they paint over it anyway.
  The sprite is the same whether the other piece is built or not, so faint lane stubs remain where it isn't; at full
  strength they were dark ticks. `mono_check.py` counts lanes that stop inside a junction as "cut".
- Shadows: one pool under each haunch, the same in the plain sprites and in the overlays, none at the joints
  (there it would lie under the tile's other pieces and come out in scraps). W and E pieces, which run
  straight up the screen, have **no shadow in any sprite**: it falls beside the beam, across the other pieces
  of the tile, so the overlays could only draw it in blocks with gaps.
- Dark steel edge angles along both top edges outline the beam. The monorail's are darker and wider on snow and
  tundra (`MONO_EDGE`), where the beam is close to the ground's grey in 8bpp; its sub-arctic overlays are own
  sprites (101087-101092). The maglev overlays are one set for all climates, so its edges are the same everywhere.
- Piers every 8 m on straight pieces (4 m from each edge), one in the middle of diagonals: they give the
  height and are never inside another piece's beam footprint in any combination.

Mock and test sheets (built sprites, `tools/sgfx/mono_check.py --sheet`, `tools/sgfx/mono_layout.py`):

- `qa/mono/design_A_junctions.png`: first draft (beds), all 63 combinations, both rail types.
- `qa/mono/design_B_junctions.png`: chosen design, all 63 combinations, both rail types.
- `qa/mono/clar_mono_1x.png`, `clar_maglev_1x.png`, `clar_*_4x.png`: random map (seed 3) of connected and
  disconnected pieces; `clar_mono_seed3_1x_answer.png` marks every end without a partner in red.

## 3. What the Soviet Union actually built (research)

- **Maglev.** VNIIPItransprogress (Soyuztransprogress, Ministry of Oil and Gas Construction; led by Yuri
  Sokolov) built the TP-01 test vehicle, first run 1979 on a 36 m track at the Gazstroymashina plant, then
  on a test guideway at Ramenskoye near Moscow (about 120 m; other sources 180 m, later 850 m). TP-05 (1986)
  was the last and most advanced prototype: aluminium body, electromagnetic suspension with a chain of
  small magnets, propulsion by a linear induction motor with the reaction rail on the guideway. A line
  Yerevan - Abovyan (towards Sevan) was started in the Armenian SSR in 1987, planned for 1991 at up to
  180-250 km/h, and abandoned after the 1988 Spitak earthquake cut the funding.
  Sources: [Techinsider: Soviet maglev, 25 years under cellophane](https://www.techinsider.ru/technologies/58629-sovetskiy-maglev-25-let-pod-tsellofanom/),
  [Wikipedia: Maglev (history, USSR)](https://en.wikipedia.org/wiki/Maglev),
  [Railway Supply: Soviet maglev, were there any chances?](https://www.railway.supply/soviet-maglev-were-there-any-chances/).
  The partly built concrete trestle of the Yerevan line is mentioned in several popular accounts; I could
  not confirm its form from a primary source, so the guideway below is an interpretation, not a copy.
- **Monorail.** Soviet monorails stayed concepts and test lines: an experimental line in Kamchatka (1950s),
  planned passenger lines for Karaganda, Magnitogorsk and Miass (1950s-60s, not built), a 525 m test loop
  with a linear motor by Kiev Polytechnic and the Dzerzhinsky plant (1967), a magnetically supported
  monorail planned for Alma-Ata (1977, not built). Source: [Wikipedia: Monorails in Russia](https://en.wikipedia.org/wiki/Monorails_in_Russia).
  The straddle-beam type (ALWEG, precast concrete beams on piers, e.g. Tokyo 1964) is what a 1970s Soviet
  ministry would have licensed or copied; Moscow's own monorail (2004) is of that kind:
  [Wikipedia: Alweg](https://en.wikipedia.org/wiki/Alweg), [Wikipedia: Moscow Monorail](https://en.wikipedia.org/wiki/Moscow_Monorail).

## 4. The look (as a Soviet ministry would have built it)

| | Railway (ours) | Monorail | Maglev |
|---|---|---|---|
| Ground | ballast bed, sleepers, rails | plain ground, square concrete footings | plain ground, square concrete footings |
| Structure | - | narrow precast beam (1.25 m wide, haunched: 1.25 m deep over the piers, 0.3 m at the joints, top 2.1 m up) on **Y piers** 0.85 m high with square footings | wide flat deck (2.4 m, 0.3 m slab) on a haunched 1.3 m box girder and **T piers** 0.9 m high (top 1.75 m up), after TP-05 / Yerevan |
| Top | rails | two dark rubber-tyre wear lanes, joints | dark linear-motor reaction rail along the middle, white edge lines, joints |
| Flanks | - | steel power rails, formwork panel joints every 4 m, rain streaks | dark steel levitation rails under the wings, panel joints, rain streaks |
| Stations (part by part: [sprite map](../guide/sprite-map.md#stations)) | half gable canopies of red-lead sheet iron on steel columns, a plastered ticket pavilion with a hipped roof | high platforms (1.6 m, the cars' floor) with a yellow tactile strip, a flat concrete slab canopy under grey felt on mushroom columns, a concrete pavilion with fins and a mosaic | own form: folded-plate concrete canopy (four folds per tile) on V columns with blue tiled plinths, a low blue platform screen with door gaps; the pavilion has the same folds |
| Depots | brick engine shed, slate roof, lantern | concrete hall, flat felt roof between beams, ochre panels, mosaic | concrete hall, folded plates on V columns, blue tiles |

The vehicles (rail_future.py) keep their alignment: they are drawn with the railway's rail-head height;
the guideway tops lie inside their skirts (straddle look), so on screen the beam shows only ahead of and
behind a train.

Bridges, tunnels and crossings carry the same beam: bridge decks get the guideway on piers standing on
the deck, the heads run it on past the outer edge exactly as the plain piece; tunnel portals start it at the outer tile edge; at level
crossings the guideway goes down to the road over the verge and on across it as a flush, paler concrete slab
with the same wear lanes (or reaction rail) and dark steel edges, so one ribbon runs from tile edge to tile
edge. (The first version's steel plate lay under the asphalt and was never visible.) Barriers as on the railway.

## 5. In-game check (check save "A Monorail + maglev (temperate 2030)", copied to qa/mono/save/A.sav)

Screenshots with `tools/sgfx/mono_shot.sh` (the coordinator's shot.sh with SET_DIR / BLITTER), in `qa/mono/s/`:
`stn_1x`, `stn_4x`, `stn_8bpp_1x`, `maglev_stn_4x`, `combos_mono_1x`, `combos_maglev_1x`, `conn_mono_1x`,
`conn_maglev_1x`, `conn_mono_4x`, `conn_mono_8bpp_1x` (connection test patch), `real_1x`, `real_4x`,
`halftile_4x`, `bridge_4x`, `maglev_bridge_4x`, `tunnel_4x`, `maglev_tunnel_4x`, `crossing_4x`,
`maglev_cross_4x`, `depot_4x`, `train_mono_4x`, `train_maglev_4x` (trains on the guideways, aligned).
Flicker: `tools/sgfx/mono_flicker.sh` + `flicker_diff.py`, results and what the non-zero lines are in
`qa/mono/flicker_result.txt`.

Climates: `CLIMATE=arctic|tropic tools/sgfx/mono_portals.sh BUNDLE OUTPREFIX` builds a tunnel of each type on
snow / desert and on plain ground, along both axes, most with a level crossing in front. All 32 portals were
looked at in game at 4x (24.12.2026, `qa/mono/portals_arctic_4x.jpg`, `portals_tropic_4x.jpg`): the beam runs
into every one; the break at 6 of them is explained in section 7. Buses on both types of crossing, both road
directions: `qa/mono/crossing_buses_4x.jpg`. Not seen in game: closed barriers, crossings in towns (sheets only).
The `train_*` shots and `design_A_junctions.png` show the first version of the guideway.

## 6. Numbers (`tools/sgfx/mono_check.py`, all 63 combinations of each type, temperate ground)

Sums over all combinations, in pixels of the 4x canvas. "Phantom" is anything in the shared junction ground
that is not the plain ground and that no overlay covers.

| | 1x sprites | 2x sprites | 4x sprites |
|---|---|---|---|
| Monorail: phantom before / now | 7162 / **0** | 4593 / **0** | 2985 / **0** |
| Maglev: phantom before / now | 6149 / **0** | 3587 / **0** | 2471 / **0** |
| Beam top covered, both, before / now | 0 / 0 | 0 / 0 | 0 / 0 |
| Monorail: open notch now | 9326 | 5008 | 2219 |
| Maglev: open notch now | 11124 | 6391 | 4547 |

The open notch is what the fix costs: on a tile where the earlier piece isn't built, a strip of the later
beam's thin side is missing and the ground shows there (at 4x about 40 px per junction tile for the monorail
and 80 px for the maglev, 207 px at most, N+W+E maglev). It removes pixels of a piece that is there and never
adds any of one that isn't; the first version hid these gaps with the phantom bits. Parts of the shadow pools
are missing for the same reason ("shade" in the output).

## 7. Limits of the engine

- **Two pieces of one tile that meet at an edge with nothing beyond it** (X+E, Y+S, ...) still look like a
  sharp corner of one line. OpenTTD draws a piece with the same sprite whether or not the neighbour tile has
  track, so the sprite can't show a dead end, and anything drawn there (end cap, gap) also shows in every
  real connection. Tried: wide dark joint plates at the tile edges. The V looked the same at 1x and hardly
  different at 4x, so the plain joint line stayed. Normal rail and OpenGFX have the same case.
- The open notches (section 2) can't be filled: no sprite is drawn only when the earlier piece is absent.
- **Break beside a foundation.** A raised beam stands above the upper edges of its own tile's outline, over the
  tile behind. OpenTTD draws flat ground first and tiles on foundations later (as sorted sprites), so if the tile
  behind stands on a foundation and the near one doesn't, the foundation tile covers the first bit of the near
  beam (a few px at 1x; hardly visible on the railway, whose rails lie low). Seen in
  game at 6 of 32 tunnel portals, those with track levelled into a slope behind them. Only a lower beam would
  shrink the gap; letting every piece run on past its lower edge would put false stubs beside every curve.
