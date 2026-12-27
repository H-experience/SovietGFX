# SovietGFX - a grim late-Soviet base graphics set for [OpenTTD](https://www.openttd.org)

SovietGFX is a base graphics set for OpenTTD that turns the game into a grey, worn, late-Soviet
country: prefab panel blocks, Stalinist towers, slogans, kolkhoz fields, birch forests, cracked
asphalt, Soviet signals and catenary, industries, Soviet trains, lorries, ships and aircraft.
About 4900 sprites are redrawn from 3D models and painted tiles, in 32bpp with 4x zoom plus 8bpp
versions, for the temperate, sub-arctic and sub-tropical climates. It is a fork of
[OpenGFX](https://github.com/OpenTTD/OpenGFX): every sprite not redrawn is OpenGFX's, colour-graded
to match.

![Port city with ships, docks and a lighthouse](docs/screenshots/01-port.jpg)

**Towns in every climate**

| Temperate | Sub-arctic | Sub-tropical |
|---|---|---|
| ![Temperate city centre up close, with houses of culture and a cinema](docs/screenshots/02-temperate-centre.jpg) | ![Northern city between forest and snow line](docs/screenshots/03-arctic-stadium.jpg) | ![Central Asian city](docs/screenshots/04-tropic-city.jpg) |
| ![Small town with wooden houses](docs/screenshots/06-village.jpg) | ![Northern town in the snow, by a river](docs/screenshots/05-arctic-city.jpg) | ![Desert city by the sea](docs/screenshots/14-desert-city-1x.jpg) |

![City with the company headquarters, a railway station and the steel mill behind it](docs/screenshots/16-headquarters.jpg)

**Houses that join up:** most houses in OpenTTD are one tile, and a base set can't change that. Three of the corner houses are drawn so that
two of the same kind side by side look like one longer block. [How it works, and what the game doesn't allow](docs/guide/towns.md)

![Corner houses joined into longer blocks, in a test town](docs/screenshots/15-joined-blocks.jpg)

**At normal zoom**

| | |
|---|---|
| ![Big city with its station](docs/screenshots/07-big-city-1x.jpg) | ![City with airports, fields and industries](docs/screenshots/08-farmland-1x.jpg) |

**Industry and transport**

![Steel mill](docs/screenshots/12-steel-mill.jpg)

| | |
|---|---|
| ![Coal mine and sawmill](docs/screenshots/09-coal-mine-sawmill.jpg) | ![International airport with supersonic airliners, a bus station and the city behind it](docs/screenshots/10-airport.jpg) |
| ![Monorail trains running under a road bridge in the city](docs/screenshots/13-monorail.jpg) | ![Maglev station by a lake, with a tanker and an oil refinery](docs/screenshots/11-maglev-station.jpg) |

Screenshots taken in the game with SovietGFX 1.5 (32bpp). Click one to see it at full size.

**How it is made:** the 3D models are Python scripts for Blender, written with an AI coding assistant (Claude Code).
The sprites are rendered from those models or painted by scripts, not by an image generator. A person directs the
work, checks it in the game and decides what ships. Found something that looks wrong? Please open an issue.

What it covers:

- **Towns:** panel blocks, Stalinist houses, wooden village houses, shops with lettered signs, monuments,
  building sites. Flat roofs are felt, gravel or bitumen, pitched ones slate or painted iron. The sub-arctic gets a
  northern city, the sub-tropics a Central Asian one.
- **Landscape:** steppe grass, tundra, snow and desert, rocks, kolkhoz fields with shelter belts, and forests of
  birch, oak, pine, spruce and larch with some autumn colour.
- **Industries:** all of them in the three climates, plus airports, docks and company headquarters.
- **Transport:** roads, railway, trams, bridges, tunnels, canals and stations; monorail and maglev on concrete
  guideways, as the Soviet Union might have built them.
- **Vehicles:** Soviet road vehicles, trains, ships and aircraft, including the lorries, wagons and
  locomotives that only appear in the sub-arctic and sub-tropics.

Toyland and the user interface stay OpenGFX's. The [changelog](CHANGELOG.md) lists what is new in each version.

It is its own base set (shortname `SOVG`, files `sovietgfx.obg` and `sgfx*.grf`),
so it installs next to OpenGFX without replacing it.

Base graphics are client-side only. SovietGFX works on any vanilla OpenTTD
multiplayer server, and other players do not need it.

## Building

Requirements: GNU make, gcc (used as C preprocessor), [NML](https://github.com/OpenTTD/nml)
(tested with 0.9), `grfid` from [grfcodec](https://github.com/OpenTTD/grfcodec), Python 3.

    make            # builds sovietgfx-<version>/ and sovietgfx-<version>.tar
    make install    # copies the set into ~/.local/share/openttd/baseset/sovietgfx/
                    # (override with INSTALL_DIR=...)

First `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then `. tools/sgfx/env.sh` (bash), which puts
`.venv/bin` and `~/.local/bin` first on PATH. `tools/sgfx/doctor.sh` says what is still missing. The first build takes about ten minutes.
The replacement sprites live in `sprites/soviet/` and are spliced in by `scripts/nmlc_override.py`.
They are made from Blender models and painted tiles in `tools/sgfx/`. How to change one, check it in the game, or build a
different theme from this repo: start at **[docs/THEMING.md](docs/THEMING.md)**. Claude Code users get the `basegfx-theme` skill in `.claude/skills/`.

## Installing and selecting

Copy the built `sovietgfx-<version>` folder (or the `.tar`) into OpenTTD's
`baseset` directory, e.g. `~/.local/share/openttd/baseset/` on Linux,
`Documents\OpenTTD\baseset` on Windows, `~/Documents/OpenTTD/baseset` on macOS.
Then in OpenTTD open **Game Options > Base graphics** and pick **SovietGFX**.

**Signals on the wrong side of the track?** That is your own OpenTTD setting, not part of the graphics: look for
**Show signals** in the settings (left, on the driving side, or right; older versions call it "Show signals on the
drive side"). Soviet railways had them on the right: choose "On the right", or right-hand road traffic with signals
on the driving side.

## License

SovietGFX is free software under the GNU General Public License version 2,
see [LICENSE](LICENSE). Like OpenGFX it is distributed WITHOUT ANY WARRANTY.

## Credits

- SovietGFX: Hexperience
- Based on OpenGFX by planetmaker and the OpenGFX team (full list below).
  All OpenGFX graphics remain the work of their authors.

## OpenGFX

### OpenGFX license

OpenGFX Graphics Base Set for OpenTTD
Copyright (C) 2007-2016 by the OpenGFX team (see [OpenGFX credits](#opengfx-credits) below)

This program is free software; you can redistribute it and/or modify it under
the terms of the GNU General Public License version 2 as published by the Free
Software Foundation.

This program is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
PARTICULAR PURPOSE. See the GNU General Public License
for more details.

You should have received a copy of the GNU General Public License along with
this program; if not, write to the

Free Software Foundation, Inc.
51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.

### OpenGFX credits

OpenGFX is created by the following people (in reverse alphabetical order):

| Name              | Realname              |
| ----------------- | --------------------- |
| Zuu               | Leif Linse            |
| Zephyris          | Richard Wheeler       |
| Varivar           | N/A                   |
| V453000           | Vaclav Benc           |
| uzurpator         | N/A                   |
| supermop          | N/A                   |
| Spaz O Mataz      | N/A                   |
| Soeb              | Stanislaw Gackowski   |
| Snail             | Jacopo Coletto        |
| skidd13           | Benedikt Brüggemeier  |
| Rubidium          | Remko Bijker          |
| Roujin            | Manuel Wolf           |
| Red*Star          | David Krebs           |
| Raumkraut         | Mel Collins           |
| Purno             | Mark Leppen           |
| planetmaker       | Ingo von Borstel      |
| PikkaBird         | David Dallaston       |
| PaulC             | Paul Charlesworth     |
| orudge            | Owen Rudge            |
| oberheumer        | N/A                   |
| northstar2        | N/A                   |
| Mr. X             | N/A                   |
| mph               | Matthew Haines        |
| molace            | Zoltán Molnár         |
| michi_cc          | Michael Lutz          |
| mb                | Michael Blunck        |
| mart3p            | N/A                   |
| LordAzamath       | Johannes Maids Aasmäe |
| lead@inbox        | Serge Saphronov       |
| Lawton27          | Jack Lawton           |
| Jonha             | N/A                   |
| Irwe              | Alexander Irwe        |
| Gwyd              | N/A                   |
| George            | N/A                   |
| Gen.Sniper        | N/A                   |
| frosch            | Christoph Elsenhans   |
| Froix             | N/A                   |
| Foobar            | Jasper Vries          |
| erikjanp          | N/A                   |
| EdorFaus          | Frode Austvik         |
| drginaldee        | N/A                   |
| DJ Nekkid         | Thomas Mjelva         |
| DanMacK           | Dan MacKellar         |
| buttercup         | N/A                   |
| bubersson         | Petr Mikota           |
| Born Acorn        | Chris Jones           |
| Brumi             | N/A                   |
| Bilbo             | N/A                   |
| BenK              | N/A                   |
| Ben_Robbins_      | Ben Robbins           |
| athanasios        | Athanasios Palaiologos|
| andythenorth      | Andrew Parkhouse      |
| AndersI           | Anders Isaksson       |
| Ammler            | Marcel Gmür           |
| 2006TTD           | Anthony Lam           |

- The monospaced characters are generated from the font Liberation Mono: https://www.redhat.com/promo/fonts/ created by Pravin Satpute and Caius Chance, released under GPL v2.

Contact: `planetmaker@openttd.org` or on `irc.oftc.net/#openttd`

A detailed list of who worked on what is available in the file [docs/authoroverview.csv](https://github.com/OpenTTD/OpenGFX/blob/master/docs/authoroverview.csv) in the source repository.
