#!/usr/bin/env python3
"""mono_check.py [RENDERDIR=qa/r] [COMPDIR=qa/rc] [--blk=4|2|1] [--sheet=OUT.png] - every flat junction
combination of the monorail and the maglev, stacked from the composites (mono_post.py) as
rail_cmd.cpp DrawTrackBits() draws them. Per combination:
  covered  pixels of a present piece's beam top that something drawn later hides (must be 0)
  cut      pixels of a present piece's running lanes that another piece's top paints over, so that the lane
           stops in the middle of the junction (must be 0)
  phantom  pixels of the junction ground sprite that are not the plain ground (anything a shared ground
           holds of a piece shows where that piece isn't built) and that no overlay covers (must be 0)
  open     pixels cut out of a present piece's flank (its notch under the tops of earlier pieces) where
           no earlier piece is present: the ground shows through there (a hair line at the joints)
  shade    the same for the shadows on the ground
--sheet writes a contact sheet of all combinations (1x-sized crops of the 4x canvases, 2x enlarged).
"""
import os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import infra_post as P
import mono_post as M
import track_sheet as T

BIT = {"x": T.X, "y": T.Y, "upper": T.UPPER, "lower": T.LOWER, "left": T.LEFT, "right": T.RIGHT}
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
    plain = P.ground_layer(3981).convert("RGB")
    v_all = "--all" in sys.argv
    crops = []
    total = 0
    for rt, off in OFF.items():
        tops = {}
        for p in M.PIECES:
            t = M.joined_top(rdir, rt, p).copy()
            t.putalpha(ImageChops.multiply(t.getchannel("A"), tile))
            tops[p] = t
        comp = {}
        bad = phant = opened = shade = cuts = 0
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
            lanes = Image.new("L", F.size, 0)
            for p in present:
                a = ImageChops.multiply(L[rt, p][4].getchannel("A").point(lambda v: 255 if v > 250 else 0), core)
                lanes = ImageChops.lighter(lanes, a)
            want = Image.new("RGBA", F.size)
            for p in present:
                want.alpha_composite(L[rt, p][4])
            # gone: closer to bare concrete than to the lane, by more than the fading (mono_post.LANE) explains
            conc = Image.new("RGBA", F.size)
            for p in present:
                conc.alpha_composite(L[rt, p][3])
            f_, w_, c_ = (np.asarray(im.convert("L")).astype(int) for im in (F, want, conc))
            gone = Image.fromarray(((f_ - w_ > 0.65 * (c_ - w_) + 8) * 255).astype(np.uint8))
            cut = count(ImageChops.multiply(gone, lanes))
            cover = Image.new("L", F.size, 0)
            for sid, _ in spr[1:]:
                cover = ImageChops.lighter(cover, comp[sid + off].getchannel("A").point(lambda v: 255 if v > 128 else 0))
            free = ImageChops.multiply(ImageChops.invert(cover), tile)
            ph = ImageChops.difference(comp[spr[0][0] + off].convert("RGB"), plain).convert("L").point(lambda v: 255 if v > 4 else 0)
            ph = ImageChops.multiply(ph, free)
            hole = Image.new("L", F.size, 0)
            shad = Image.new("L", F.size, 0)
            for p in present:
                hole = ImageChops.lighter(hole, ImageChops.multiply(L[rt, p][0].getchannel("A"), M.notch(rdir, rt, p, blk)))
                shad = ImageChops.lighter(shad, ImageChops.multiply(L[rt, p][2].getchannel("A"), M.full_notch(rdir, rt, p, blk)))
            half = lambda m: ImageChops.multiply(m.point(lambda v: 255 if v > 128 else 0), free)
            hole = half(hole)
            shad = ImageChops.multiply(half(shad), ImageChops.invert(hole))
            c, f, o, s = count(diff), count(ph), count(hole), count(shad)
            bad += c
            cuts += cut
            phant += f
            opened += o
            shade += s
            if v_all or c or cut or f or o or s:
                print("%-6s %-16s covered %5d  cut %5d  phantom %5d  open %5d  shade %5d" % (rt, name, c, cut, f, o, s))
        print("%s: covered top pixels %d, cut lane pixels %d, phantom pixels %d, open flank pixels %d, shadow gaps %d" % (rt, bad, cuts, phant, opened, shade))
        total += bad + cuts
    print("total covered and cut pixels:", total)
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
    import sgfx_env; sgfx_env.help(__doc__)
    main()
