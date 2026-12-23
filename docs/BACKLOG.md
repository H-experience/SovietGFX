# SovietGFX backlog (owner notes, after 1.1)

- **Pumpjacks** (oil wells, 2173-2179 and climate copies) need a redesign.
- **Freshly landscaped land:** on cleared / bare dirt tiles (3924-3942 and the slope variants) elevation changes are
  hard to see; once grass grows back it gets better. Give the dirt slope shading / feel for slopes like the grown
  grass has. Owner screenshots: https://files.catbox.moe/7w198n.png (bad), https://files.catbox.moe/5suezk.png (better),
  https://files.catbox.moe/8h5wif.png (good).
- **Junctions** need more work: https://files.catbox.moe/a85hkn.png
- Everything in docs/THEMING.md section 9 (not verified in game, known small flaws).
- **Wall mosaics** (cinema / Dom Byta / shops, models/town.py): currently random coloured squares that read as noise
  (https://files.catbox.moe/ft6lb0.png). Make real Soviet mosaic motifs (cosmonaut and rocket, workers, sun with
  wheat ears, a dove) in tile colours. The plain red sign boards over the canopy should carry lettering (КИНО, ДОМ БЫТА, ...).

## Future: SovietSFX (a base sounds set)
A matching base **sound** set (https://bananas.openttd.org/package/base-sounds), client-only like SovietGFX:
Soviet train horns and diesel/electric loco sounds (TE/VL/ChS), steam whistles (Su/Er), LiAZ/Ikarus/ZIL engine and
door sounds, Aeroflot-era jet and propeller aircraft, tram bells, station chimes and announcements, industry
ambience. Only our own recordings/synthesis or properly licensed (CC0/CC-BY) sounds; GPL-compatible, same release
path as SovietGFX (obs file, BaNaNaS "Base Sounds").

## Future: buildings-only NewGRF (asked for on the OpenTTD Discord)
Package the town houses (and maybe monuments) as a separate static NewGRF that only replaces the house sprites
(Action A replacing the base house sprite ranges), so it combines with any base set (OpenGFX, OpenGFX2, ...).
Note for players: as a NewGRF it works in single player and on servers that load it, unlike the base set.
- **Stadiums** (town stadium tiles 1483-1486 / 1558-1561, models/town.py stadium): remove the coloured box
  "spectators" on the stands; vanilla stadiums are empty too (https://files.catbox.moe/vm60id.png).
- **Docks** (2727-2732, models/industry_airport.py / industry_objects.py docks): need more detail
  (https://files.catbox.moe/r6ibz4.png): bollards, fenders, cranes with detail, crates and containers, quay edge,
  lighting, rail/road access.
- **Oil tanker ship** (in game "MPS Oil Tanker", our Volgoneft, ships.py, 3669-3700 range): looks weird from the back
  (https://files.catbox.moe/buic2w.png): check the stern views (all 8 directions) on vehsheet/railsheet --ships.
- **Company statue** (2632, monuments.company_statue): needs much more love (https://files.catbox.moe/qbmhxr.png);
  the statue itself should be bigger. A proper monumental worker (or worker and kolkhoz woman) figure on a
  stepped granite plinth with the company colour banner/relief, flowers, a small square.
