#!/usr/bin/env python3
"""water_gen.py [ID|NAME ...] - procedural temperate shore / water-edge sprites.

Same approach as terrain_gen.py (read that first): nothing is rendered in Blender, every sprite
is painted from tile-periodic textures sampled at the world (x, y) under each screen pixel, with
OpenTTD's slope maths and OpenGFX's exact outlines, so the land part of a shore tile is the very
same steppe grass as the neighbouring ground tile.

Water stays water: every water pixel of the 8bpp sprite is one of the animated palette indices
OpenGFX's own water uses (217..221), and the 32bpp sprites carry an 8bpp mask with those indices
(32bpp brightness 128 = the palette colour unchanged, lower = darker), so the palette animation
keeps running and shore water joins the sea tiles.

Shore slope k (terrain_gen numbering) goes to:
  base sprites 4062..4069 (SPR_ORIGINALSHORE: E, W, S, N, SE, NE, SW, NW), written like every
  other base sprite (sprites/soviet/png|z1|z2|z4 + meta, soviet.pnml);
  the 10 extra coast sprites (steep S, steep W, WSE, steep N, NWS, ENW, SEN, steep E, EW, NS) that
  OpenGFX's extra grf loads with replacenew(COAST_TILES_BASEGFX): written to sprites/soviet/water/
  and listed in sprites/soviet/water/water_extra.pnml (included at the end of sgfxe_extra.pnml).
"""
import json, math, os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import terrain_gen as TG
from terrain_gen import col, mix, sstep, noise, sample, N, T, SS

SOV = os.environ.get("WG_OUT") or os.path.join(ROOT, "sprites", "soviet")    # WG_OUT: a test directory
WDIR = os.path.join(SOV, "water")
WATER_IDX = (217, 218, 219, 220, 221)          # OpenGFX's sea: the animated water ramp
BRIGHT = 128                                   # 32bpp brightness of an unchanged palette colour

# slope k -> where the sprite goes
BASE_SHORE = {4062: 4, 4063: 1, 4064: 2, 4065: 8, 4066: 6, 4067: 12, 4068: 3, 4069: 9}
EXTRA_SHORE = [16, 17, 7, 15, 11, 13, 14, 18, 5, 10]       # COAST_TILES_BASEGFX order

# --------------------------------------------------------------------------- materials

SAND, SAND_DK, SAND_LT = col("#67625a"), col("#514c45"), col("#78726a")
MUD = col("#2f2c27")
PEB_A, PEB_B = col("#7c776c"), col("#5a564e")
REED_A, REED_B, REED_DRY = col("#4c4d34"), col("#3a3d2b"), col("#7a714e")


def sand():
    """Grey-brown river/sea sand with pebbles and drift lines."""
    s1 = noise(201, 3.0, 8.0)
    s2 = noise(202, 20.0, 60.0)
    grit = noise(203, 120.0, 250.0)
    a = mix(SAND, SAND_LT, 0.5 + 0.25 * s1)
    a = mix(a, SAND_DK, sstep(0.5, 1.8, -s1 + 0.4 * s2))
    a = a * (1.0 + 0.07 * s2 + 0.08 * grit)[..., None]
    h = 0.03 * s1 + 0.02 * s2 + 0.01 * grit
    rng = np.random.default_rng(204)
    X, Y = TG.grid()
    for _ in range(70):                         # pebbles and a few cobbles
        cx, cy = rng.uniform(0, T, 2)
        r = rng.uniform(0.07, 0.22) if rng.random() < 0.9 else rng.uniform(0.25, 0.4)
        dx = (X - cx + T / 2) % T - T / 2
        dy = (Y - cy + T / 2) % T - T / 2
        m = np.clip(1 - (dx * dx + dy * dy * rng.uniform(0.8, 1.6)) / (r * r), 0, 1)
        on = m > 0
        c = mix(PEB_B, PEB_A, np.full(on.sum(), rng.uniform(0.1, 0.9)))
        a[on] = c
        h = np.where(on, np.maximum(h, r * 0.7 * np.sqrt(m)), h)
    return a, h


def reeds():
    """Reed and sedge clumps: streaks along the screen vertical (world (1, 1)), dark olive and dry."""
    clump = noise(211, 4.0, 10.0)
    streak = noise(212, 30.0, 110.0, aniso=6.0, along=(1, 1))
    fine = noise(213, 80.0, 200.0, aniso=4.0, along=(1, 1))
    a = mix(REED_A, REED_B, 0.5 + 0.4 * streak)
    a = mix(a, REED_DRY, sstep(0.6, 1.8, 0.6 * streak + 0.6 * fine) * 0.8)
    h = 0.5 + 0.25 * streak + 0.1 * fine
    return a, h, clump


_lit = {}
LAND = "grass"             # the ground material on the land side (climate_water.use sets the others)


def land_at(k, x, y):
    """The land at world (x, y) as its own ground sprite shows it, before the slope's light."""
    if k and LAND in TG.HEIGHT_LEVELS:                  # snow that deepens up the slope
        return TG.level_colour(LAND, k, x, y) / land_light(k, x, y)
    c = sample(lit("grass"), x, y) * TG.slope_streaks(LAND, k, x, y)
    if k and LAND in TG.LEAF_LIGHT:                 # sunlit grass has its own hue, as on the ground sprites
        c = TG.leaf_light(c, TG.slope_light(k, x, y, cap=TG.LIT_CAP.get(LAND)), TG.LEAF_LIGHT[LAND])
    return c


def land_light(k, x, y):
    return TG.slope_light(k, x, y, cap=TG.LIT_CAP.get(LAND))[..., None]


def lit(name):
    if name not in _lit:
        if name == "grass":
            a, h = TG.material("grass")
            _lit[name] = a * TG.micro_light(h, TG.AMB.get("grass", TG.AMBIENT))[..., None]
        elif name == "sand":
            a, h = sand()
            _lit[name] = a * TG.micro_light(h, 0.45)[..., None]
        elif name == "reeds":
            a, h, clump = reeds()
            _lit[name] = a * TG.micro_light(h, 0.4)[..., None]
            _lit["clump"] = clump
    return _lit[name]


EDGE_NOISE = None


def edge_noise():
    global EDGE_NOISE
    if EDGE_NOISE is None:
        EDGE_NOISE = 0.8 * noise(221, 2.0, 6.0) + 0.35 * noise(222, 10.0, 24.0)
    return EDGE_NOISE


