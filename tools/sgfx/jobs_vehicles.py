"""Road vehicle jobs: 8 sprites per vehicle, dir 0..7 = N, NE, E, SE, S, SW, W, NW.

Sprite ids from sprites/base/base-3092-road-vehicles.pnml. Import from jobs.py and call
add_vehicles(add).
"""

VEHICLES = [
    # first id, model args, scale (OpenTTD draws all road vehicles about bus-sized)
    (3284, dict(kind="zis155"), 1.0),                 # 1st passengers
    (3092, dict(kind="liaz677"), 1.0),                # 2nd passengers
    (3476, dict(kind="ikarus260"), 1.0),              # 3rd passengers
    (3100, dict(kind="zil130"), 1.2),                 # 2nd coal unloaded
    (3188, dict(kind="zil130", load=True), 1.2),      # 2nd coal loaded
]


def add_vehicles(add):
    for first, args, scale in VEHICLES:
        for d in range(8):
            add(first + d, "veh", args=dict(args), dir=d, scale=scale, cc=True)
