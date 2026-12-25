"""Sub-arctic / sub-tropical vehicle jobs (models/climate_vehicles.py); see jobs.py for add().

These are ordinary base-grf sprites: OpenTTD's climate grfs never replace vehicle sprites (see
climate_pnml.py: the only vehicle range in _landscape_spriteindexes_arctic/tropic is the passenger
carriage 2733-2736), and the toyland grf covers none of the ids below that toyland uses. Only engines
of the sub-arctic / sub-tropical climates use them (OpenTTD src/table/engines.h, train_sprites.h,
roadveh_cmd.cpp _roadveh_images / _roadveh_full_adder).

Road vehicles (8 views; image index -> sprite; loaded = +48/+64 adder):
  food   Foster / Perry / Chippy Food Van          3332 / 3140 / 3524          -> GAZ-51 / ZIL-130 / KamAZ reefer
  paper  Uhl / Balogh / MPS Paper Truck            empty = steel 3356/3164/3548 (temperate), full 3420/3228/3612
  copper MPS / Uhl / Goss Copper Ore Truck         empty = ore 3364/3172/3556 (temperate), full 3428/3236/3620
  water  Uhl / Balogh / MPS Water Tanker           3436 / 3244 / 3628          -> drinking-water tankers
  fruit  Balogh / Uhl / Kelling Fruit Truck        3444+3460 / 3252+3268 / 3636+3652
  rubber Balogh / Uhl / RMT Rubber Truck           3452+3468 / 3260+3276 / 3644+3660
Wagons (4 views): food 2757, paper full 2801 (empty = steel 2769), copper full 2805 (empty = ore 2773),
  water 2809, fruit 2813/2817, rubber 2821/2825; monorail/maglev food 2853, paper full 2897
  (empty 2865), copper full 2901 (empty 2869); their water/fruit/rubber use the rail sprites.
Engines: 3017 CS 2400 -> 2TE116, 3025 Centennial -> 2TE121, 3033 CS 4000 -> TE3,
  3041 Wills 2-8-0 -> L 2-10-0, 3049 Kelling 3100 -> TEP70 (4 views), 3053 Turner Turbo -> GP1 (multihead),
  3061 MJS 1000 -> TE109 (4 views), 3065 MJS 250 -> ChME3.

Lane alignment: climveh_shift.json (written by climveh_shift.py, the same measurement as roadshift.py).
"""
import json, os
import jobs_vehicles

HERE = os.path.dirname(os.path.abspath(__file__))
SHIFT_FILE = os.path.join(HERE, "climveh_shift.json")


def _temperate(first):
    """(cab, scale) of a temperate lorry set, so paper / copper match their empty sprite."""
    for f, args, scale in jobs_vehicles.VEHICLES:
        if f == first:
            return args["cab"], scale
    raise KeyError(first)


def _gen(n):
    return {1: ("gaz51", jobs_vehicles.G1), 2: ("zil130", jobs_vehicles.G2), 3: ("kamaz", jobs_vehicles.G3)}[n]


# (first sprite, cab, body, loaded, scale)
def road_sets():
    out = []
    for n, food, paper, copper, water, fruit, fruit_l, rubber, rubber_l, steel, ore in (
            (1, 3332, 3420, 3428, 3436, 3444, 3460, 3452, 3468, 3356, 3364),
            (2, 3140, 3228, 3236, 3244, 3252, 3268, 3260, 3276, 3164, 3172),
            (3, 3524, 3612, 3620, 3628, 3636, 3652, 3644, 3660, 3548, 3556)):
        cab, sc = _gen(n)
        out += [(food, cab, "reefer", False, sc),
                (paper,) + (_temperate(steel)[0], "paper", True, _temperate(steel)[1]),
                (copper,) + (_temperate(ore)[0], "copper", True, _temperate(ore)[1]),
                (water, cab, "water", False, sc),
                (fruit, cab, "fruit", False, sc), (fruit_l, cab, "fruit", True, sc),
                (rubber, cab, "rubber", False, sc), (rubber_l, cab, "rubber", True, sc)]
    return out


ROAD = road_sets()

WAGONS = [(2757, "w_reefer", False), (2801, "w_paper", True), (2805, "w_copper", True), (2809, "w_water", False),
          (2813, "w_fruit", False), (2817, "w_fruit", True), (2821, "w_rubber", False), (2825, "w_rubber", True),
          (2853, "f_reefer", False), (2897, "f_paper", True), (2901, "f_copper", True)]

ENGINES = [(3017, "te116", 8), (3025, "te121", 8), (3033, "te3", 8), (3041, "l", 8), (3049, "tep70", 4),
           (3053, "gp1", 8), (3061, "te109", 4), (3065, "chme3", 8)]


def add_jobs(add):
    shift = json.load(open(SHIFT_FILE)) if os.path.exists(SHIFT_FILE) else {}
    for first, cab, body, load, scale in ROAD:
        for d in range(8):
            add(first + d, "climate_vehicles", args=dict(kind="lorry", cab=cab, body=body, load=load), dir=d,
                scale=scale, cc=True, shadow=True, wshift=tuple(shift.get(str(first + d), (0.0, 0.0))))
    for first, kind, load in WAGONS:
        for d in range(4):
            add(first + d, "climate_vehicles", args=dict(kind=kind, load=load, dir=d), dir=d, scale=1.0, cc=True)
    for first, kind, views in ENGINES:
        for d in range(views):
            add(first + d, "climate_vehicles", args=dict(kind=kind, dir=d), dir=d, scale=1.0, cc=True)
