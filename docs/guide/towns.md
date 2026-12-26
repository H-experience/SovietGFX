# How the towns work, and why houses join up

## The trick: corner houses that join

![Corner houses joined into longer blocks](../screenshots/15-joined-blocks.jpg)

*A test town: we placed these houses by hand to show the joints. In a normal game the town decides what stands where.*

Real Soviet cities are made of long blocks. In OpenTTD most houses are exactly one tile, so a city easily looks like single boxes with gaps.
Three corner houses in the temperate climate (since 1.5) are drawn to hide that:

- Both street fronts stand right on the edge of the tile and run its full length. The yard is at the back.
- Windows, floors and roof edge run on over the border, and nothing special stands there: no pillar, no end wall.
- So two of the same kind next to each other look like one longer building. One alone is still a complete corner house.

The game knows nothing about this. It draws two separate houses, they just fit together.

## Why not whole streets of it?

We tried. A test version replaced most of the medium-sized houses with blocks that fit together:

- Two houses only read as one building when they have the same colour and style. With two similar designs, the whole city became a grey carpet.
- With five colours it was lively again, but then they were just neighbours, not one building.
- Long rows are rare anyway, because roads and other houses stand in between.

So it stays a small bonus, and the city gets its variety from height and window patterns instead.

## What a base set can't do

- **It only replaces pictures.** It can't add houses. The game's own list decides which house types exist, how large they are and when they appear.
- **It can't choose.** The town picks each house by year, distance to the centre and chance. That is why some houses repeat a lot.
- **It can't look next door.** A picture doesn't know its neighbours, so a house can't change when a matching one is built beside it.
- **One picture per house.** Nearly every house looks the same everywhere and always faces the same way.
- **Snow only where the game has it.** Some small houses stand without snow until they are finished: the game shows their summer picture as the
  last building stage.

A NewGRF with its own houses can do most of this. But it changes the game itself, so a server has to load it for everyone. A base set is
only on your own computer: it works on any vanilla server, and nobody else needs it. That is why SovietGFX is one.

More limits, with the technical details: [engine-limits.md](engine-limits.md).
