"""Kolkhoz fields for terrain_gen.py: field0..field8 = OpenTTD's farmland states.

0 ploughed (dark, turned clods), 1 harrowed and sown (pale, fine, thin rows of sprouts), 2 young shoots (rows with soil between
them), 3 green crop (closed), 4 turning, 5 ripe grain, 6 being harvested (standing strips, cut swaths), 7 stubble,
8 stubble with the straw raked up in windrows (валки). No haystacks: one stood on every tile at the same spot, and however it was
  placed and toned down, a large field turned into a grid of dots at 1x (1.1, and tried again for 1.5). Rows run on, so they don't.

The game draws one picture per state on every tile of a field, so 36 copies lie side by side:
* rows run along world x on every tile, and so do the edges of the machines' passes: what runs on across the tiles is one big field;
* no even corduroy. Up to 1.4 ten equal stripes per tile, plant and bare soil, stood on six of the nine states and read as printed
  cloth. Grain is sown so close that no soil shows once it has grown: from state 3 on the crop is closed, and what divides it are the
  passes of the seed drill (PASSES: uneven widths and tones) and the wheel tracks;
* across the rows everything varies slowly; along them only what is shorter than a fifth of a tile, and weakly. A spot of the tile's
  own scale (1..3 waves per tile) stands in every tile and makes a lattice.
The states differ in their mean colour first and in their texture second, so that they are told apart at 1x.
"""
import math
import numpy as np
import terrain_gen as G

ROWS = 10                    # rows of young plants per tile (16 m); at 1x one row is about a pixel and a half
SOIL = G.col("#5a4a3a")
SOIL_LIGHT = G.col("#75664f")
SOIL_WET = G.col("#43352a")


def _wander(amp=0.12):
    """Rows and passes are driven by hand: they bend a little, the same way all over the tile."""
    return amp * G.noise(71, 3.0) + 0.4 * amp * G.noise(70, 9.0, 4.0)


def _rows(n, amp=0.12):
    """1 on the row, 0 between two rows; n rows per tile."""
    X, Y = G.grid()
    return 0.5 + 0.5 * np.cos(2 * math.pi * n * (Y + _wander(amp)) / G.T)


PASSES = ((0.0, 0.3), (3.7, -0.7), (7.9, 0.8), (11.6, -0.3))        # where a pass begins (m), and its tone


def _passes():
    """(tone -1..1 of the machine's pass, 0..1 on the seam between two passes)."""
    X, Y = G.grid()
    ys = (np.arange(G.N) + 0.5) * G.T / G.N
    line = np.array([t for y0, t in PASSES])[np.searchsorted([y0 for y0, t in PASSES], ys, "right") - 1]
    k = np.fft.rfftfreq(G.N, G.T / G.N)
    line = np.fft.irfft(np.fft.rfft(line) * np.exp(-(k * 1.3) ** 2), G.N)                 # soft steps, over the tile's edge too
    y = (Y + 1.5 * _wander()) % G.T
    d = np.min([np.minimum(np.abs(y - y0), G.T - np.abs(y - y0)) for y0, t in PASSES], 0)
    broken = G.sstep(-1.3, 0.3, G.noise(82, 5.0, 14.0, aniso=2.5, along=(1, 0)))
    return line[(y / G.T * G.N).astype(int) % G.N], np.clip(1 - d / 0.28, 0, 1) * broken


def _wheels(at=9.7, gauge=1.7, w=0.24):
    """Two wheel tracks of the tractor, once per tile."""
    X, Y = G.grid()
    y = Y + 1.5 * _wander()
    d = np.minimum(np.abs(y - at + gauge / 2), np.abs(y - at - gauge / 2))
    return np.clip(1 - d / w, 0, 1)


def _soil(light=0.4, clods=1.0):
    """Tilled earth: crumbs and clods of all sizes, no rows yet."""
    grit, crumb, clod = G.noise(72, 200.0, 90.0), G.noise(73, 70.0, 28.0), G.noise(74, 30.0, 11.0, aniso=1.6, along=(1, 0))
    a = G.mix(SOIL_WET, SOIL_LIGHT, np.clip(light + clods * (0.10 * crumb + 0.09 * clod) + 0.05 * grit, 0, 1))
    return a, 0.05 * clods * clod + 0.035 * clods * crumb + 0.008 * grit


def _crop(cols, seed, row=0.05, ear=0.10):
    """A closed stand of grain: heads and leaves seen from above, combed along the rows. cols: dark, middle, light."""
    tone, seam = _passes()
    ears = G.noise(seed, 170.0, 60.0, aniso=1.6, along=(1, 0.25))
    tuft = G.noise(seed + 1, 46.0, 17.0, aniso=1.7, along=(1, 0.15))
    wind = G.noise(seed + 2, 15.0, 6.0, aniso=1.5, along=(1, 0.5))
    rows = _rows(2 * ROWS) - 0.5
    t = 0.5 + 0.13 * tone + ear * ears + 0.10 * tuft + 0.07 * wind + row * rows - 0.38 * seam
    a = np.where((t < 0.5)[..., None], G.mix(cols[0], cols[1], 2 * t), G.mix(cols[1], cols[2], 2 * t - 1))
    return a, 0.24 + 0.022 * ears + 0.03 * tuft - 0.10 * seam