# --------------------------------------------------------------------------- shore painting
# e = surface height in screen pixels above the water + noise: water below W0, then a dark wet
# waterline, sand and pebbles, reeds along the edge, then the steppe grass. The water between the
# waterline (e = W0) and the sea plane (z = 0) is the shallow band: W0 = 1.8 px is 3.6 world units
# (almost a quarter tile) on a one-step slope; with 1 px and a lift of 0.35 (up to 1.4) nobody saw it at 1x, and
# from a lift of 0.8 on it becomes a bright blue halo. e is continuous across tile edges (z is, the edge noise is tile-periodic
# and fades out at z = 0), so the band joins between shore tiles and fades out before the sea tiles.
W0, MUD1, SAND1, GRASS1 = 1.8, 2.2, 3.0, 3.9
EDGE = 0.36                 # how far the edge noise bends the lines, in the same pixels
POOL = 0.3                  # no water higher than this above W0: small blue pools in the sand repeat on every tile


def paint_shore(k, aa=3):
    m, xo, yo = TG.mask1x(k)
    h1, w1 = m.shape
    w4, h4 = w1 * SS, h1 * SS
    s, r = lit("sand"), lit("reeds")
    clump = _lit["clump"]
    en = edge_noise()
    jj, ii = np.mgrid[0:h4, 0:w4].astype(float)
    acc = np.zeros((h4, w4, 3))
    wacc = np.zeros((h4, w4))
    eacc = np.zeros((h4, w4))
    for a_ in range(aa):
        for b_ in range(aa):
            sx = (ii + (a_ + 0.5) / aa) / SS + xo - 1.0
            sy = (jj + (b_ + 0.5) / aa) / SS + yo
            x, y = TG.screen_to_world(k, sx, sy)
            z = TG.height_z(k, x, y)
            e = z + EDGE * sample(en, x, y) * sstep(0.0, 1.2, z)
            light = land_light(k, x, y)
            land = mix(sample(s, x, y), land_at(k, x, y), sstep(SAND1, GRASS1, e))
            land = mix(MUD + sample(s, x, y) * 0.25, land, sstep(W0 + 0.1, MUD1 + 0.3, e))
            # reeds standing in clumps along the waterline
            def want(cx, cy):
                zc = TG.height_z(k, cx, cy)
                ec = zc + EDGE * sample(en, cx, cy) * sstep(0.0, 1.2, zc)
                dens = sstep(0.2, 1.0, sample(clump, cx, cy))
                return dens * sstep(W0 - 0.4, W0 + 0.1, ec) * sstep(MUD1 + 0.8, MUD1, ec)
            reed, rcol = reed_stalks(k, x, y, sx, want)
            light = np.where(reed[..., None], 1.0, light)
            land = np.where(reed[..., None], rcol, land)
            water = (e < W0) & (z < W0 + POOL) & ~reed
            acc += land * light
            wacc += water
            eacc += e
    rgb = TG.lin2srgb(acc / (aa * aa))
    water = wacc / (aa * aa) >= 0.5
    e = eacc / (aa * aa)
    # water brightness: murky and a little darker towards the waterline
    sxc = (ii + 0.5) / SS + xo - 1.0
    syc = (jj + 0.5) / SS + yo
    xw, yw = (syc - sxc / 2) / 2, (syc + sxc / 2) / 2                 # the water plane under the pixel
    wb = sea_bright(xw, yw)                                         # same as the sea tile
    if not STILL_WATER:                                             # soft shallow band: lighter water
        wb = wb * (1 + SHALLOW_LIFT * sstep(0.0, W0, e) ** 0.6)
    alpha = np.kron(m, np.ones((SS, SS)))
    st = still_layer(xw, yw, sstep(0.0, W0, e) ** 0.6)
    return rgb, water & (alpha > 0), wb, alpha > 0, xo, yo, None, st


