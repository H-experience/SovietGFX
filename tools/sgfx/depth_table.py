#!/usr/bin/env python3
"""depth_table.py [--raw] - 8bpp against 32bpp, per sprite group and climate, from the sprite files.

For every sprite: the 8bpp sprite as the build makes it (finish.py; --raw: the committed png/ file) and its
z1 32bpp sprite, over the same opaque pixels. Per group: mean pixel chroma (CIELab, like palettize.lab) of
8bpp and 32bpp, and the hue difference of the mean colours (degrees, chroma-weighted). Groups: houses,
industry, vehicles, terrain (ground + trees), x temperate / sub-arctic / sub-tropic."""
import os, sys, glob
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finish as F, jobs  # noqa: E402

PAL = F.PAL


def cielab(rgb):
    l = F.lin(rgb)
    x = (l @ np.array([0.4124, 0.3576, 0.1805])) / 0.9505
    y = l @ np.array([0.2126, 0.7152, 0.0722])
    z = (l @ np.array([0.0193, 0.1192, 0.9505])) / 1.089
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(x), f(y), f(z)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


GROUPS = {"houses": {"bld", "cityblock", "town", "monuments", "climate_town", "climate_south"},
          "industry": {"industry", "climate_industry", "industry_objects", "hq", "industry_airport"},
          "vehicles": {"veh", "rail", "ships", "planes", "climate_veh", "climate_rail"},
          "terrain": {"terrain_ground", "climate_ground", "terrain_trees", "climate_trees"}}


def climate(sid, model):
    if sid >= 200000 or 4569 <= sid <= 4625:
        return "tropic"
    if sid >= 100000 or 4418 <= sid <= 4568 and model.startswith("climate"):
        return "arctic"
    return "temperate"


def main():
    raw = "--raw" in sys.argv
    acc = {}
    for j in jobs.JOBS:
        g = next((k for k, v in GROUPS.items() if j["model"] in v or j["model"].split("_")[0] in {"veh"} and k == "vehicles"), None)
        if not g:
            continue
        sid = str(j["id"])
        m = F.meta(sid)
        if not m or "z1" not in m:
            continue
        im = Image.open(os.path.join(F.SOV, "png", sid + ".png"))
        if im.mode != "P":
            continue
        q = np.asarray(im if raw else F.requant8(sid, im))
        w, h, xo, yo = m["base"][:4]
        zw, zh, zx, zy = m["z1"][:4]
        z1 = Image.open(os.path.join(F.SOV, "z1", sid + ".png"))
        z = np.asarray((z1 if raw else F.cc_fringe(sid, 1, z1)).convert("RGBA"))
        ys, xs = np.nonzero((q != 0) & ~F.KEEP[q])
        sx, sy = xs + xo - zx, ys + yo - zy
        ok = (sx >= 0) & (sy >= 0) & (sx < zw) & (sy < zh)
        ys, xs, sx, sy = ys[ok], xs[ok], sx[ok], sy[ok]
        zz = z[sy, sx]
        ok = zz[:, 3] > 0
        if m["z1"][4]:
            mk = np.asarray(Image.open(os.path.join(F.SOV, "z1", sid + "_m.png")))
            ok &= mk[sy, sx] == 0
        if ok.sum() < 10:
            continue
        a8, a32 = PAL[q[ys[ok], xs[ok]]], zz[ok, :3].astype(float)
        e = acc.setdefault((g, climate(j["id"], j["model"])), [[], [], [], [], 0, []])
        l8, l32 = cielab(a8), cielab(a32)
        e[0].append(np.hypot(l8[:, 1], l8[:, 2]).sum()); e[1].append(np.hypot(l32[:, 1], l32[:, 2]).sum())
        e[2].append(F.lin(a8).sum(0)); e[3].append(F.lin(a32).sum(0)); e[4] += len(a8); e[5].append(len(a8))
    print("%-9s %-10s %5s | pixel chroma: %5s %5s %5s | chroma of the mean colour: %5s %5s %5s | %s"
          % ("group", "climate", "n", "8bpp", "32bpp", "ratio", "8bpp", "32bpp", "ratio", "dhue deg"))
    for (g, c), (c8, c32, s8, s32, n, cnt) in sorted(acc.items()):
        # hue of the mean colour per sprite, chroma weighted
        L8 = F.oklab_lin(np.array(s8) / np.array(cnt)[:, None]); L32 = F.oklab_lin(np.array(s32) / np.array(cnt)[:, None])
        wgt = np.hypot(L32[:, 1], L32[:, 2])
        dh = np.angle(np.exp(1j * (np.arctan2(L8[:, 2], L8[:, 1]) - np.arctan2(L32[:, 2], L32[:, 1]))))
        C8, C32 = sum(c8) / n, sum(c32) / n
        M8 = (np.hypot(L8[:, 1], L8[:, 2]) * 100).mean()
        M32 = (np.hypot(L32[:, 1], L32[:, 2]) * 100).mean()
        print("%-9s %-10s %5d |               %5.1f %5.1f %5.2f |                            %5.2f %5.2f %5.2f | %+.1f"
              % (g, c, len(c8), C8, C32, C8 / C32, M8, M32, M8 / M32, np.degrees((dh * wgt).sum() / wgt.sum())))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
