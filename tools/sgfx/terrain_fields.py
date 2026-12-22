"""Kolkhoz fields for terrain_gen.py: field0..field8 = OpenTTD's farmland states.

0 ploughed, 1 harrowed and sown, 2 young shoots, 3 green crop, 4 turning, 5 ripe grain,
6 being harvested (cut strips), 7 stubble, 8 stubble with straw windrows and ricks.
All rows run along world x on every field tile, so neighbouring field tiles make one big field;
the tractor tramlines (two wheel tracks, one pair per tile) do too. Periodic per tile.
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
    s = s * (1 + 0.08 * grit + 0.06 * G.noise(74, 3.0))[..., None]
    h = 0.12 * ridge * rough + 0.03 * clod * rough + 0.01 * grit
    return s, h


def field(name):
    k = int(name[5:])
    X, Y, ridge = _rows()
    tram = _tramlines(Y)
    wave = G.noise(75, 3.0, 7.0)                          # wind / uneven growth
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
    band = (np.floor(Y / 4.0) % 2)
    a = G.mix(stub, straw, 0.35 + 0.3 * band + 0.25 * fine)
    a = G.mix(a, s, 0.25 * (1 - ridge) + 0.2 * tram)
    h = 0.03 * fine + 0.02 * ridge
    if k == 6:                                           # half harvested: the ripe crop still stands
        ripe = np.clip((Y - 8.0) * 4, 0, 1) * np.clip((15.5 - Y) * 4, 0, 1)
        crop = G.mix(G.col("#958a5a"), G.col("#a39460"), 0.5 + 0.3 * wave + 0.25 * fine)
        a = G.mix(a, crop, ripe)
        h = h + ripe * 0.3
    if k == 8:                                           # straw windrows and a few ricks
        row = np.clip(1 - np.abs(((Y + 2.0) % 4.0) - 2.0) / 0.45, 0, 1) * G._interior(X, Y, 1.0)
        row = row * (0.75 + 0.25 * G.noise(78, 4.0, 10.0))
        a = G.mix(a, G.col("#a09468"), row * 0.9)
        h = h + 0.25 * row
        for cx, cy in ((4.5, 5.0), (10.5, 11.0), (11.5, 4.0)):
            d = np.hypot(X - cx, (Y - cy) * 1.15)
            m = np.clip(1 - (d / 1.3) ** 2, 0, 1)
            rick = m > 0
            a[rick] = G.mix(G.col("#a39264"), G.col("#8a7b55"), np.clip(0.5 + 0.4 * fine, 0, 1))[rick]
            h = np.where(rick, np.maximum(h, 1.4 * m ** 0.5), h)
    return a, h