def water_index(h, w, xo, yo, z):
    """Animated water index per pixel at zoom z = 4, 2, 1 (xo, yo = the sprite's offsets at that zoom,
    so the pattern is fixed to the tile and every sea / shore / river tile shows the same one). 1x: a
    random phase per pixel, like OpenGFX's sea; 2x / 4x: a finer shimmer (2 x 1 pixel ripples at 4x)
    instead of the 1x pattern blown up into blocks. OpenTTD shifts the five water colours one step
    along 217..221 every few frames, so every pixel twinkles on its own: rich up close, but OpenTTD's
    own zoom-out (point-sampling the 1x level) turns that into a sparkle, so every sprite that holds water also
    has explicit out levels with calm_index (water_zoomout.py)."""
    jj, ii = np.mgrid[0:h, 0:w]
    cw = 2 if z == 4 else 1
    px = ((ii + xo) // cw).astype(np.int64) + 4096
    py = (jj + yo).astype(np.int64) + 4096
    hsh = (px * 73856093) ^ (py * 19349663) ^ (z * 83492791)
    hsh = ((hsh ^ (hsh >> 13)) * 1274126177) & 0x7FFFFFFF
    hsh ^= hsh >> 16
    return np.array(WATER_IDX)[hsh % len(WATER_IDX)]


# calm_index per zoom-out level f: (wobble amplitude, 1x sample point inside the out pixel's f x f
# footprint). (1.0, 0, 0) everywhere reproduces the zoomed-out look of b0008d48's water, which the owner
# judged by eye (it is what OpenTTD's own point-sampling made of that water's 1x level).
CALM = {2: (1.0, 0, 0), 4: (1.0, 0, 0), 8: (1.0, 0, 0)}


def calm_index(h, w, xo, yo, f):
    """Animated water index for the zoom-OUT level f = 2, 4, 8 (xo, yo = offsets in that level's
    pixels; out pixel (c, r) stands for the 1x pixels from (f c, f r)). A smooth phase ramp instead of
    random phases: the colours sweep across the water as soft bands instead of sparkling. The phase
    rises evenly towards the south-east, 2.5 steps per tile edge along X (32 px) plus 2.5 per 16 rows,
    p = 2.5 (X / 32 + Y / 16) at a 1x point (X, Y) = (f c + dx, f r + dy) of the out pixel: the gentlest
    gradient that is periodic in the tile lattice ((32, 16) and (-32, 16) shift it by 5 and 0 steps,
    and both are multiples of f), so tiles join without seams at every out level; a wobble with a 32-px
    period (lattice periodic too) bends the bands. (This is what water_index was for every zoom from
    18d37e36 to b0008d48: calm zoomed out, flat up close.)"""
    wa, dx, dy = CALM[f]
    jj, ii = np.mgrid[0:h, 0:w]
    X = (ii + xo).astype(np.float64) * f + dx       # world (1x) pixels
    Y = (jj + yo).astype(np.float64) * f + dy
    wob = wa * (0.8 * np.sin(2 * np.pi * X / 32.0) + 0.3 * np.sin(4 * np.pi * X / 32.0 + 0.7))
    ph = np.floor(2.5 * (X / 32.0 + Y / 16.0) + wob).astype(np.int64)
    return np.array(WATER_IDX)[np.mod(ph, len(WATER_IDX))]


SEA_BRIGHT = 112          # 32bpp sea: a bit darker than the palette (128), calmer and moodier


def sea_bright(x, y):
    """32bpp brightness of the sea at world (x, y) on the water plane: slow, faint swells."""
    if "swell" not in _lit:
        _lit["swell"] = noise(251, 2.0, 6.0)
    return SEA_BRIGHT + 3.0 * sample(_lit["swell"], x, y)


# --------------------------------------------------------------------------- still water pixels
# OpenTTD's animated water colours (217..221) are a saturated navy ramp, and a masked 32bpp pixel can
# only scale its palette colour's brightness, not its hue. So the water is a mix: a share of its
# pixels keeps the animated indices (the old random-phase pattern, water_index), the others are
# "still" pixels: plain colours without a mask (8bpp: the nearest non-animated palette colour). Up
# close the mix reads as one grey steel blue that still shimmers; the still share and colour carry
# the look:
# * deep water: P_DEEP still pixels in STEEL, a cool grey as bright as the animated ramp, so the mix
#   is grey-blue, not a noise of light and dark pixels;
# * swell: sparse, long and faint streaks (STEEL_SWELL, more still pixels), not uniform noise;
# * shallow band along shores and river banks: more still pixels, mixed towards SHALLOW (grey-brown,
#   lighter) up to the waterline.
# Which pixels are still is a hash of the absolute pixel position at each zoom level (like
# water_index), so the mix joins across tiles; overlays (river banks) use the same hash, so their band
# pixels on top of the flat river water line up with the shore tiles' bands.
STEEL = col("#42464a")          # a cool grey as bright as the animated ramp at SEA_BRIGHT
STEEL_SWELL = col("#53585c")
SHALLOW = col("#766e5d")
P_DEEP, P_SWELL, P_SHALLOW = 0.65, 0.82, 0.95
# Review M2 / owner ("old water is better zoomed in"): the still pixels read as grey/blue denim noise at
# 4x and in canals, and the shallow band as blue dots on brown. Off: every water pixel animates again
# (the old pattern at full strength); the shallow band is a soft 32bpp brightness lift instead
# (SHALLOW_LIFT). The still-pixel code stays for experiments (STILL_WATER=1).
STILL_WATER = bool(os.environ.get("STILL_WATER"))
SHALLOW_LIFT = 0.45


def still_rand(h, w, xo, yo, z, layer=0):
    """0..1 per pixel at zoom z = 4, 2, 1 (xo, yo = offsets at that zoom), fixed to the screen lattice.
    4x: 2 x 1 pixel cells (as water_index), so still pixels are short level dashes. layer 1: the
    overlays' own hash (independent of the water's still pixels beneath them)."""
    jj, ii = np.mgrid[0:h, 0:w]
    cw = 2 if z == 4 else 1
    px = ((ii + xo) // cw).astype(np.int64) + 4096
    py = (jj + yo).astype(np.int64) + 4096
    hsh = (px * 2654435761) ^ (py * 40503) ^ (z * 2246822519) ^ (layer * 668265263)
    hsh = ((hsh ^ (hsh >> 15)) * 2246822519) & 0x7FFFFFFF
    hsh = ((hsh ^ (hsh >> 13)) * 3266489917) & 0x7FFFFFFF
    hsh ^= hsh >> 16
    return (hsh % 65536) / 65536.0


def swell(x, y):
    """0..1: sparse, long swell crests on the water plane (world coords), running along the screen
    horizontal (world (1, -1)) and slightly bent."""
    if "crest" not in _lit:
        a = noise(281, 3.5, 9.0, aniso=7.0, along=(1, -1))
        b = noise(282, 1.0, 3.0)
        _lit["crest"] = a * (0.75 + 0.35 * b)
    return sstep(1.4, 2.3, sample(_lit["crest"], x, y))


def still_layer(x, y, shallow, wb=None):
    """Still-pixel share p (0..1) and colour c per 4x pixel for water at world (x, y) on the water
    plane; shallow = 0 (deep) .. 1 (at the waterline). wb: 32bpp water brightness (slope light on
    rapids) scales the colour like the animated pixels'."""
    sw = swell(x, y) * (1 - shallow)
    if "patch" not in _lit:
        _lit["patch"] = noise(283, 1.0, 2.5)
    pt = sample(_lit["patch"], x, y)
    p = np.clip(P_DEEP + 0.05 * pt + (P_SWELL - P_DEEP) * sw, 0, 1)
    p = p + (P_SHALLOW - p) * shallow
    if not STILL_WATER:
        p = np.zeros_like(p)
    c = STEEL * (1 + 0.035 * pt)[..., None]
    c = mix(c, STEEL_SWELL, sw * 0.8)
    c = TG.lin2srgb(mix(c, SHALLOW, sstep(0.0, 1.0, shallow) ** 0.8))
    if wb is not None:
        c = c * (wb / SEA_BRIGHT)[..., None]
    return {"p": p, "c": c}


def still_at(still, z, h, w, xo, yo, f, layer=0):
    """Still-pixel mask and colour at zoom z (f = SS // z 4x pixels per pixel; xo, yo at that zoom)."""
    pz = _rs(still["p"], f)
    cz = _rs(still["c"] * still["p"][..., None], f) / np.maximum(pz, 1e-6)[..., None]
    on = still_rand(h, w, xo, yo, z, layer) < pz
    return on, cz


def paint_slopewater(k, foam):
    """Water running down slope k (river rapids / lock water): the sea's pattern, lit by the slope,
    with light streaks of foam (the lighter animated indices) along the fall line if foam."""
    m, xo, yo = TG.mask1x(k)
    h4, w4 = m.shape[0] * SS, m.shape[1] * SS
    jj, ii = np.mgrid[0:h4, 0:w4].astype(float)
    sx = (ii + 0.5) / SS + xo - 1.0
    sy = (jj + 0.5) / SS + yo
    x, y = TG.screen_to_world(k, sx, sy)
    opq = np.kron(m, np.ones((SS, SS))) > 0
    wb = sea_bright(x, y) * np.clip(TG.slope_light(k, x, y), 0.8, 1.2)
    fm = np.zeros(opq.shape, bool)
    if foam:
        # fall line: along x for slopes NE / SW (3, 12), along y for SE / NW (6, 9)
        along = (1, 0) if k in (3, 12) else (0, 1)    # fall line: x for NE / SW slopes, y for SE / NW
        st = noise(271 + k, 6.0, 30.0, aniso=7.0, along=along)
        fm = sample(st, x, y) > 1.1
    still = still_layer(x, y, np.zeros(x.shape), wb)
    return np.zeros((h4, w4, 3)), opq, wb, opq.astype(float), xo, yo, fm, still


def paint_sea():
    m, xo, yo = TG.mask1x(0)
    h4, w4 = m.shape[0] * SS, m.shape[1] * SS
    jj, ii = np.mgrid[0:h4, 0:w4].astype(float)
    sx = (ii + 0.5) / SS + xo - 1.0
    sy = (jj + 0.5) / SS + yo
    x, y = (sy - sx / 2) / 2, (sy + sx / 2) / 2
    opq = np.kron(m, np.ones((SS, SS))) > 0
    still = still_layer(x, y, np.zeros(x.shape))
    return np.zeros((h4, w4, 3)), opq, sea_bright(x, y), opq.astype(float), xo, yo, None, still


# --------------------------------------------------------------------------- output

def _pal():
    import palettize as P
    return P


def _rs(a, f):
    h, w = a.shape[0] // f, a.shape[1] // f
    return a.reshape(h, f, w, f, *a.shape[2:]).mean(axis=(1, 3))


def write_zooms(name, outdir, rgb4, water4, wb4, cover4, xo, yo, foam4=None, still=None):
    """32bpp z4/z2/z1 (+ water masks if there is water). cover4 = opacity 0..1 (soft edges allowed).
    still: still-pixel layer (still_layer): on water, its pixels become plain colours (no mask); on an
    overlay without water (river banks), opaque pixels where the overlay is otherwise transparent.
    Returns {z: [w, h, xoff, yoff, has_mask]}."""
    P = _pal()
    info = {}
    h4, w4 = water4.shape
    has_water = bool(water4.any())
    for z in (4, 2, 1):
        f = SS // z
        h, w = h4 // f, w4 // f
        cov = _rs(cover4.astype(float), f)
        rgb = _rs(rgb4 * cover4[..., None], f) / np.maximum(cov, 1e-6)[..., None]
        wat = _rs(water4.astype(float), f) >= 0.5
        wb = _rs(wb4, f)
        out = np.zeros((h, w, 4), np.uint8)
        out[..., :3] = rgb.round().clip(0, 255)
        a = cov * 255
        a = np.where(a < 24, 0, np.where(a > 230, 255, a))
        out[..., 3] = a.round()
        wat &= out[..., 3] > 0
        out[wat, :3] = np.round(wb[wat]).clip(0, 255)[:, None].astype(np.uint8)
        out[wat, 3] = 255
        fz = _rs(foam4.astype(float), f) >= 0.5 if foam4 is not None else np.zeros((h, w), bool)
        sm = np.zeros((h, w), bool)
        if still is not None:
            sm, sc = still_at(still, z, h, w, xo * z, yo * z, f, 0 if has_water else 1)
            sm &= (wat & ~fz) if has_water else (out[..., 3] == 0)
            out[sm, :3] = np.round(sc[sm]).clip(0, 255).astype(np.uint8)
            out[sm, 3] = 255
        d = os.path.join(outdir, "z%d" % z)
        os.makedirs(d, exist_ok=True)
        Image.fromarray(out, "RGBA").save(os.path.join(d, "%s.png" % name))
        if has_water:
            idx = water_index(h, w, xo * z, yo * z, z)
            idx = np.where(fz, np.where(idx % 2 == 0, 222, 223), idx)
            mask = np.where(wat & ~sm, idx, 0).astype(np.uint8)
            mi = Image.fromarray(mask, "P")
            mi.putpalette(P.PAL)
            mi.save(os.path.join(d, "%s_m.png" % name), transparency=0)
        info[z] = [w, h, xo * z, yo * z, has_water]
    return info


def write_8bpp(name, outdir, rgb4, water4, cover4, xo, yo, foam4=None, still=None):
    """The land gets the ground tiles' own 8bpp colours (finish.quantise, same pattern at the same screen spot)."""
    import finish as F
    P = _pal()
    cov = _rs(cover4.astype(float), SS)
    rgb = _rs(rgb4 * cover4[..., None], SS) / np.maximum(cov, 1e-6)[..., None]
    h, w = cov.shape
    wat = _rs(water4.astype(float), SS) >= 0.5
    opq = cov >= 0.5
    fz = _rs(foam4.astype(float), SS) >= 0.5 if foam4 is not None else np.zeros((h, w), bool)
    sm = np.zeros((h, w), bool)
    if still is not None:
        sm, sc = still_at(still, 1, h, w, xo, yo, SS, 0 if water4.any() else 1)
        sm &= (wat & ~fz) if water4.any() else ~opq
        rgb = np.where(sm[..., None], sc, rgb)
    jj, ii = np.mgrid[0:h, 0:w]
    idx = F.quantise(rgb.round().clip(0, 255).astype(np.uint8).reshape(-1, 3), (ii + xo).reshape(-1), (jj + yo).reshape(-1),
                     "snowground" if LAND.startswith("snow") else "sandground" if LAND.startswith("desert") else "ground").reshape(h, w)
    widx = water_index(h, w, xo, yo, 1)
    widx = np.where(fz, np.where(widx % 2 == 0, 222, 223), widx)
    idx = np.where(wat & ~sm, widx, idx)
    idx[~(opq | wat | sm)] = 0
    if not idx.any():                      # NML needs at least one pixel
        idx[h // 2, w // 2] = 0
    out = Image.fromarray(idx.astype(np.uint8), "P")
    out.putpalette(P.PAL)
    d = os.path.join(outdir, "png")
    os.makedirs(d, exist_ok=True)
    out.save(os.path.join(d, "%s.png" % name), transparency=0)
    return [w, h, xo, yo]


def make_shore(k):
    return paint_sea() if k is None else paint_shore(k)


def write_base(sid, k):
    rgb, wat, wb, opq, xo, yo, foam, still = make_shore(k)
    base = write_8bpp(str(sid), SOV, rgb, wat, opq, xo, yo, still=still)
    zi = write_zooms(str(sid), SOV, rgb, wat, wb, opq, xo, yo, still=still)
    m = {"base": base + ["ANIM"]}
    for z, v in zi.items():
        m["z%d" % z] = v
    import water_zoomout
    water_zoomout.make(SOV, str(sid), m)                     # out 2x / 4x / 8x with the calm pattern (if water)
    os.makedirs(os.path.join(SOV, "meta"), exist_ok=True)
    json.dump(m, open(os.path.join(SOV, "meta", "%d.json" % sid), "w"))
    print("shore", sid, "slope", k, m["base"], flush=True)


def write_named(name, painted):
    rgb, wat, wb, cov, xo, yo = painted[:6]
    foam = painted[6] if len(painted) > 6 else None
    still = painted[7] if len(painted) > 7 else None
    base = write_8bpp(name, WDIR, rgb, wat, cov, xo, yo, foam4=foam, still=still)
    zi = write_zooms(name, WDIR, rgb, wat, wb, cov, xo, yo, foam4=foam, still=still)
    import water_zoomout
    zi["base"] = base
    water_zoomout.make(WDIR, name, zi)                       # out 2x / 4x / 8x with the calm pattern (if water)
    del zi["base"]
    return [name, base, zi]


# --------------------------------------------------------------------------- water edges (overlays)
# Canal dikes and river banks are drawn over the flat (or sloped) water tile, one sprite per piece
# (OpenTTD's DrawWaterEdges): 0..3 edges NE, SE, SW, NW (neighbour there is land), 4..7 outer
# corners E, S, W, N (both edges there are land), 8..11 inner corners E, S, W, N (both edges water,
# the diagonal tile land). Our edge strips run the whole tile edge, so outer corners are already
# covered and stay empty; inner corners are quarter circles that round off strips meeting there.
EDGE_SLOPES = [0, 6, 12, 3, 9]             # river sets: flat, then slopes SE, NE, SW, NW
CORNERS = {"E": (0.0, T), "S": (T, T), "W": (T, 0.0), "N": (0.0, 0.0)}


def bank_depth(piece, x, y):
    """How far (world units) a point lies inside the bank, measured from the land edge of the tile."""
    if piece < 4:
        return (x, T - y, T - x, y)[piece]     # distance from the NE, SE, SW, NW edge
    if piece < 8:
        return np.full(x.shape, 99.0)
    cx, cy = CORNERS["ESWN"[piece - 8]]
    return np.hypot(x - cx, y - cy)


def screen_to_world_dz(k, sx, sy, dz):
    """World (x, y) of the point dz screen pixels below the surface of slope k under (sx, sy)."""
    d = sx / 2.0
    s = sy.copy()
    for _ in range(40):
        x, y = (s - d) / 2, (s + d) / 2
        s = sy + TG.height_z(k, x, y) - dz
    return (s - d) / 2, (s + d) / 2


CONC, CONC_DK, CONC_STAIN = col("#8a8882"), col("#6d6b66"), col("#4b4a46")
RUST = col("#6e5340")
WETGRASS = np.array([0.78, 0.86, 0.80])


def concrete_bank():
    """Canal embankment top: cast slabs 2 units long, worn, with weeds in the joints."""
    X, Y = TG.grid()
    s1 = noise(301, 3.0, 9.0)
    grit = noise(302, 120.0, 250.0)
    stain = sstep(0.8, 2.0, noise(303, 4.0, 12.0))
    tone = np.random.default_rng(304).uniform(0.9, 1.06, 64)
    a = CONC * (tone[(np.floor(X / 2.0) * 7 + np.floor(Y / 2.0) * 3).astype(int) % 64]
                * (1 + 0.04 * s1 + 0.06 * grit))[..., None]
    a = mix(a, CONC_STAIN, stain * 0.45)
    h = 0.01 * s1
    return a, h


REED_CELL = 48                    # stalk cells per tile edge (1/3 world unit)
_rrng = np.random.default_rng(241)
REED_J = _rrng.random((4, REED_CELL, REED_CELL))
REED_BASE, REED_MID, REED_TIP = col("#3b3f2a"), col("#596042"), col("#8f8459")


def reed_stalks(k, x, y, sx, want, hmax=3.2, width=0.32):
    """Reeds standing up from the ground: for each pixel, march down the screen to find a stalk
    whose foot is below it. want(cx, cy) -> stalk height factor 0..1 at a foot point (0 = none).
    Returns (hit mask, colour)."""
    c = T / REED_CELL
    hit = np.zeros(x.shape, bool)
    colr = np.zeros(x.shape + (3,))
    for t in np.arange(0.0, hmax, 0.2):
        xb, yb = x + t / 2, y + t / 2
        i = np.floor(xb / c).astype(int)
        j = np.floor(yb / c).astype(int)
        for di, dj in ((0, 0), (1, 0), (0, 1)):
            ii_, jj_ = (i + di) % REED_CELL, (j + dj) % REED_CELL
            cx = (i + di + REED_J[0, ii_, jj_]) * c
            cy = (j + dj + REED_J[1, ii_, jj_]) * c
            inside = (cx >= 0) & (cx < T) & (cy >= 0) & (cy < T)    # feet in the neighbour tile are its own
            hs = want(np.clip(cx, 0, T - 1e-3), np.clip(cy, 0, T - 1e-3)) * inside * hmax * (0.55 + 0.45 * REED_J[2, ii_, jj_])
            tp = (cx + cy - TG.height_z(k, cx, cy)) - (x + y - TG.height_z(k, x, y))   # px above the foot
            lean = (REED_J[3, ii_, jj_] - 0.5) * 0.5
            ssx = 2 * (cy - cx) + lean * tp
            on = ~hit & (np.abs(sx - ssx) < width) & (tp >= 0) & (tp < hs)
            u = np.clip(tp / np.maximum(hs, 1e-6), 0, 1)[..., None]
            cc = np.where(u < 0.5, REED_BASE + (REED_MID - REED_BASE) * u * 2, REED_MID + (REED_TIP - REED_MID) * (u - 0.5) * 2)
            shade = (0.85 + 0.3 * (sx - ssx > 0))[..., None]
            colr = np.where(on[..., None], cc * shade, colr)
            hit |= on
    return hit, colr


def paint_edge(style, k, piece, aa=3):
    """Overlay for one water-edge piece. style: 'river' (natural reed bank) or 'canal' (concrete)."""
    m, xo, yo = TG.mask1x(k)
    h1, w1 = m.shape
    w4, h4 = w1 * SS, h1 * SS
    en = edge_noise()
    if style == "river":
        s, r = lit("sand"), lit("reeds")
        clump = _lit["clump"]
        rn = noise(231, 1.5, 4.0)
        B = 3.0
    else:
        if "conc" not in _lit:
            ca, chh = concrete_bank()
            _lit["conc"] = ca * TG.micro_light(chh, 0.55)[..., None]
        cb = _lit["conc"]
        B = 2.4
        DZ = 6.0                 # screen pixels from the bank top down to the canal water
    jj, ii = np.mgrid[0:h4, 0:w4].astype(float)
    acc = np.zeros((h4, w4, 3))
    cov = np.zeros((h4, w4))
    band = np.zeros((h4, w4))          # shallow band in front of the bank: 1 at the waterline .. 0
    for a_ in range(aa):
        for b_ in range(aa):
            sx = (ii + (a_ + 0.5) / aa) / SS + xo - 1.0
            sy = (jj + (b_ + 0.5) / aa) / SS + yo
            x, y = TG.screen_to_world(k, sx, sy)
            light = land_light(k, x, y)
            dep = bank_depth(piece, x, y)
            if style == "river":
                nz = sample(rn, x, y)
                f = B + 0.8 * nz - dep            # > 0 inside the bank; 0 = waterline
                land = land_at(k, x, y)
                # wet meadow: darker, lusher grass towards the water, then a band of mud
                land = mix(land, land * WETGRASS, sstep(2.6, 0.8, f))
                land = mix(MUD + sample(s, x, y) * 0.3, land, sstep(0.05, 1.0, f))
                def want(cx, cy, piece=piece):
                    fb = B + 0.8 * sample(rn, cx, cy) - bank_depth(piece, cx, cy)
                    dens = sstep(-0.3, 0.6, sample(clump, cx, cy))
                    band = sstep(-0.9, -0.3, fb) * sstep(1.8, 0.9, fb)
                    if piece >= 8:
                        band = band * (bank_depth(piece, cx, cy) < B + 2.0)
                    return dens * band * (REED_J[2, (cx * 3).astype(int) % 48, (cy * 3).astype(int) % 48] < 0.85)
                reed, rcol = reed_stalks(k, x, y, sx, want)
                land = np.where(reed[..., None], rcol, land)
                inside = (f > 0) | reed
                if piece >= 8:                     # inner corners only reach into the tile
                    inside &= dep < B + 2.0
                acc += np.where(inside[..., None], land * light, 0)
                cov += inside
                band += np.where(inside, 0.0, sstep(-BAND, 0.0, f))
            else:
                f = B - dep
                top = f > 0
                xw, yw = screen_to_world_dz(k, sx, sy, DZ)
                wall = ~top & (B - bank_depth(piece, xw, yw) > 0)
                if piece >= 8:
                    # only the quarter of the corner disc inside this tile is land (the whole disc
                    # projected down was drawn as a dark half-disc of wall hanging into the water), and
                    # the wall is the arc swept down over the wall height, not the disc moved down
                    wall = np.zeros(top.shape, bool)
                    for hh in np.linspace(0.0, DZ, 13):
                        xh, yh = screen_to_world_dz(k, sx, sy, hh)
                        wall |= (B - bank_depth(piece, xh, yh) > 0) & (xh >= 0) & (xh <= T) & (yh >= 0) & (yh <= T)
                    wall &= ~top
                col_top = sample(cb, x, y)
                # kerb: a lighter edge stone along the water, weedy verge along the land side
                col_top = mix(col_top, col_top * 1.18, (f < 0.35) * 1.0)
                col_top = mix(col_top, mix(land_at(k, x, y), col_top, np.full(f.shape, 0.4)), (dep < 0.25) * 1.0)
                # wall face: darker, wet stain near the water, rust streaks from the kerb
                depth_in_wall = (B - bank_depth(piece, xw, yw))            # 0 at kerb .. grows downwards
                streak = noise(305, 20.0, 60.0, aniso=8.0, along=(1, 1))
                cw = CONC_DK * (0.75 + 0.08 * sample(streak, x, y))[..., None]
                cw = mix(cw, RUST * 0.8, sstep(1.0, 2.0, sample(streak, x, y)) * 0.5)
                wet = sstep(DZ * 0.25, DZ * 0.45, depth_in_wall)          # waterline stain
                cw = mix(cw, CONC_STAIN * 0.6, wet * 0.8)
                face = 0.62 if piece == 0 else 0.5
                if piece >= 8:
                    # inner corners: a curved wall, shaded by where its face points (it was one flat
                    # dark tone and read as a dark half-disc at 4x), matching the straight walls at
                    # both ends: facing +x like the NE dike (0.62), facing +y like the others (0.5)
                    ccx, ccy = CORNERS["ESWN"[piece - 8]]
                    nx, ny = xw - ccx, yw - ccy
                    nn = np.maximum(np.hypot(nx, ny), 1e-6)
                    nx, ny = np.abs(nx / nn), np.abs(ny / nn)
                    face = (0.62 * nx * nx + 0.5 * ny * ny + 0.08 * nx * ny)[..., None]
                    # and the rounded kerb on top keeps its lit edge all the way round
                c = np.where(top[..., None], col_top * light, cw * face)
                inside = top | wall
                acc += np.where(inside[..., None], c, 0)
                cov += inside
                fb = sstep(-CBAND, 0.0, B - bank_depth(piece, xw, yw))
                if piece >= 8:
                    fb = fb * ((xw >= 0) & (xw <= T) & (yw >= 0) & (yw <= T))
                band += np.where(inside, 0.0, fb)
    cov /= aa * aa
    rgb = TG.lin2srgb(acc / np.maximum(cov * aa * aa, 1e-6)[..., None])
    cov *= np.kron(m, np.ones((SS, SS)))
    if style == "canal":     # the wall may hang below the tile outline only inside the diamond
        pass
    zero = np.zeros(cov.shape, bool)
    band = band / (aa * aa) * np.kron(m, np.ones((SS, SS)))
    if style == "river":
        # the flat river water beneath has P_DEEP still pixels already: this many more on top give
        # the shore tiles' share, browner, as their colour is mixed with the steel ones beneath
        q = (P_SHALLOW - P_DEEP) / (1 - P_DEEP) * band
        c = TG.lin2srgb(mix(np.broadcast_to(STEEL, band.shape + (3,)), SHALLOW, np.sqrt(band)))
    else:
        # canal: no beach, a dark wet shadow strip at the foot of the dike wall
        q = 0.75 * band
        c = TG.lin2srgb(np.broadcast_to(STEEL * 0.55, band.shape + (3,)))
    if not STILL_WATER:
        q = np.zeros_like(q)
    return rgb, zero, np.zeros(cov.shape), cov, xo, yo, None, {"p": q, "c": c}


BAND, CBAND = 2.0, 0.9            # shallow band in front of river banks / canal dikes, world units


def write_edges(style):
    out = []
    slopes = EDGE_SLOPES if style == "river" else [0]
    for k in slopes:
        for piece in range(12):
            name = "%s_%d_%d" % (style, k, piece)
            out.append(write_named(name, paint_edge(style, k, piece)))
        print(style, "edges, slope", k, flush=True)
    return out


# --------------------------------------------------------------------------- rocks in the sea
# SPR_OVERLAY_ROCKS_WATER_COAST: 19 slope sprites drawn over sea (flat) and shore tiles with rocks.
# OpenGFX has none (OpenTTD copies the land rock overlay); ours are granite boulders, wet and dark at
# the foot, set away from the tile edges so plain neighbours never cut one.

ROCK_A, ROCK_B, ROCK_WET = col("#77746e"), col("#5d5b57"), col("#34332f")


def boulders():
    if "boulders" in _lit:
        return _lit["boulders"]
    X, Y = TG.grid()
    rng = np.random.default_rng(261)
    h = np.zeros((N, N))
    rough = noise(262, 25.0, 70.0)
    spots = []
    while len(spots) < 16:              # a loose scatter, no tell-tale cluster that repeats per tile
        cx, cy = rng.uniform(2.2, 13.8, 2)
        r = rng.choice([rng.uniform(0.7, 1.15), rng.uniform(0.25, 0.55)], p=None) if len(spots) % 3 else rng.uniform(0.6, 1.0)
        if all(math.hypot(cx - a_, cy - b_) > r + r_ + 0.8 for a_, b_, r_ in spots):
            spots.append((cx, cy, r))
    for cx, cy, r in spots:
        ang = rng.uniform(0, math.pi)
        dx, dy = X - cx, Y - cy
        u = (dx * math.cos(ang) + dy * math.sin(ang)) / (r * rng.uniform(1.0, 1.4))
        v = (-dx * math.sin(ang) + dy * math.cos(ang)) / r
        m = np.clip(1 - (u * u + v * v) - 0.04 * rough, 0, 1)
        h = np.maximum(h, (r * 1.1 * m ** 0.5) * (m > 0))
    a = mix(ROCK_B, ROCK_A, np.clip(0.5 + 0.5 * rough, 0, 1))
    a = mix(a, col("#8a8862"), (noise(263, 15.0, 40.0) > 1.3) * 0.4)      # lichen
    a = mix(a, ROCK_WET, sstep(0.18, 0.02, h))                           # wet at the waterline
    lit_ = a * TG.micro_light(h, 0.25)[..., None]
    _lit["boulders"] = (lit_, h)
    return _lit["boulders"]


def paint_rocks(k, aa=3):
    m, xo, yo = TG.mask1x(k)
    h1, w1 = m.shape
    w4, h4 = w1 * SS, h1 * SS
    lit_, hb = boulders()
    pop = hb / TG.Z_M
    hmax = pop.max()
    jj, ii = np.mgrid[0:h4, 0:w4].astype(float)
    acc = np.zeros((h4, w4, 3))
    cov = np.zeros((h4, w4))
    steps = int(math.ceil(hmax / 0.2))
    for a_ in range(aa):
        for b_ in range(aa):
            sx = (ii + (a_ + 0.5) / aa) / SS + xo - 1.0
            sy = (jj + (b_ + 0.5) / aa) / SS + yo
            found = np.zeros(sx.shape, bool)
            c = np.zeros(sx.shape + (3,))
            for i in range(steps, -1, -1):
                t = i * hmax / steps
                xt, yt = TG.screen_to_world(k, sx, sy + t)
                hit = ~found & (sample(pop, xt, yt) >= max(t, 0.02))
                c = np.where(hit[..., None], sample(lit_, xt, yt) * TG.slope_light(k, xt, yt)[..., None], c)
                found |= hit
            acc += c
            cov += found
    rgb = TG.lin2srgb(acc / np.maximum(cov, 1e-6)[..., None])
    cov = cov / (aa * aa) * np.kron(m, np.ones((SS, SS)))
    zero = np.zeros(cov.shape, bool)
    return rgb, zero, np.zeros(cov.shape), cov, xo, yo


def write_rocks():
    return [write_named("rocks%d" % k, paint_rocks(k)) for k in range(19)]


# --------------------------------------------------------------------------- pnml

REL = "sprites/soviet/water/"
ZN = ((4, "ZOOM_LEVEL_IN_4X"), (2, "ZOOM_LEVEL_IN_2X"), (1, "ZOOM_LEVEL_NORMAL"))


def _entries(L, sprites, flags="ANIM"):
    for name, (w, h, xo, yo), _ in sprites:
        L.append('\t[0, 0, %d, %d, %d, %d, %s, "%spng/%s.png"]' % (w, h, xo, yo, flags, REL, name))


def _alts(L, block, sprites):
    for z, zname in ZN:
        L.append('alternative_sprites(%s, %s, BIT_DEPTH_32BPP) {' % (block, zname))
        for ent in sprites:
            if ent is None:
                continue
            name, _, zi = ent
            w, h, xo, yo, has_m = zi[z] if z in zi else zi[str(z)]
            m = ', "%sz%d/%s_m.png"' % (REL, z, name) if has_m else ""
            L.append('\t[0, 0, %d, %d, %d, %d, ANIM, "%sz%d/%s.png"%s]' % (w, h, xo, yo, REL, z, name, m))
        L.append("}")
    # explicit zoom-out levels (water_zoomout.py), only if every sprite of the block has them
    from water_zoomout import OUTS
    ents = [e for e in sprites if e is not None]
    for f, zname in OUTS:
        if ents and all("o%d" % f in e[2] for e in ents):
            L.append('alternative_sprites(%s, %s, BIT_DEPTH_32BPP) {' % (block, zname))
            for name, _, zi in ents:
                w, h, xo, yo, has_m = zi["o%d" % f]
                m = ', "%so%d/%s_m.png"' % (REL, f, name) if has_m else ""
                L.append('\t[0, 0, %d, %d, %d, %d, ANIM, "%so%d/%s.png"%s]' % (w, h, xo, yo, REL, f, name, m))
            L.append("}")
        if ents and all("p%d" % f in e[2] for e in ents):
            L.append('alternative_sprites(%s, %s, BIT_DEPTH_8BPP) {' % (block, zname))
            for name, _, zi in ents:
                w, h, xo, yo = zi["p%d" % f]
                L.append('\t[0, 0, %d, %d, %d, %d, ANIM, "%so%d/%s_p.png"]' % (w, h, xo, yo, REL, f, name))
            L.append("}")


def write_extra_pnml(sets):
    L = ["// Generated by tools/sgfx/water_gen.py: SovietGFX water sprites that live in the extra grf.",
         "// Included at the end of sgfxe_extra.pnml, so these load over OpenGFX's (later Action 5 / 3 wins).", ""]
    shores = sets.get("shore")
    if shores:
        L.append("if (climate == CLIMATE_TEMPERATE) {")
        L.append('replacenew sov_coast(COAST_TILES_BASEGFX, "%spng/%s.png") {' % (REL, shores[0][0]))
        _entries(L, shores)
        L.append("}")
        _alts(L, "sov_coast", shores)
        L.append("}")
        L.append("")
    if sets.get("river"):
        L.append('spriteset(sov_riverbank_temperate, "") {')
        _entries(L, sets["river"])
        L.append("}")
        _alts(L, "sov_riverbank_temperate", sets["river"])
        L.append("switch(FEAT_CANALS, SELF, sov_riverbank_climate, climate) {")
        L.append("\tCLIMATE_TEMPERATE: sov_riverbank_temperate;")
        L.append("\tswitch_riverbank_climate;")
        L.append("}")
        L.append("item(FEAT_CANALS, riverbanks) { graphics { default: sov_riverbank_climate; } }")
        L.append("")
    if sets.get("rocks"):
        L.append("if (climate == CLIMATE_TEMPERATE) {")
        L.append('replacenew sov_sea_rocks(OVERLAY_ROCKS, "%spng/%s.png", 95) {' % (REL, sets["rocks"][0][0]))
        _entries(L, sets["rocks"])
        L.append("}")
        _alts(L, "sov_sea_rocks", sets["rocks"])
        L.append("}")
        L.append("")
    if sets.get("riverwater"):
        # river water (WF_RIVER_SLOPE, flat + rapids on slopes SE, NE, SW, NW) and canal / lock water
        # (WF_WATERCLIFFS): the sea's pattern and brightness, so river mouths and harbours join
        for st, item in (("riverwater", "riverwater"), ("canalwater", "canalwater")):
            L.append('spriteset(sov_%s, "") {' % st)
            _entries(L, sets[st])
            L.append("}")
            _alts(L, "sov_" + st, sets[st])
            L.append("item(FEAT_CANALS, %s) { graphics { default: sov_%s; } }" % (item, st))
        L.append("")
    if sets.get("canal"):
        L.append('spriteset(sov_canal_sides_temperate, "") {')
        _entries(L, sets["canal"])
        L.append("}")
        _alts(L, "sov_canal_sides_temperate", sets["canal"])
        L.append("switch(FEAT_CANALS, SELF, sov_canal_sides_climate, climate) {")
        L.append("\tCLIMATE_TEMPERATE: sov_canal_sides_temperate;")
        L.append("\tcanal_sides_climate_switch;")
        L.append("}")
        L.append("item(FEAT_CANALS, dikes) { graphics { default: sov_canal_sides_climate; } }")
        L.append("")
    os.makedirs(WDIR, exist_ok=True)
    open(os.path.join(WDIR, "water_extra.pnml"), "w").write("\n".join(L) + "\n")


from jobs_water import EXTRA_IDS, extra_jobs     # ids 90000-90999 for the extra-grf sprites


def export_extra(sets):
    """Copy the extra-grf sprites to sprites/soviet/{png,z*,meta}/<id> (the shared convention)."""
    import shutil
    for sid, st, i, _ in extra_jobs():
        if st not in sets:
            continue
        name, base, zi = sets[st][i]
        shutil.copyfile(os.path.join(WDIR, "png", name + ".png"), os.path.join(SOV, "png", "%d.png" % sid))
        m = {"base": list(base) + ["ANIM"]}
        for z in (4, 2, 1):
            v = zi[str(z)] if str(z) in zi else zi[z]
            for suf in ("", "_m") if v[4] else ("",):
                shutil.copyfile(os.path.join(WDIR, "z%d" % z, name + suf + ".png"),
                                os.path.join(SOV, "z%d" % z, "%d%s.png" % (sid, suf)))
            m["z%d" % z] = list(v)
        for f in (2, 4, 8):                    # zoom-out levels (water_zoomout.py)
            o, p = zi.get("o%d" % f), zi.get("p%d" % f)
            if not (o and p):              # no water, no out levels: remove old ones
                for suf in ("", "_m", "_p"):
                    stale = os.path.join(SOV, "o%d" % f, "%d%s.png" % (sid, suf))
                    if os.path.exists(stale):
                        os.remove(stale)
                continue
            os.makedirs(os.path.join(SOV, "o%d" % f), exist_ok=True)
            for suf in ("", "_m", "_p") if o[4] else ("", "_p"):
                shutil.copyfile(os.path.join(WDIR, "o%d" % f, name + suf + ".png"),
                                os.path.join(SOV, "o%d" % f, "%d%s.png" % (sid, suf)))
            stale = os.path.join(SOV, "o%d" % f, "%d_m.png" % sid)
            if not o[4] and os.path.exists(stale):
                os.remove(stale)
            m["o%d" % f], m["p%d" % f] = list(o), list(p)
        json.dump(m, open(os.path.join(SOV, "meta", "%d.json" % sid), "w"))


def write_soviet_pnml():
    """palettize.write_pnml(); while palettize does not know extra jobs yet, keep ids >= 90000 out of
    soviet.pnml (they would be taken for base sprites) - water_extra.pnml loads them meanwhile."""
    import palettize as P
    P.write_pnml()
    if "extra" in open(P.__file__).read():
        return
    path = os.path.join(SOV, "soviet.pnml")
    lines = [l for l in open(path).read().split("\n") if not re.match(r"(base_graphics|alternative_sprites)\(?\s*sov9\d{4}\b", l)]
    open(path, "w").write("\n".join(lines))


SETS = os.path.join(WDIR, "sets.json")


def main():
    want = set(sys.argv[1:])
    import sgfx_env
    sgfx_env.known(want, BASE_SHORE, ("4061", "sea", "shore", "extra", "riverwater", "rocks", "river", "canal"))
    for sid, k in BASE_SHORE.items():
        if not want or str(sid) in want or "shore" in want:
            write_base(sid, k)
    if not want or "sea" in want or "4061" in want:
        write_base(4061, None)
    sets = json.load(open(SETS)) if os.path.exists(SETS) else {}
    if not want or "shore" in want or "extra" in want:
        sets["shore"] = [write_named("shore%d" % k, make_shore(k)) for k in EXTRA_SHORE]
    if not want or "sea" in want or "riverwater" in want:
        sets.pop("flatwater", None)
        flat = write_named("flatwater", paint_sea())
        sets["riverwater"] = [flat] + [write_named("rapids%d" % k, paint_slopewater(k, True)) for k in (6, 12, 3, 9)]
        sets["canalwater"] = [flat] + [write_named("lockwater%d" % k, paint_slopewater(k, False)) for k in (6, 12, 3, 9)]
    if not want or "rocks" in want:
        sets["rocks"] = write_rocks()
    for style in ("river", "canal"):
        if not want or style in want:
            sets[style] = write_edges(style)
    os.makedirs(WDIR, exist_ok=True)
    json.dump(sets, open(SETS, "w"))
    write_extra_pnml(sets)
    for d in ("png", "z1", "z2", "z4", "meta"):
        os.makedirs(os.path.join(SOV, d), exist_ok=True)
    export_extra(sets)
    if not os.environ.get("WG_OUT"):
        write_soviet_pnml()


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
