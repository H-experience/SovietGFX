"""Rail vehicle, ship and aircraft jobs (see jobs.py for add()).

Sprite ids: sprites/base/base-2733-rail-vehicles-wagons.pnml, base-2905-rail-vehicles-engines.pnml,
base-3668-ships.pnml, base-3741-aircraft.pnml. Which engine uses which set: OpenTTD's
src/table/engines.h (image_index) and src/table/train_sprites.h (_engine_sprite_base, _and: 4 or 8
views; _wagon_full_adder: the loaded variants). 4-view sets serve directions 4..7 with 0..3, so their
models must look the same from both ends. Only temperate sets are replaced here (plus the monorail and
maglev ones, which temperate uses); arctic/tropic stock is the climate-vehicle area's.
"""

# wagons: (first sprite, kind, loaded) -- all 4-view
WAGONS = [
    (2733, "coach", False),      # passenger carriage (full and empty)
    (2737, "coal", False), (2781, "coal", True),
    (2741, "mail", False),
    (2745, "oil", False),
    (2749, "livestock", False),
    (2753, "goods", False),
    (2761, "grain", False), (2785, "grain", True),
    (2765, "wood", False), (2789, "wood", True),
    (2769, "steel", False), (2793, "steel", True),
    (2773, "ore", False), (2797, "ore", True),
    (2777, "armour", False),
]


# engines: (first sprite, kind, views)
ENGINES = [
    (2921, "er", 8),         # Kirby Paul Tank -> Er 0-10-0
    (2905, "su", 8),         # Chaney 'Jubilee', SH '8P' -> Su 2-6-2
    (2913, "p36", 8),        # Ginzu 'A4' -> P36 4-8-4 streamliner
    (2929, "m62", 4),        # SH/Hendry '25', Floss '47' -> M62
    (2933, "tep60", 4),      # UU '37' -> TEP60
    (2941, "te10", 8),       # SH '125' (front and rear head) -> 2TE10L sections
    (2949, "d1", 8),         # Manley-Morel DMU -> D1 head cars
    (2957, "dr1", 8),        # 'Dash' -> DR1A head cars
    (2937, "vl10", 4),       # SH '30', SH '40' -> VL10
    (2973, "er2", 8),        # 'T.I.M.' -> ER2 head cars
    (2965, "er200", 8),      # 'AsiaStar' -> ER200 head cars
    # monorail and maglev: late-Soviet futurism (models/rail_future.py)
    (2981, "mono", 4),       # X2001
    (2985, "mono_head", 8),  # Millennium Z1 (head cars)
    (3009, "lev1", 4),       # Lev1 'Leviathan'
    (3013, "lev2", 4),       # Lev2 'Cyclops'
    (2993, "lev3", 8),       # Lev3 'Pegasus'
    (3001, "lev4", 8),       # Lev4 'Chimaera' (head cars)
]

# monorail and maglev wagons (shared by both): the same cargo bodies on skirts
FUTURE_WAGONS = [
    (2829, "coach", False), (2833, "coal", False), (2877, "coal", True), (2837, "mail", False),
    (2841, "oil", False), (2845, "livestock", False), (2849, "goods", False),
    (2857, "grain", False), (2881, "grain", True), (2861, "wood", False), (2885, "wood", True),
    (2865, "steel", False), (2889, "steel", True), (2869, "ore", False), (2893, "ore", True),
    (2873, "armour", False),
]


def rail(add, first, views, **args):
    for d in range(views):
        add(first + d, "rail", args=dict(args, dir=d), dir=d, scale=1.0, cc=True)


def add_jobs(add):
    for first, kind, views in ENGINES:
        rail(add, first, views, kind=kind)
    for first, kind, load in WAGONS:
        rail(add, first, 4, kind=kind, load=load)
    for first, kind, load in FUTURE_WAGONS:
        rail(add, first, 4, kind="f_" + kind, load=load)
    add_ships(add)
    add_aircraft(add)


# ---------------------------------------------------------------- ships (models/ships.py), 8 views each
SHIPS = [
    (3669, "tanker"),        # MPS / CS-Inc. oil tankers -> Volgoneft river-sea tanker
    (3677, "cargo"),         # Yate / Bakewell cargo ships -> Volgo-Don dry-cargo ship
    (3685, "river"),         # MPS / FFP passenger ferries -> Moskvich river boat
    (3693, "raketa"),        # Bakewell 300 hovercraft -> Raketa hydrofoil
]
# OpenGFX draws ships off their position (half a tile or more on the axis views); measured
# world shift per direction (x, y), see railsheet.py --ships.
# Do not re-measure these with shipshift.py --write: since the rounded sterns (r12industry) the NW
# views 3676/3684/3692 measure 1-2 units off because the silhouette changed, not the hull centre;
# in game they sit in the middle of the lane (checked at 4x in ind_dockgame.sh).
SHIP_SHIFT = {
    3669: (2.88, 3.12),
    3670: (12.25, 4.75),
    3671: (3.88, 4.12),
    3672: (3.00, 15.00),
    3673: (3.38, 3.62),
    3674: (12.75, 3.25),
    3675: (3.88, 3.12),
    3676: (5.75, 14.25),
    3677: (5.88, 6.12),
    3678: (17.75, 4.25),
    3679: (4.50, 4.50),
    3680: (4.50, 19.50),
    3681: (4.38, 4.62),
    3682: (19.62, 4.38),
    3683: (4.50, 3.50),
    3684: (6.88, 20.12),
    3685: (2.50, 2.50),
    3686: (15.88, 4.12),
    3687: (4.75, 5.25),
    3688: (3.62, 15.38),
    3689: (1.00, 1.00),
    3690: (16.38, 3.62),
    3691: (4.25, 3.75),
    3692: (5.38, 15.62),
    3693: (6.50, 6.50),
    3694: (20.38, 5.62),
    3695: (4.50, 4.50),
    3696: (5.12, 18.88),
    3697: (4.50, 4.50),
    3698: (18.38, 5.62),
    3699: (4.75, 4.25),
    3700: (5.38, 20.62),
}


