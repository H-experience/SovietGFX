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
- Boulders (arctic) and rocks (desert) repeat on large rocky fields; the hedge strip round fields is flat.
- Thin snow: the game keeps roads, track, plots and houses free of snow one level below the snow line, where the ground already
  gets the quarter and half stages. Olive road verges still show there; keep those stages dark.
- The intercontinental airport shows two green grass triangles outside temperate (old; probably sprites 94013 and 94014).
- Airport lawns have a hard, straight edge against the landscape.

**Industries, airports, docks**
- Red flags: two or three on one coal mine.
- "... - РОДИНЕ!" slogans are still on the steel mill and the diamond mine; vary them, and give the mine a plain name.
- Airport fences flicker at 4x (single pixels at tile corners): cut fences and pads to the exact tile diamond.
- Flicker test with traffic right beside the steel mill, which is much taller than its bounding box.
- Runway and helipad lights are static; OpenGFX's blink.

**Track, stations, bridges**
- Every platform tile has the same pavilion and furniture. A station has few tile types, so make the pavilion smaller or spread the parts over them.
- The wooden bridge has trestles, but still a wide, plain deck.
- Bridge pylon against a house roof: a few flickering pixels.
- Monorail and maglev: a small gap can remain between flat track and the front of a foundation (only slope track runs on past the
  tile's edge; longer flat pieces stuck out as spikes at curves).
- Monorail and maglev: beams that run straight up the screen look like pillars, for example in front of a depot door.

**Vehicles**
- Road vehicles have no contact shadow; aircraft do.
- The diesel locomotives look alike at 1x: give some a cream or yellow band. Tu-154 and Il-62 are hard to tell apart at 1x.
- Cargo ship hatch covers are entirely in company colour, which glows for a bright company.

**Tools**
- A flicker test scene with town houses and buses.
- 8bpp desert: the grey dither dots form a visible grid on large flat areas (32bpp is not affected).
- Climate lorries were rendered before their last change of scale: 3622 comes out 2 px longer when re-rendered. Re-render all of
  them once (models climate_vehicles) and look at the lanes. A re-render of one sprite of each other kind matched the committed files.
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

## For the next changelog
- Rail bridges: the ramp's track ends at the tile edge, so diagonal track in front of a bridge is no longer covered
- Coal, ore and scrap heaps: loose, matte material instead of smooth shiny cones; the same for coal in lorries, wagons and tenders
- Lights and flames are animated: steel mill, refinery and oil rig flares, level crossings, lighthouse, transmitter, airports
- Sub-tropical water tower: a worn concrete saucer on a shaft
- Company colour reaches the faint edge pixels at the largest zoom
- Monorail and maglev: three diagonal pieces keep their lowest pixel rows at the larger zooms
