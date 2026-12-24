#!/usr/bin/env python3
"""bridge_sheet.py OUT.png [--zoom 4|1] [--bpp 32|8] - every bridge head with the plain track (or road)
it continues drawn on the neighbouring tile, as OpenTTD places them, to check that rails and roads run
on without a step: the plain track/road leading in, the head, and the next middle piece beyond.

Heads (tunnelbridge_cmd.cpp): drawn at the head tile's base height; the "sloped" heads (deck level,
on an inclined tile) continue track one level (8 px) higher, the ramps on flat ground at the same
height. Middle pieces sit one level above the head tile's base, 3 units (BRIDGE_Z_START) lower.
"""
import sys
from PIL import Image, ImageDraw
import track_sheet as T

# (sprite, axis, south, sloped): shared heads 2437-2444 rail, 2445-2452 road (jobs_infra.HEADS)
HEADS = (("x", True, True), ("x", False, True), ("y", True, True), ("y", False, True),
         ("x", True, False), ("x", False, False), ("y", True, False), ("y", False, False))
MID = {("x", False): 2493, ("y", False): 2494, ("x", True): 2495, ("y", True): 2496}       # concrete bridge rear parts


def main():
    a = sys.argv[1:]
    out = a[0]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    z, bpp = int(opt("--zoom", 4)), int(opt("--bpp", 32))
    # road sprites: 1332 + index; index 0 = bits 5 (NW|SE = Y road), 1 = bits 10 (SW|NE = X road)
    plain = {("x", False): 1012, ("y", False): 1011, ("x", True): 1333, ("y", True): 1332}
    cells = []
    for road, base in ((False, 2437), (True, 2445)):
        for i, (axis, south, sloped) in enumerate(HEADS):
            sid = base + i
            # neighbour tile offsets in 1x px: tile x+1 = (-32, +16), y+1 = (+32, +16)
            if axis == "x":
                out_d, in_d = ((-32, 16), (32, -16)) if south else ((32, -16), (-32, 16))
            else:
                out_d, in_d = ((32, 16), (-32, -16)) if south else ((-32, -16), (32, 16))
            up = -8 if sloped else 0
            spr = []
            spr.append((plain[axis, road], out_d[0], out_d[1] + up))       # track leading in, behind or in front
            spr.append((sid, 0, 0))
            spr.append((MID[axis, road], in_d[0], in_d[1] - 8 + 3))
            # draw order as in game: ground sprites (the plain track or road) first, then the sortable
            # bridge sprites, the one further back (smaller screen y) first
            spr = spr[:1] + sorted(spr[1:], key=lambda s: s[2])
            cells.append(("%d %s %s %s %s" % (sid, "road" if road else "rail", axis, "S" if south else "N",
                                              "slope" if sloped else "ramp"), spr))
    cw, ch = 160 * z, 110 * z
    cols = 4
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cw, rows * ch), (40, 44, 48, 255))
    d = ImageDraw.Draw(sheet)
    for k, (name, spr) in enumerate(cells):
        tile = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ox, oy = cw // 2, 45 * z
        for sid, dx, dy in spr:
            s = T.load(sid, z, bpp)
            if s is None:
                continue
            im, xo, yo = s
            tile.alpha_composite(im, (ox + dx * z + xo, oy + dy * z + yo))
        sheet.alpha_composite(tile, ((k % cols) * cw, (k // cols) * ch))
        d.text(((k % cols) * cw + 3, (k // cols) * ch + 2), name, fill=(255, 255, 255, 255))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
