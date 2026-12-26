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
- Squares in big towns are still large and paved.

**Landscape and water**
- Thin snow: the game keeps roads, track, plots and houses free of snow one level below the snow line, where the ground already
  gets the quarter and half stages. Olive road verges still show there; keep those stages dark.

**Industries, airports, docks**
- Flicker test with traffic right beside the steel mill, which is much taller than its bounding box.

**Track, stations, bridges**
- Bridge pylon against a house roof: a few flickering pixels.
- Monorail and maglev: a small gap can remain between flat track and the front of a foundation (only slope track runs on past the
  tile's edge; longer flat pieces stuck out as spikes at curves).
- Monorail and maglev: beams that run straight up the screen look like pillars, for example in front of a depot door.

**Vehicles**

**Tools**
- A flicker test scene with town houses and buses.
- Scripts that look unneeded, kept until the owner decides: the old names of `render.sh` (`climate_infra_build.sh`,
  `climate_render.sh`, `detail_render.sh`, `ind_rp.sh`, `town_render.sh`, `trams_build.sh`), `climate_build.sh`, `mono_shot.sh`
  (`saveshot.sh` does it), `water_restyle.py`, `water_zoomtest.py`.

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

## Dropped: town blocks that merge

Tried for 1.5 and dropped by the owner on 2026-12-25: with two similar designs a town became a grey carpet, with five colours a row no
longer read as one building. Three corner houses stayed, reworked as prefab: two of the same
kind side by side still join ([towns.md](guide/towns.md)).

## Open after 1.5

- Dark gravel squares show between parallel tracks under junctions (1005-1036), also in 1.4.
- Catenary: mast arms and wires share pixels and flicker by 2 to 21 px on open electrified track.
- Ground joints of 1 to 3 px between plot and pavement, and at the right tip of ground tiles, differ after a partial redraw at 4x.
- An unserved temperate forest still repeats at 1x (the game draws one sprite on every tile).
- One roadside tree per climate, so all trees in a street are the same.
- Timber bridge: greyish in 8bpp; on slopes a few brace ends stick out where the engine cuts the pier.
- The big department store (4406-4417) repeats in large towns.
- Depots, airports and headquarters have no snow.
- Never seen in the game: tram depots with a tram NewGRF, all stages of a served forest.
- 8bpp: sand-coloured houses split into a yellow and a grey front (shared threshold in finish.py).
- 1432 is one sprite for the most common house at the edge of a city, so rows of it stay recognisable.
- 2275 renders with two beams the committed sprite does not have.