def add_ships(add):
    for first, kind in SHIPS:
        for d in range(8):
            sh = SHIP_SHIFT.get(first + d, (0.0, 0.0))
            add(first + d, "ships", args=dict(kind=kind, dir=d, shift=sh), dir=d, scale=1.0, cc=True)


# ---------------------------------------------------------------- aircraft (models/planes.py), 8 views each
# (first sprite, kind, real length, real span or None for helicopters)
AIRCRAFT = [
    (3773, "li2", 19.6, 29.0),        # Sampson U52 -> Li-2
    (3805, "il14", 22.3, 31.7),       # Bakewell Cotswald LB-3 -> Il-14
    (3765, "an24", 23.5, 29.2),       # Coleman Count -> An-24
    (3741, "yak40", 20.4, 25.0),      # Bakewell Luckett LB-8, Yate YAe46 -> Yak-40
    (3781, "tu134", 37.0, 29.0),      # FFP Dart, LB-9, LB80, YAC 1-11, Darwin 100, Dinger 100 -> Tu-134
    (3797, "tu154", 48.0, 37.5),      # Darwin 200/400/500/600, Airtaxi A21-A33 -> Tu-154
    (3749, "il62", 53.0, 43.0),       # Darwin 300 -> Il-62
    (3789, "il86", 59.5, 48.0),       # LB-10, LB-11, Guru Galaxy -> Il-86
    (3757, "tu144", 65.5, 28.8),      # Yate Haugan -> Tu-144
    (3813, "mi8", 19.3, None),        # Tricario helicopter -> Mi-8
    (3893, "mi38", 21.0, None),       # Guru X2 helicopter -> Mi-38 style
    (3853, "il114", 26.9, 30.0),      # AirTaxi A34-1000 -> Il-114
    (3845, "propfan", 32.0, 30.0),    # Yate Z-Shuttle -> An-180 propfan
    (3885, "an38", 15.7, 22.0),       # Kelling K1 -> small high-wing commuter
    (3861, "tu334", 31.3, 29.8),      # Kelling K6 -> Tu-334
    (3869, "spaceplane", 60.0, 22.0), # Kelling K7 -> Tu-2000 aerospace plane
    (3877, "widetwin", 63.0, 60.0),   # Darwin 700 -> widebody twin
    (3821, "sst_small", 36.0, 17.0),  # FFP Hyperdart 2 -> supersonic business jet
    (3829, "il96", 55.3, 57.7),       # Dinger 200 -> Il-96-300 (the blended-wing fantasy read as a toy)
    (3837, "tu244", 88.0, 45.0),      # Dinger 1000 -> Tu-244 SST
]
ROTOR = (3901, 4)                    # helicopter rotor: stopped + 3 turning frames
PX_PER_M = 64 / 2 ** 0.5 / 16        # render.py's scale


# OpenGFX sprite widths (N view, E view) per set, from sprites/base/base-3741-aircraft.pnml
OGFX_W = {3741: (40, 42), 3749: (66, 68), 3757: (36, 74), 3765: (48, 42), 3773: (36, 29), 3781: (38, 55),
          3789: (54, 61), 3797: (66, 65), 3805: (47, 33), 3813: (12, 33), 3821: (36, 37), 3829: (44, 48),
          3837: (50, 62), 3845: (46, 44), 3853: (62, 47), 3861: (47, 57), 3869: (27, 51), 3877: (35, 51),
          3885: (44, 40), 3893: (10, 34)}


PLANE_K = 0.48          # one scale for every aircraft: the Tu-154 (48 m) is 65 px long at 1x
PLANE_MAX_PX = 100      # except the very longest (Tu-244), held to 100 px at 1x


def plane_scale(first, length, span):
    """One metres-to-pixels scale for all aircraft (fitting each to its OpenGFX slot gave a 55 m Il-96
    shorter than a 37 m Tu-134). Aircraft sprites have no tile bounding box, so they may be wider
    than OpenGFX's; only the longest are capped."""
    return min(PLANE_K, PLANE_MAX_PX / PX_PER_M / length)


def add_aircraft(add):
    for first, kind, length, span in AIRCRAFT:
        k = plane_scale(first, length, span)
        for d in range(8):
            add(first + d, "planes", args=dict(kind=kind), dir=d, scale=k, cc=True)
    for f in range(ROTOR[1]):
        add(ROTOR[0] + f, "planes", args=dict(kind="rotor", frame=f), dir=2, scale=PLANE_K, cc=False, alpha=170 if f else 110)
