"""Road vehicle jobs: 8 sprites per vehicle, dir 0..7 = N, NE, E, SE, S, SW, W, NW.

Sprite ids from sprites/base/base-3092-road-vehicles.pnml; which engine uses which sprite set
(and the +48/+88 'full' variants) from OpenTTD's src/roadveh_cmd.cpp (_roadveh_images,
_roadveh_full_adder) and src/table/engines.h. Only the temperate sets are replaced here; the
arctic/tropic cargos (food, paper, copper ore, water, fruit, rubber) are the climate-vehicle area's.
Import from jobs.py and call add_vehicles(add).

Generations: 1st = GAZ-51 (1946), 2nd = ZIL-130 / GAZ-53 / ZIL-131 / RAF-2203 (1960s-70s),
3rd = KamAZ-5320/5511 and MAZ-509/5335 (1970s-80s).
"""


def L(cab, body, load=False):
    return dict(kind="lorry", cab=cab, body=body, load=load)


G1, G2, G3 = 1.3, 1.2, 1.18           # lorry scales: OpenTTD draws them all about bus-sized; GAZ-51 < ZIL-130 < KamAZ

VEHICLES = [
    # first id, model args, scale
    (3284, dict(kind="zis155"), 1.0),                       # 1st passengers
    (3092, dict(kind="liaz677"), 1.0),                      # 2nd passengers
    (3476, dict(kind="ikarus260"), 1.0),                    # 3rd passengers
    # 1st generation: GAZ-51 family
    (3292, L("gaz51", "tipper"), G1),                       # coal
    (3380, L("gaz51", "tipper", "coal"), G1),
    (3300, L("gaz51", "mail"), G1),                         # mail
    (3308, L("gaz51", "tank"), G1),                         # oil
    (3316, L("gaz51", "livestock"), G1),                    # livestock
    (3324, L("gaz51", "box"), G1),                          # goods
    (3340, L("gaz51", "grain"), G1),                        # grain
    (3388, L("gaz51", "grain", "grain"), G1),
    (3348, L("gaz51", "logs"), G1),                         # wood
    (3396, L("gaz51", "logs", True), G1),
    (3364, L("gaz51", "tipper"), G1),                       # iron ore
    (3412, L("gaz51", "tipper", "ore"), G1),
    (3356, L("gaz51", "steel"), G1),                        # steel (and paper)
    (3404, L("gaz51", "steel", True), G1),
    (3372, L("gaz51", "armour"), G1),                       # valuables
    # 2nd generation
    (3100, dict(kind="zil130"), G2),                        # coal: ZIL-130 / MMZ-555 tipper
    (3188, dict(kind="zil130", load=True), G2),
    (3108, L("gaz53", "mail"), G2),                         # mail: GAZ-53 van
    (3116, L("zil130", "tank"), G2),                        # oil
    (3124, L("zil130", "livestock"), G2),                   # livestock
    (3132, L("zil130", "box"), G2),                         # goods
    (3148, L("zil130", "grain"), G2),                       # grain
    (3196, L("zil130", "grain", "grain"), G2),
    (3156, L("zil131", "logs"), G2),                        # wood: ZIL-131 6x6
    (3204, L("zil131", "logs", True), G2),
    (3172, L("zil130", "tipper"), G2),                      # iron ore
    (3220, L("zil130", "tipper", "ore"), G2),
    (3164, L("zil130", "steel"), G2),                       # steel
    (3212, L("zil130", "steel", True), G2),
    (3180, dict(kind="raf"), 1.45),                         # valuables: RAF-2203 cash van
    # 3rd generation
    (3484, L("kamaz", "tipper"), G3),                       # coal: KamAZ-5511
    (3572, L("kamaz", "tipper", "coal"), G3),
    (3492, L("kamaz", "mail"), G3),                         # mail
    (3500, L("kamaz", "tank"), G3),                         # oil
    (3508, L("kamaz", "livestock"), G3),                    # livestock
    (3516, L("kamaz", "tarp"), G3),                         # goods
    (3532, L("kamaz", "grain"), G3),                        # grain
    (3580, L("kamaz", "grain", "grain"), G3),
    (3540, L("maz", "logs"), G3),                           # wood: MAZ-509
    (3588, L("maz", "logs", True), G3),
    (3556, L("kamaz", "tipper"), G3),                       # iron ore
    (3604, L("kamaz", "tipper", "ore"), G3),
    (3548, L("maz", "steel"), G3),                          # steel: MAZ-5335
    (3596, L("maz", "steel", True), G3),
    (3564, L("gaz53", "armour"), G2),                       # valuables: armoured GAZ-53
]


def add_vehicles(add):
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veh_shift.json")
    shift = json.load(open(f)) if os.path.exists(f) else {}       # per-sprite lane alignment (roadshift.py)
    for first, args, scale in VEHICLES:
        for d in range(8):
            add(first + d, "veh", args=dict(args), dir=d, scale=scale, cc=True, shadow=True,
                wshift=tuple(shift.get(str(first + d), (0.0, 0.0))))
