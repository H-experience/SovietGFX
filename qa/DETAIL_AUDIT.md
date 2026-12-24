# Detail audit: industries, objects, airports, docks (SovietGFX 1.2, branch r12detail)

Owner rule: no "geometry without detail or clues what it is". Benchmark: the steel mill, the power station,
the iron-ore pit. Audited from 4x sheets of every layout (temperate, arctic, tropic), the object / airport /
dock sprites, the extra-grf airport sprites, and in game at 1x and 4x.

Shared fixes (models/industry.py, models/industry_detail.py = the new detail kit):
- `ribbon_windows` / `windows_on` and every `tex="glass"` in the industry, object, airport and climate-industry
  models now use one uniform dirty industrial glass (no random beige / blue / curtain house panes), with
  mullion, transom and a concrete sill. This removes the "random-colour window noise" everywhere.
- Detail kit: centrifugal fan (volute with ribs and rim flanges, inlet bell and box, shaft, bearing pedestals,
  finned motor), evase diffuser, hopper bunker (bin with stiffeners and girth, pyramid hopper, flap-gate chute,
  braced H-columns, walkway, railings, caged ladder), belt conveyor (trusses, belt with load, hood), round and
  rectangular ducts with flanges/ribs, pipe racks, motors, roof plant (air-handling units with louvres, fan
  guard, service door; mushroom extractors; roof hatches; skylight lanterns; stair head houses), doors with
  canopy and lamp, downpipes, caged ladders, railings, crane cab, gantry crane, tank fittings, lying fuel tank,
  helipad, x/y mirroring.

