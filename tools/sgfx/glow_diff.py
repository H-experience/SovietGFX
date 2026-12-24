#!/usr/bin/env python3
"""glow_diff.py FILM.mkv OUT [X Y W H] - what changes in a film of glow_film.sh: numbers, a map and a GIF.

Prints how many pixels change within the film (in the part X Y W H, default all of it) and in how many groups they lie.
Writes OUT.gif (that part, enlarged so that it is easy to see, 1 of 2 pictures), OUT_still.png (the first picture) and
OUT_map.png (the changing pixels white on the dimmed picture: only lamps, flames, water and things that drive may be white).
"""
import subprocess, sys
import numpy as np
from PIL import Image

import glow


def frames(film):
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                           film], capture_output=True, text=True, check=True).stdout.strip().split(",")
    w, h = int(size[0]), int(size[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(raw.stdout, np.uint8).reshape(-1, h, w, 3)


def main():
    film, out = sys.argv[1:3]
    f = frames(film)
    x, y, w, h = [int(v) for v in sys.argv[3:7]] if len(sys.argv) > 6 else (0, 0, f.shape[2], f.shape[1])
    f = f[:, y:y + h, x:x + w]
    move = (f != f[:1]).any(-1).any(0)
    _, n = glow.labels(move)
    print("%s: %d pictures, %d pixels change, in %d groups" % (film, len(f), move.sum(), n))
    m = f[0] // 3
    m[move] = 255
    k = max(1, min(6, 720 // w))
    big = lambda a: Image.fromarray(a).resize((w * k, h * k), Image.NEAREST)
    big(m).save(out + "_map.png")
    big(f[0]).save(out + "_still.png")
    p = [big(a) for a in f[::2]]
    pal = p[0].quantize(255, dither=Image.Dither.NONE) if len(p) == 1 else Image.fromarray(
        np.concatenate([np.asarray(q) for q in p[::4]])).quantize(255, dither=Image.Dither.NONE)
    p = [q.quantize(palette=pal, dither=Image.Dither.NONE) for q in p]
    p[0].save(out + ".gif", save_all=True, append_images=p[1:], duration=54, loop=0, optimize=False)


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    main()
