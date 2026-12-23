#!/usr/bin/env python3
"""mono_check.py [RENDERDIR=qa/r] [COMPDIR=qa/rc] [--blk=4|2|1] [--sheet=OUT.png] - every flat junction
combination of the monorail and the maglev, stacked from the composites (mono_post.py) as
rail_cmd.cpp DrawTrackBits() draws them. Per combination:
  covered  pixels of a present piece's beam top that something drawn later hides (must be 0)
  phantom  cut-out body bits of absent pieces in the junction ground that stay visible
--sheet writes a contact sheet of all combinations (1x-sized crops of the 4x canvases, 2x enlarged).
"""
import os, sys
from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import infra_post as P
import mono_post as M
import track_sheet as T

BIT = {"x": T.X, "y": T.Y, "upper": T.UPPER, "lower": T.LOWER, "left": T.LEFT, "right": T.RIGHT}
GROUND_PIECES = {0: ("y", "lower", "left"), 1: ("y", "upper", "right"), 2: ("x", "lower", "right"),
                 3: ("x", "upper", "left"), 4: M.PIECES}
OFF = {"mono": 82, "maglev": 164}


def count(mask):
    return mask.point(lambda v: 1 if v else 0).histogram()[1]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rdir = args[0] if args else "qa/r"
    cdir = args[1] if len(args) > 1 else "qa/rc"
    blk = int(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--blk=")), P.SS))
    sheet_out = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--sheet=")), None)
    suffix = "" if blk == P.SS else "@%d" % blk
    L = M.layers(rdir)
    tile = P.ground_layer(3981).getchannel("A")
    crops = []
    total = 0
    for rt, off in OFF.items():
        tops = {}
        for p in M.PIECES:
            t = L[rt, p][1].copy()
            t.putalpha(ImageChops.multiply(t.getchannel("A"), tile))
            tops[p] = t
        comp = {}
        bad = phant = 0
        for bits in range(1, 64):
            spr = T.sprites_for(bits)
            name = "+".join(T.NAMES[b] for b in (T.X, T.Y, T.UPPER, T.LOWER, T.LEFT, T.RIGHT) if bits & b)
            F = None
            for sid, _ in spr:
                sid += off
                if sid not in comp:
                    f = os.path.join(cdir, "%d%s.png" % (sid, suffix if len(spr) > 1 else ""))
                    comp[sid] = Image.open(f).convert("RGBA")
                if F is None:
                    F = comp[sid].copy()
                else:
                    F.alpha_composite(comp[sid])
            if sheet_out:
                crops.append(("%s %s" % (rt[:2], name), F.crop((160, 560, 480, 800))))
            if len(spr) == 1:
                continue
            present = [p for p in M.PIECES if bits & BIT[p]]
            G = F.copy()
            core = Image.new("L", F.size, 0)
            for p in present:
                G.alpha_composite(tops[p])
                core = ImageChops.lighter(core, tops[p].getchannel("A").point(lambda v: 255 if v > 250 else 0))
            diff = ImageChops.difference(F.convert("RGB"), G.convert("RGB")).convert("L").point(lambda v: 255 if v > 6 else 0)
            diff = ImageChops.multiply(diff, core)
            gid = spr[0][0] - 1018
            absent = [p for p in GROUND_PIECES[gid] if p not in present]
            ph = Image.new("L", F.size, 0)
            for p in absent:
                ph = ImageChops.lighter(ph, ImageChops.multiply(L[rt, p][0].getchannel("A"), M.notch(rdir, rt, p, blk)))
            cover = Image.new("L", F.size, 0)
            for sid, _ in spr[1:]:
                cover = ImageChops.lighter(cover, comp[sid + off].getchannel("A").point(lambda v: 255 if v > 128 else 0))
            ph = ImageChops.multiply(ph.point(lambda v: 255 if v > 128 else 0), ImageChops.invert(cover))
            ph = ImageChops.multiply(ph, tile)
            c, f = count(diff), count(ph)
            bad += c
            phant += f
            if c or f:
                print("%-6s %-16s covered %5d  phantom %5d" % (rt, name, c, f))
        print("%s: covered top pixels %d, phantom pixels %d" % (rt, bad, phant))
        total += bad
    print("total covered top pixels:", total)
    if sheet_out:
        cols = 9
        w, h = crops[0][1].size
        sheet = Image.new("RGBA", (w * cols, (h + 14) * ((len(crops) + cols - 1) // cols)), (70, 90, 70, 255))
        d = ImageDraw.Draw(sheet)
        for i, (n, im) in enumerate(crops):
            x, y = (i % cols) * w, (i // cols) * (h + 14)
            sheet.alpha_composite(im, (x, y + 14))
            d.text((x + 4, y + 2), n, fill=(255, 255, 255, 255))
        sheet.save(sheet_out)


if __name__ == "__main__":
    main()
