#!/usr/bin/env python3
"""track_check.py [RENDERDIR=qa/r] [COMPDIR=qa/rc] [--blk=4|2|1] [--debug=OUT.png] - check every flat junction combination at 4x.

Stacks the composited junction sprites (COMPDIR/<id>.png, full render canvases from infra_post.py)
as rail_cmd.cpp DrawTrackBits() does and reports per combination:
  covered   rail pixels of a present piece that something drawn later hides (must be 0)
  phantom   pixels of sleeper bits in the junction ground that belong to absent pieces and stay
            visible (stray specks; keep them few)
"""
import os, sys
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import infra_post as P
import track_sheet as T

BIT = {"x": T.X, "y": T.Y, "upper": T.UPPER, "lower": T.LOWER, "left": T.LEFT, "right": T.RIGHT}
IDS = {1005: "x", 1006: "y", 1007: "upper", 1008: "lower", 1009: "right", 1010: "left"}
GROUND_PIECES = {1018: ("y", "lower", "left"), 1019: ("y", "upper", "right"), 1020: ("x", "lower", "right"),
                 1021: ("x", "upper", "left"), 1022: P.PIECES}


def count(mask):
    return mask.point(lambda v: 1 if v else 0).histogram()[1]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rdir = args[0] if args else "qa/r"
    cdir = args[1] if len(args) > 1 else "qa/rc"
    L = P.layers(rdir)
    tile = P.ground_layer(3981).getchannel("A")
    rails = {}
    for p in P.PIECES:
        r = L[p][1].copy()
        r.putalpha(ImageChops.multiply(r.getchannel("A"), tile))
        rails[p] = r
    comp = {}
    bad = 0
    blk = int(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--blk=")), P.SS))
    suffix = "" if blk == P.SS else "@%d" % blk
    dbg_out = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--debug=")), None)
    dbg = [] if dbg_out else None
    for bits in range(1, 64):
        spr = T.sprites_for(bits)
        if len(spr) == 1:
            continue
        name = "+".join(T.NAMES[b] for b in (T.X, T.Y, T.UPPER, T.LOWER, T.LEFT, T.RIGHT) if bits & b)
        F = None
        for sid, _ in spr:
            if sid not in comp:
                comp[sid] = Image.open(os.path.join(cdir, "%d%s.png" % (sid, suffix))).convert("RGBA")
            if F is None:
                F = comp[sid].copy()
            else:
                F.alpha_composite(comp[sid])
        present = [p for p in P.PIECES if bits & BIT[p]]
        # rails covered: redraw every present piece's rails over the result and compare
        G = F.copy()
        for p in present:
            G.alpha_composite(rails[p])
        core = Image.new("L", F.size, 0)           # fully opaque rail pixels (edges blend twice)
        for p in present:
            core = ImageChops.lighter(core, rails[p].getchannel("A").point(lambda v: 255 if v > 250 else 0))
        diff = ImageChops.difference(F.convert("RGB"), G.convert("RGB")).convert("L").point(lambda v: 255 if v > 6 else 0)
        diff = ImageChops.multiply(diff, core)
        # phantom specks: ground cut-outs of absent pieces not hidden by the overlays
        gid = spr[0][0]
        absent = [p for p in GROUND_PIECES[gid] if p not in present]
        ph = Image.new("L", F.size, 0)
        for p in absent:
            ph = ImageChops.lighter(ph, ImageChops.multiply(L[p][0].getchannel("A"), P.core_mask(rdir, p, GROUND_PIECES[gid], blk)))
        cover = Image.new("L", F.size, 0)
        for sid, _ in spr[1:]:
            cover = ImageChops.lighter(cover, comp[sid].getchannel("A").point(lambda v: 255 if v > 128 else 0))
        ph = ImageChops.multiply(ph.point(lambda v: 255 if v > 128 else 0), ImageChops.invert(cover))
        c, f = count(diff), count(ph)
        if dbg is not None and (c or f):
            im = F.copy()
            red = Image.new("RGBA", F.size, (255, 0, 0, 255))
            im.paste(red, (0, 0), ph)
            im.paste(Image.new("RGBA", F.size, (0, 255, 255, 255)), (0, 0), diff)
            dbg.append((name, im.crop((180, 620, 460, 780))))
        bad += c
        print("%-16s ground %d  covered %5d  phantom %5d" % (name, gid, c, f))
    print("total covered rail pixels:", bad)
    if dbg:
        cols = 6
        sheet = Image.new("RGBA", (280 * cols, 160 * ((len(dbg) + cols - 1) // cols)), (40, 44, 48, 255))
        from PIL import ImageDraw
        d = ImageDraw.Draw(sheet)
        for i, (n, im) in enumerate(dbg):
            sheet.alpha_composite(im, ((i % cols) * 280, (i // cols) * 160))
            d.text(((i % cols) * 280 + 4, (i // cols) * 160 + 4), n, fill=(255, 255, 255, 255))
        sheet.save(dbg_out)
        print(dbg_out)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
