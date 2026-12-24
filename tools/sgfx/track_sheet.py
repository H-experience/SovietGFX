#!/usr/bin/env python3
"""track_sheet.py OUT.png [--zoom 4|2|1] [--bpp 32|8] [--climate temperate|arctic|snow|tropic|desert] [--slopes]

Contact sheet of every rail tile OpenTTD 16.0 can draw, composited exactly as rail_cmd.cpp
DrawTrackBits() stacks our sprites (non-overlay rail types: rail and electrified rail):

  flat, one bit / X+Y / Upper+Lower / Left+Right: one combined sprite (1011-1017, 1035, 1036)
  flat, other junctions: junction ground 1018-1022 (by the edge no track reaches), then the
          rails-only overlays in the order X 1005, Y 1006, Upper 1007, Lower 1008, Left 1010, Right 1009
  slopes: the single sloped sprite 1011 + _track_sloped_sprites[tileh] (one track only)
  halftile foundations (--slopes): lower part, then the upper part clipped by _halftile_sub_sprite
          and drawn one level (8 px) higher (foundation walls left out)

Climates use the sprite ids the climate grfs give: sub-arctic 100000 + id, snow id + 26 (base grf),
sub-tropic 200000 + id, desert 200000 + id + 26; the overlays 1005-1010 are the same everywhere.
Reads the built sprites in sprites/soviet (meta offsets, z1/z2/z4 32bpp, png 8bpp).
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SOV = os.path.join(ROOT, "sprites", "soviet")

X, Y, UPPER, LOWER, LEFT, RIGHT = 1, 2, 4, 8, 16, 32
NAMES = {X: "X", Y: "Y", UPPER: "N", LOWER: "S", LEFT: "W", RIGHT: "E"}
WAY_NE, WAY_SE, WAY_SW, WAY_NW = X | UPPER | RIGHT, Y | LOWER | RIGHT, X | LOWER | LEFT, Y | UPPER | LEFT
OVERLAY = [(X, 1005), (Y, 1006), (UPPER, 1007), (LOWER, 1008), (LEFT, 1010), (RIGHT, 1009)]
SINGLE = {Y: 1011, X: 1012, UPPER: 1013, LOWER: 1014, RIGHT: 1015, LEFT: 1016, X | Y: 1017,
          UPPER | LOWER: 1035, LEFT | RIGHT: 1036}
# slope bits W=1 S=2 E=4 N=8; _track_sloped_sprites
SLOPED = {1: 14, 2: 15, 3: 22, 4: 13, 6: 21, 7: 17, 8: 12, 9: 23, 11: 18, 12: 20, 13: 19, 14: 16}
SLOPE_TRACK = {1: RIGHT, 2: UPPER, 4: LEFT, 8: LOWER, 12: X, 6: Y, 3: X, 9: Y,
               14: RIGHT, 7: LOWER, 11: LEFT, 13: UPPER}
CORNER_TRACK = {"W": LEFT, "S": LOWER, "E": RIGHT, "N": UPPER}
HALF_SUB = {"W": (-10**6, -10**6, 32 - 33, 10**6), "S": (-10**6, 7, 10**6, 10**6),
            "E": (-31 + 33, -10**6, 10**6, 10**6), "N": (-10**6, -10**6, 10**6, 30 - 23)}


def sprites_for(bits):
    """[(sprite id, dy 1x)] as DrawTrackBits draws a flat tile with these track bits."""
    if bits in SINGLE:
        return [(SINGLE[bits], 0)]
    if not bits & WAY_NE:
        g = 0
    elif not bits & WAY_SW:
        g = 1
    elif not bits & WAY_NW:
        g = 2
    elif not bits & WAY_SE:
        g = 3
    else:
        g = 4
    return [(1018 + g, 0)] + [(sid, 0) for b, sid in OVERLAY if bits & b]


def climate_id(sid, climate):
    ground = 1011 <= sid <= 1036
    if climate == "temperate" or not ground:
        return sid
    if climate == "arctic":
        return 100000 + sid
    if climate == "snow":
        return sid + 26
    if climate == "tropic":
        return 200000 + sid
    if climate == "desert":
        return 200000 + sid + 26
    raise SystemExit("climate?")


_cache = {}


def load(sid, zoom, bpp):
    key = (sid, zoom, bpp)
    if key in _cache:
        return _cache[key]
    meta = os.path.join(SOV, "meta", "%d.json" % sid)
    if not os.path.exists(meta):
        _cache[key] = None
        return None
    m = json.load(open(meta))
    if bpp == 8:
        im = Image.open(os.path.join(SOV, "png", "%d.png" % sid))
        rgba = im.convert("RGBA")
        a = Image.fromarray(((np.asarray(im) != 0) * 255).astype("uint8"), "L")
        rgba.putalpha(a)
        w, h, xo, yo = m["base"][:4]
        if zoom > 1:
            rgba = rgba.resize((rgba.width * zoom, rgba.height * zoom), Image.NEAREST)
            xo, yo = xo * zoom, yo * zoom
    else:
        rgba = Image.open(os.path.join(SOV, "z%d" % zoom, "%d.png" % sid)).convert("RGBA")
        w, h, xo, yo = m["z%d" % zoom][:4]
    _cache[key] = (rgba, xo, yo)
    return _cache[key]


def draw(canvas, ox, oy, sid, zoom, bpp, dy=0, sub=None):
    s = load(sid, zoom, bpp)
    if s is None:
        return False
    im, xo, yo = s
    if sub:                       # SubSprite: left, top, right, bottom in 1x sprite coords from the origin
        l, t, r, b = sub
        x0, y0 = max(0, l * zoom - xo), max(0, t * zoom - yo)
        x1, y1 = min(im.width, (r + 1) * zoom - xo), min(im.height, (b + 1) * zoom - yo)
        if x1 <= x0 or y1 <= y0:
            return True
        crop = Image.new("RGBA", im.size, (0, 0, 0, 0))
        crop.paste(im.crop((x0, y0, x1, y1)), (x0, y0))
        im = crop
    canvas.alpha_composite(im, (ox + xo, oy + yo + dy * zoom))
    return True


def cell_size(zoom):
    return 72 * zoom, 52 * zoom


def main():
    a = sys.argv[1:]
    out = a[0]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    zoom, bpp, climate = int(opt("--zoom", 4)), int(opt("--bpp", 32)), opt("--climate", "temperate")
    cells = []
    for bits in range(1, 64):
        name = "+".join(NAMES[b] for b in (X, Y, UPPER, LOWER, LEFT, RIGHT) if bits & b)
        cells.append((name, [(climate_id(s, climate), dy, None) for s, dy in sprites_for(bits)]))
    if "--slopes" in a:
        for tileh, k in SLOPED.items():
            cells.append(("slope%d %s" % (tileh, NAMES[SLOPE_TRACK[tileh]]), [(climate_id(1011 + k, climate), 0, None)]))
        # halftile foundations with both parallel tracks: lower track on the slope (or flat), upper half clipped
        for corner, tileh, low in (("N", 8, LOWER), ("S", 2, UPPER), ("W", 1, RIGHT), ("E", 4, LEFT)):
            lower = [(climate_id(1011 + SLOPED[tileh], climate), 0, None)]
            fake = {"N": 13, "S": 7, "W": 11, "E": 14}[corner]      # SlopeWithThreeCornersRaised(OppositeCorner(corner))
            upper = [(climate_id(1011 + SLOPED[fake], climate), -8, HALF_SUB[corner])]
            cells.append(("half %s %s+%s" % (corner, NAMES[low], NAMES[CORNER_TRACK[corner]]), lower + upper))
    cw, ch = cell_size(zoom)
    cols = 8
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cw, rows * ch), (40, 44, 48, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, spr) in enumerate(cells):
        cx, cy = (i % cols) * cw, (i // cols) * ch
        tile = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ox, oy = cw // 2, 14 * zoom
        for sid, dy, sub in spr:
            if not draw(tile, ox, oy, sid, zoom, bpp, dy, sub):
                d.text((cx + 2, cy + ch - 24), "missing %d" % sid, fill=(255, 80, 80, 255))
        sheet.alpha_composite(tile, (cx, cy))
        d.text((cx + 3, cy + 2), name, fill=(255, 255, 255, 255))
    sheet.save(out)
    print(out, sheet.size, len(cells), "tiles")


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
