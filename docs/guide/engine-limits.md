# What a base set can't do

Useful for answering requests. Everything here needs a NewGRF or a change in the game itself.

- **Nothing new, only new pictures.** A base set fills the original game's sprite slots. It can't add houses, industries, vehicles, stations or
  objects, and it can't change names, prices, speeds, dates or how often a house is built.
- **No variants, no rotations.** Each slot is one picture. It can't vary by tile, neighbour, town or season (only by climate and what the game itself
  distinguishes, such as snow, construction stages and house variants). A house always faces the same way.
- **Fixed footprints and layouts.** Tile sizes, bounding boxes and industry layouts are the game's. A layout often uses the same tile picture several times: the twin
  headframes of a coal mine, the three equal blocks of a factory or printing works. So put nothing unique (a name, a tower) on such a tile, and make the
  copies join into one larger building.
- **Shared pictures.** Some sprites serve several objects ([traps.md](traps.md#shared-sprites-and-shared-code)) and must suit all of them.
- **Houses can't react to each other.** Corner houses that join are only drawn to fit: [towns.md](towns.md).
- **Bare roofs above the snow line** in the sub-arctic. A house has two types, one below and one above the snow line, and the game's own table gives the
  snowy types 0x2D, 0x2F, 0x31, 0x39 and 0x3F the *summer* picture as their last building stage: 4422 (five-storey block), 4426, 4432, 4450, 4456 and
  4469 (slate roof, two storeys) stand bare on brown land in the snow until they are finished. The same pictures are the finished houses below
  the snow line, so they can't be snowed. The finished snowy houses all have snow. A NewGRF could change it, a base set can't.
- **No snowy field fences.** The game plants no fields near the snow line and draws no fences on snow.
- **Height:** OpenTTD assumes buildings are at most 200 px high at 1x. Higher ones can leave drawing errors.
- **Smoke and sparks** start where the game's code says ([alignment.md](alignment.md#smoke)).
- **Signal side** is each player's own setting, "Show signals" (left, driving side, right; older versions: "Show signals on the drive side").
- **Water** can only be a brighter or darker version of the game's animated blue ([ground.md](ground.md#water)).

## Track

- **Track doesn't know its neighbours.** A piece looks the same whether or not the next tile has track, so it can't show a buffer or a dead end. Two pieces that
  meet at a tile edge with nothing beyond look like a bend.
- **Beams beside foundations.** A raised beam loses a few pixels in front of a tile that stands on a foundation, because the game draws
  tiles on foundations after their flat neighbours.
- **The wedge at the foot of a slope.** At the foot of a sloped monorail or maglev beam a small wedge pokes past a *diagonal* next piece. It is needed:
  without it a *straight* next piece has a gap, for the reason above. The sprite can't know which piece follows, so one of the two cases always shows.