def _stubble(light=0.0):
    """Cut straw in rows, earth between them, the combine's wheel tracks."""
    tone, seam = _passes()
    fine, straw = G.noise(76, 190.0, 70.0, aniso=2.2, along=(1, 0)), G.noise(77, 50.0, 18.0, aniso=2.6, along=(1, 0.1))
    rows = _rows(2 * ROWS)
    t = np.clip(0.52 + light + 0.10 * tone + 0.13 * fine + 0.11 * straw + 0.12 * (rows - 0.5), 0, 1)
    a = G.mix(G.col("#6f6148"), G.col("#a3956c"), t)
    a = G.mix(a, G.col("#64553f"), 0.55 * _wheels() + 0.25 * seam)
    return a, 0.05 * rows + 0.02 * fine + 0.02 * straw - 0.05 * _wheels()


GREEN = tuple(map(G.col, ("#424f2b", "#566537", "#6b7843")))
TURN = tuple(map(G.col, ("#66613a", "#827942", "#9a9058")))
RIPE = tuple(map(G.col, ("#80703f", "#a08f56", "#b8a76c")))


def field(name):
    k = int(name[5:])
    X, Y = G.grid()
    if k == 0:                                           # the plough turns slices over: uneven ridges, clods, a deep last furrow
        tone, seam = _passes()
        ridge = _rows(ROWS, 0.2) * (0.75 + 0.25 * G.noise(78, 12.0, 5.0, aniso=1.5, along=(1, 0)))
        s, h = _soil(0.12, 1.4)
        s = G.mix(s, SOIL_LIGHT * 0.9, np.clip(0.62 * ridge + 0.05 * tone, 0, 1))
        return G.mix(s, SOIL_WET * 0.85, 0.5 * seam), h + 0.20 * ridge - 0.05 * seam
    if k == 1:                                           # harrowed flat, drilled; the first sprouts stand in thin broken rows
        tone, seam = _passes()
        s, h = _soil(0.66, 0.7)
        s = s * (1 + 0.05 * tone)[..., None]
        s = G.mix(s, SOIL, 0.35 * seam + 0.35 * _wheels())
        up = G.sstep(0.60, 0.92, _rows(ROWS)) * G.sstep(-0.7, 0.5, G.noise(79, 110.0, 40.0, aniso=1.5, along=(1, 0)))
        return G.mix(s, G.col("#6c8a3a"), 0.75 * up), h + 0.04 * up - 0.03 * _wheels()
    if k == 2:                                           # rows of young plants, ragged, with the soil still showing
        tone, seam = _passes()
        s, sh = _soil(0.42, 0.7)
        rag = G.noise(83, 90.0, 26.0, aniso=1.4, along=(1, 0))
        p = G.sstep(0.12, 0.52, _rows(ROWS) + 0.16 * rag + 0.05 * tone - 0.5 * seam)
        c = G.mix(G.col("#55722a"), G.col("#7d9444"), np.clip(0.5 + 0.22 * rag + 0.10 * tone + 0.1 * G.noise(84, 170.0, 80.0), 0, 1))
        return G.mix(s, c, 0.92 * p), sh + 0.13 * p * (1 + 0.2 * rag)
    if k == 3:
        return _crop(GREEN, 301, row=0.16)
    if k == 4:
        return _crop(TURN, 311, row=0.10)
    if k == 5:
        return _crop(RIPE, 321, row=0.06, ear=0.13)
    if k == 6:                                           # two passes cut, two standing; the cut straw lies in swaths
        a, h = _stubble(0.05)
        a, h = _swath(Y, 2.0, a, h)
        a, h = _swath(Y, 5.9, a, h)
        c, ch = _crop(RIPE, 321, row=0.06, ear=0.13)
        e = Y + 1.5 * _wander() + 0.10 * G.noise(85, 60.0, 20.0)
        up = G.sstep(8.05, 8.3, e) * G.sstep(15.85, 15.6, e)
        return G.mix(a, c, up), h * (1 - up) + (ch + 0.25) * up
    a, h = _stubble()
    if k == 8:
        for at in (3.1, 8.6, 13.4):                      # raked up: thick rows, more of them than while cutting, and nothing left standing
            a, h = _swath(Y, at, a, h, 1.0, 0.72)
    return a, h


def _swath(Y, at, a, h, amt=0.8, half=0.55):
    """A line of loose straw, as the header lays it down or the rake turns it up."""
    st = G.noise(80, 120.0, 40.0, aniso=1.5, along=(1, 0.6))
    d = np.abs(Y + 1.5 * _wander() - at) / half + 0.22 * G.noise(81, 24.0, 8.0) + 0.14 * st
    w = G.sstep(1.35, 0.6, d)
    under = G.sstep(2.0, 1.2, d) * (1 - w)                                          # it lies in its own shade
    c = G.mix(G.col("#85744a"), G.col("#c0b07c"), np.clip(0.55 + 0.25 * st - 0.25 * np.clip(d, 0, 1), 0, 1))
    return G.mix(a * (1 - 0.22 * amt * under)[..., None], c, amt * w), h + 0.3 * amt * half * w * (1 + 0.2 * st)