| id(s) | what it is | problem (before) | what it is now |
|---|---|---|---|
| 2019-2021 | coal mine main fan station (gfx 3, 2-3 per mine) | rust/leather lying cylinder (diffuser) + grey slatted box (drift): bare primitives | brick fan house with multi-pane windows, door, downpipe, roof extractor; concrete fan drift with hatches; centrifugal fan with volute, ribs, flanges, inlet bell/box, bearings, motor on plinth; evase diffuser with stiffener bands, lip, caged ladder; reversing-door channel; fenced transformer with radiators, conservator, bushings |
| 2016-2018 | coal preparation plant | grey box on legs (loading bunker), plain boxes on roofs, random beige/blue windows | steel loading bunker (hopper, chute, flap gate, braced H-columns, walkway, railings, ladder) fed by an open belt conveyor; corrugated conveyor head house with glazing and door; mushroom extractors, roof hatch, caged ladder, downpipes; uniform glazing |
| 2011-2015 | coal headframe | window noise | uniform glazing (geometry was already detailed) |
| arctic coal mine "cone" | (arctic uses the base coal sprites) | the old diffuser was a bare tapered cone / the old bunker had bare cone hoppers | both replaced (see 2016-2021) |
| 2048-2050 | power station main building | brown block stuck at the chimney base; plain roof boxes; bare lying cylinder on the bay roof | round insulated flue duct with flange rings from a ribbed breeching hood via an elbow and an expansion joint into the chimney, on trestle legs, railing; concrete chimney collar; turbine hall skylight lanterns, extractors, hatch, downpipes, caged ladder; deaerator with dished heads, saddles, seams, deaeration column, safety valve, nozzles, railing; feed pipes on brackets with flanges |
| 2051-2053 | power station control block | plain bunker box, plain roof boxes | corrugated bunker bay with frame columns, glazing strip, louvre, belt conveyor arriving, extractors; roof air-handling unit, extractor, hatch, downpipe |
| 2070 (+2067-2069 stages) | sawmill log-yard gantry crane | beige box cab and trolley, bare legs | gantry crane: rails on concrete strips, end carriages with wheels, buffers and travel drive, A-frame box legs with stiffener bands and tie, twin box girders with ribs and trolley rails, walkway with railing, trolley with four wheels, hoist drum with flanges, motor, drum cover, ropes, hook beam and log grapple holding logs, glazed cab with door and roof light on hangers, ladder |
| 2064-2066 | sawmill drying kilns | bare cylinder+cone roof fans | extractors and circulation-fan units with louvres, caged ladder, downpipe |
| 2078-2080 | refinery crude tank | bare cylinder | plate courses, wind girder walkway with railing, roof breather valves, gauge hatch, roof handrail, red foam chambers and risers, flanged manhole, valved nozzle, pipe supports, bund stile |
| 2090-2092 | refinery tube furnace | brown box with stacks | burner header and burner pipes, two platforms with railings, caged ladder, peep-door frames, convection header boxes, stack flanges |
| 2150-2152 (factory annexe) | machine works compressor / tool shop | plain grey box on roof (cooling unit), bare vents | air-handling unit, extractors, roof hatch, downpipes, real side door |
| 2117 (+arctic copy) | kolkhoz grain dryer | plain grey boxes (tower, hoppers on legs) | louvred column dryer with corner angles, roof cap, walkway railing, caged ladder; brick furnace with flue and hot-air duct; bucket elevator with boot, head, motor and flanged spouts; two hopper bins over the drive-through |
| 2096-2105 | oil rig | plain box on the quarters roof, window noise, bare lifeboat cylinders | glazed radio room, air-handling unit, extractor, roof railing; external stair landings with doors and lamps; lifeboats with domed ends, canopy hatch and davits |
| 2180-2181 | Gosbank | plain slab on the roof | glazed skylight lantern over the banking hall, emblem pedestal, hatch, extractors |
| 2601 | TV transmitter hut | plain box | door, louvres, window, extractor, cable bridge and feeder cable up the mast |
| 2602 | lighthouse keeper's hut | plain | door, window, chimney |
| 2611-2631 | company HQ (sizes 2-4) | plain lift box, empty roofs, window noise | stair/lift head house with door and louvre, air-handling units, extractors, hatches, entrance doors under the portico, uniform glazing |
| 2633 | heliport building | window noise | uniform glazing, roof stair head with door, roof-edge safety railing, entrance canopy and doors, downpipe |
| 2651 | control tower | bare shaft, orange random-glass strip | panel joints, cable riser, balcony with railings under the cab, antennas, radio dish, uniform glass |
| 2652 | concourse | two plain boxes on the roof | air-handling unit, skylight lantern, extractor, hatch, airside gate doors with canopies, downpipe |
| 2653 / 2654 | airport hotel / terminal | plain roofs | stair head house, air-handling units, extractors, hatch, entrance canopy and doors, pilasters, downpipe, canopy on columns |
| 2655 / 2657 | hangars | plain arch | arched roof ribs, skylight strips, rust patches, corrugation, wall columns, plinth, gutter and downpipes, sliding door leaves with rails and panels, door track, oil-stained floor |
| 2665 / 2666 | small airfield terminal hut, fuel store | bare box hut, bare lying cylinders | battened hut on a plinth with windows, door, porch step, chimney, downpipe; fuel tanks with dished heads, seams, saddles, manhole domes, vent pipes, ladders and outlets in a bund; pump house with door, window, grade plate, filling pipes |
| 2727-2730 | dock shore part | whole shed roof in company colour (pure white for a white company); quay and shore part did not join | dark corrugated roof with ribs and ridge cap, company colour only on the eaves fascia; ramp orientation fixed (the high end now lies on the raised side of the slope, the low end meets the quay deck) |
| 4070-4075 | ship depot | plain walls | frame columns, plinth, gutter, personnel doors with lamps, downpipes, roof ribs and ridge cap |
| extra airport 0-14 (94000-94014) | new airports: tarmac, NS runway x4, runway end, hangars S/W/N/E, helistation pad, half-grass edges | OpenGFX 1x art upscaled (pixelated at 4x) | our concrete slabs; NS runways with centreline, edge lights; piano keys; four hangars from the new hangar model (doors facing +Y, +X, and closed rear gables with personnel door, windows, louvre); the helistation pad; half-grass overlays with kerb stones (rear-wall children empty: the hangar is one sprite) |
| OpenTTD gui sprite 86 (94015) | helipad of the commuter / international / intercontinental / district airports | OpenGFX 1x art upscaled | modelled pad: sealed concrete disc with joints, dashed edge line, touchdown ring, H, edge lights on housings, tie-down rings |

