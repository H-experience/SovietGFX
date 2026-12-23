# Monorail and maglev: design evaluation

Owner's asks (2026-12-23): replace every OpenGFX monorail/maglev sprite; don't repeat the railway's traps
(THEMING section 8); the diagonal and half-tile pieces must not form "triangles" that hide whether track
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
| B. **Beam on piers over the plain ground, no bed** | plain ground (+ tiny cut-out beam bits) | the beam is the only mark; ends visible | chosen |
| C. Bed only under its own piece, in the overlay | impossible: a later overlay's bed would cover earlier beams (draw order) | - | - |
| D. Low contrast bed (grass-coloured) + beam | still triangles, only fainter; wrong colour on snow / desert / tundra | medium | |

Chosen: **B**. Details that make connections readable:

- Every piece ends exactly on the tile edge, cut along it (no run-on past the edge): two pieces meeting
  at an edge join flush (same height, the beam's joint line on top), a piece without a partner shows a
  bare beam end. The raised beam near the upper tile edges is kept above the tile outline (`keep_above`,
  as the level-crossing barriers), so the joint is not cut away.
- Expansion joints (dark lines on the top) at both tile edges and in the middle of straight pieces: the
  joint pattern repeats along a connected line and stops at a loose end.
- No bed: only the beam, its piers and its shadow, so junction grounds are the plain ground sprite. The
  shadow (cast away from the sun, cut to the tile) is a third layer of each overlay (D), drawn only where
  no earlier piece of the tile lies, so it never darkens another beam. The cut-out beam-flank bits of the overlays (`mono_post.py`, so no flank of a later piece ever
  covers the top of an earlier beam: 0 covered pixels in all 126 combinations, `mono_check.py`) are a
  few pixels each.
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
| Structure | - | deep narrow precast beam (1.25 m wide, 1.25 m deep, top 2.1 m up) on **Y piers** 0.85 m high with square footings | wide flat deck (2.4 m, 0.3 m slab) on a 1.3 m box girder and **T piers** 0.9 m high (top 1.75 m up), after TP-05 / Yerevan |
| Top | rails | two dark rubber-tyre wear lanes, joints | dark linear-motor reaction rail along the middle, white edge lines, joints |
| Flanks | - | steel power rails, formwork panel joints every 4 m, rain streaks | dark steel levitation rails under the wings, panel joints, rain streaks |
| Stations | Stalin-era vokzal, barrel-vault train shed | brutalist: high platforms (1.6 m, the cars' floor), massive columns with flared capitals, flat coffered concrete canopy with a glazed lantern, concrete hall with vertical fins, a mosaic panel and red rooftop letters МОНОРЕЛЬС | the same with МАГНИТОПЛАН and a blue mosaic |
| Depots | brick shed | the same shed in light ribbed panels (no brick) | the same |

The vehicles (rail_future.py) keep their alignment: they are drawn with the railway's rail-head height;
the guideway tops lie inside their skirts (straddle look), so on screen the beam shows only ahead of and
behind a train.

Bridges, tunnels and crossings carry the same beam: bridge decks get the guideway on piers standing on
the deck, the heads run it on past the outer edge exactly as the plain piece (THEMING section 8: bridge
heads continue the track); tunnel portals start it at the outer tile edge; level crossings ramp the
beam down at the road edges into a flush steel plate with hazard stripes, barriers as on the railway.

## 5. In-game check (check save "A Monorail + maglev (temperate 2030)", copied to qa/mono/save/A.sav)

Screenshots with `tools/sgfx/mono_shot.sh` (the coordinator's shot.sh with SET_DIR / BLITTER), in `qa/mono/s/`:
`stn_1x`, `stn_4x`, `stn_8bpp_1x`, `maglev_stn_4x`, `combos_mono_1x`, `combos_maglev_1x`, `conn_mono_1x`,
`conn_maglev_1x`, `conn_mono_4x`, `conn_mono_8bpp_1x` (connection test patch), `real_1x`, `real_4x`,
`halftile_4x`, `bridge_4x`, `maglev_bridge_4x`, `tunnel_4x`, `maglev_tunnel_4x`, `crossing_4x`,
`maglev_cross_4x`, `depot_4x`, `train_mono_4x`, `train_maglev_4x` (trains on the guideways, aligned).
Flicker (`tools/sgfx/mono_flicker.sh` + `flicker_diff.py`, viewport vs full render with trains running):
results in `qa/mono/fl/result.txt`.
