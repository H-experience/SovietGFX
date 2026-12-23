"""Kolkhoz fields for terrain_gen.py: field0..field8 = OpenTTD's farmland states.

0 ploughed, 1 harrowed and sown, 2 young shoots, 3 green crop, 4 turning, 5 ripe grain,
6 being harvested (cut strips), 7 stubble, 8 stubble with loose straw and haystacks (стога).
All rows run along world x on every field tile, so neighbouring field tiles make one big field;
the tractor tramlines (two wheel tracks, one pair per tile) do too. Periodic per tile.

The same sprite stands on every field tile, so any variation at the tile's own scale (1..3 cycles
per tile) repeats as a lattice of blotches that the 8bpp palette turns into hard-edged patches
cut at the tile edges (critic L7). Keep the variation at 5+ cycles per tile and weak.
"""
import math
import numpy as np
import terrain_gen as G

PERIOD = G.T / 10.0          # 10 rows per tile
SOIL = G.col("#5a4a3a")
SOIL_LIGHT = G.col("#6e604c")


def _rows():
    X, Y = G.grid()
    wob = 0.05 * G.noise(71, 2.0)                       # rows are not ruler-straight
    ph = 2 * math.pi * (Y / PERIOD + wob)
    ridge = 0.5 + 0.5 * np.cos(ph)                     # 1 on the ridge, 0 in the furrow
    return X, Y, ridge


def _tramlines(Y):
    """Two tyre tracks of the sprayer, 1.8 units apart, in the middle of the tile."""
    d = np.minimum(np.abs(Y - 7.1), np.abs(Y - 8.9))
    return np.clip(1 - d / 0.28, 0, 1)


def _soil(ridge, rough=1.0):
    grit = G.noise(72, 90.0, 200.0)
    clod = G.noise(73, 20.0, 50.0)
    s = G.mix(SOIL * 0.82, SOIL_LIGHT, ridge * 0.8 + 0.12 * clod * rough)
    s = s * (1 + 0.08 * grit + 0.03 * G.noise(74, 6.0, 12.0))[..., None]
    h = 0.12 * ridge * rough + 0.03 * clod * rough + 0.01 * grit
    return s, h


def field(name):
    k = int(name[5:])
    X, Y, ridge = _rows()
    tram = _tramlines(Y)
    wave = 0.6 * G.noise(75, 6.0, 12.0)                   # wind / uneven growth (small scale only)
    fine = G.noise(76, 60.0, 160.0, aniso=2.0, along=(1, 0))
    if k == 0:                                           # fresh ploughed furrows
        a, h = _soil(ridge, 1.6)
        return a * 0.92, h
    if k == 1:                                           # harrowed, first rows of sprouts
        a, h = _soil(ridge, 0.7)
        sprout = (ridge > 0.82) & (G.noise(77, 50.0, 140.0) > 0.4)
        a[sprout] = G.mix(a[sprout], G.col("#6b7a3a"), np.full(sprout.sum(), 0.6))
        return a, h
    if k in (2, 3, 4, 5):
        cover = {2: 0.45, 3: 0.85, 4: 0.92, 5: 0.97}[k]
        green = {2: G.col("#647a34"), 3: G.col("#5a7030"), 4: G.col("#7c7c3c"), 5: G.col("#958a5a")}[k]
        green2 = {2: G.col("#56702c"), 3: G.col("#4e6428"), 4: G.col("#8c843f"), 5: G.col("#a39460")}[k]
        s, sh = _soil(ridge, 0.5)
        plant = np.clip((ridge - (1 - cover)) / max(cover, 1e-3) * 1.6, 0, 1)
        plant = plant * (1 - tram * 0.9)
        c = G.mix(green, green2, 0.5 + 0.35 * wave + 0.25 * fine)
        a = G.mix(s, c, plant)
        h = sh + plant * (0.2 + 0.1 * k / 5) * (1 + 0.15 * fine)
        if k == 5:                                       # ripe heads catching the light
            a = a * (1 + 0.06 * fine)[..., None]
        return a, h
    # harvest: cut stubble in strips the width of a combine (4 units) along x
    straw = G.col("#8e8360")
    stub = G.col("#7e7458")
    s, sh = _soil(ridge, 0.4)
    band = 0.5 + 0.5 * np.cos(2 * math.pi * Y / 8.0)          # soft-edged combine passes
    a = G.mix(stub, straw, 0.4 + 0.18 * band + 0.25 * fine)
    a = G.mix(a, s, 0.25 * (1 - ridge) + 0.2 * tram)
    h = 0.03 * fine + 0.02 * ridge
    if k == 6:                                           # half harvested: the ripe crop still stands
        ripe = np.clip((Y - 8.0) * 4, 0, 1) * np.clip((15.5 - Y) * 4, 0, 1)
        crop = G.mix(G.col("#958a5a"), G.col("#a39460"), 0.5 + 0.3 * wave + 0.25 * fine)
        a = G.mix(a, crop, ripe)
        h = h + ripe * 0.3
    if k == 8:                                           # loose straw and two haystacks
        a, h = _straw_and_stacks(X, Y, a, h, fine)
    return a, h