Changed only through the shared window code (no model edits of their own): every model that uses
`windows_on` / `ribbon_windows` / the old `tex="glass"` panes now has the uniform glass with mullion, transom and
sill. That includes the steel mill (2119/2121/2134 and its stages, 3-6 % of pixels: the random beige/blue panes
became uniform glazing), the iron-ore pit offices, the plank yard, the forest hut and every arctic / tropic industry
with windows. The arctic / tropic Norilsk-style blocks (`stilt_block`: printing works 2169, gold-mine office 2250
and others) first lost their window frames (flat dark squares, found by the review) and now have the white
double-window cross with a concrete surround; their curtain-glass boxes (printing-works stair tower 2165-2169,
sawtooth north lights, bank ground floor, tropic portal glass) are plain glass with a mullion grid, so the
construction-stage tower no longer reads as a brown slab. Re-rendered with noise-level changes only (< 0.3 % of
pixels, or 0): cooling towers, iron-ore pit, forest, arctic forest.

Not changed in look: switchyard, pumpjacks, oil-well pad, refinery columns/units/flares, radar, windsock, jetways,
fences.

Review fixes (2026-12-24):
- 94013/94014 half-grass overlays are now cut from the landscape grass tile 3981 itself (tools/sgfx/grass_half.py,
  run after rendering; rebuild_all.sh runs it in its post steps), so they match the neighbouring grass with no seam.
  The same script swaps the flat rendered grass of the other airport grounds (taxiway edges 2636-2644, small
  airfield 2669-2675) for the landscape grass, so every airport lawn matches the fields round it.
- 2655/2657 hangars (intercontinental, international, small) open to the SE (+Y face) like OpenGFX, not the SW.
- Airport repair patches and runway rubber marks are fewer and close to the slab colour (no dark spots at 4x).
- Test harnesses: ind_aptgame.sh (all nine airport types that really build, ind_aptai/apt.nut + aptplan.nut, ABS=1
  for absolute shot tiles) and ind_flicker.sh (zoomto, so ZOOM 0 is really 4x; default POS clear of loop A's tracks)
  are the reviewer's working versions.

Limits:
- Coal mine twins: OpenTTD layouts 1 and 3 place the same gfx (headframe 0, plant 2, fan 3) twice, so the twins are
  the very same sprites; the tile layout cannot vary them. They now read as plant rather than copies of an
  office, but identical sprites stay identical.
- Runway lights: OpenGFX's NS runway and helipad lights blink through palette animation; ours are static lit
  lights.


## Second pass: findings of the 1.2 critic review (branch r12works)

| id(s) | finding | now |
|---|---|---|
| every industry, object and airport sprite | N4: pure black corners, coping lines and sign backgrounds | overlapping coplanar faces, moved apart by `decoplanar()` (models/industry.py); measured with `tools/sgfx/black_scan.py` |
| 2093-2098 | N4 / N26: КАСПИЙ unreadable, ball flare | name board on its own frame over the roof edge; braced flare boom with gas line, burner and wind-blown flame (the refinery flares 2084-2086 too) |
| 2095 (+ stages) | N6: refinery sign on airport offices | СЛАВА ТРУДУ! fits both |
| 2087-2089 | N7/N17: bare decks | three stepped decks with drums, exchangers, two columns, air coolers, pumps, pipe run, stairs, railings |
| 2161-2172 | N5: three towers | brick press hall with glazed sawtooth roof over (0,0)-(0,1), joining into one long hall; three-storey offices with the full name on (1,0); dock, paper reels and lorries on (1,1). Every layout repeats the whole 2 x 2 unit three times with the same four sprites, so a single tower cannot exist: the unit has none |
| 2215-2265 | N13: gold mine pit | five benches, a haul road spiralling to the floor, shovel, three BelAZ, wash plant (hopper, belt, trommel, sluices, pump) by the settling pond |
| 2072-2077 | N12: forest | spruce with one birch in three, uneven heights, leaf-card crowns, stumps, a corduroy logging road that runs on from tile to tile |
| 2603-2610 | N14: small HQ | brick office with hipped iron roof, porch, notice board, bench, parked Volga; company colour only on the sign and the porch fascia |
| 4070-4075 | N15: ship depot | both roof slopes alike: ribs, skylights, ridge ventilators, sheets, gutters |
| 2194-2196 | N23: food plant tanks | railed catwalk with grating and bridges to the manholes, stair tower, filling manifold |
| 2350-2352 | N24: tropic water supply | banked reservoir with gooseneck vents and hatch house; open two-lane settling basin with footbridge and sluice gates |
| sub-arctic industries | N9: permanent snow | one snow rule, see docs/THEMING.md section 4 |