# haystacks (стог: a tall rounded heap raked down the sides; скирда: a long loaf), placed off any
# grid and well inside the tile so the diamond outline never cuts them: centre x, y, radius,
# height, elongation along x, and a lean of the top
# (two per tile: every field tile shows the same sprite, so a third only made the lattice denser)
# Review M4: OpenTTD draws one sprite per field type on every tile of a field (no per-tile variants a
# base set could use), so any stack stood at the same spot on every tile and a big field showed a
# regular lattice of stacks. No stacks; the straw lies in windrows along the rows instead.
STACKS = ()
HAY, HAY_OLD, HAY_DARK = G.col("#958658"), G.col("#7a7160"), G.col("#5e5444")


def _straw_and_stacks(X, Y, a, h, fine):
    # loose straw left by the baler-less harvest: short irregular wisps, not rows
    wisp = G.noise(79, 20.0, 50.0, aniso=4.0, along=(1, 0))
    loose = G.sstep(1.2, 2.2, wisp) * G._interior(X, Y, 1.0)
    a = G.mix(a, G.col("#a09468"), loose * 0.7)
    h = h + 0.05 * loose
    # windrows: raked straw lines along x, 4 per tile, broken up (continuous across tiles)
    row = np.clip(1 - np.abs(((Y + 1.0) % 4.0) - 2.0) / 0.7, 0, 1)
    brk = G.sstep(-0.3, 0.8, G.noise(81, 6.0, 14.0, aniso=3.0, along=(1, 0)))
    wr = row * brk
    a = G.mix(a, G.col("#a29567"), wr * 0.75)
    h = h + 0.12 * wr
    tall = np.zeros_like(h)
    for cx, cy, r, ht, el, lean in STACKS:
        dx, dy = (X - cx) / el, (Y - cy) * 1.05
        d = np.hypot(dx, dy) / r
        inside = d < 1
        prof = np.sqrt(np.clip(1 - d * d, 0, 1)) * (1 - 0.3 * d)     # dome, a little pointed
        # the top leans and settles; a darker trampled ring of spilt hay round the foot
        ring = np.clip(1 - np.abs(d - 1.15) / 0.25, 0, 1)
        a = G.mix(a, HAY_DARK, ring * 0.5)
        ang = np.arctan2(dy, dx)
        rake = 0.5 + 0.5 * np.sin(ang * 23 + 3 * G.noise(80, 10.0, 25.0))   # raked streaks down the sides
        hh = ht * prof * (1 + 0.04 * rake) + lean * dx * prof
        c = G.mix(HAY, HAY_OLD, np.clip(0.35 + 0.5 * prof + 0.25 * fine, 0, 1))    # rain greys the top
        c = G.mix(c, HAY_DARK, (1 - prof) ** 4 * 0.6 + 0.18 * rake)                  # damp foot, streaks
        a = np.where(inside[..., None], c, a)
        tall = np.maximum(tall, np.where(inside, hh, 0))
    h = np.maximum(h, tall)
    return a, h
