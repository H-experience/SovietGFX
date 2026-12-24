#!/usr/bin/env python3
"""depth_compare.py A.png B.png [BLOCK] - how alike two in-game shots of the same view are in colour
(8bpp against 32bpp blitter). Per BLOCK x BLOCK px region (default 50): mean OKLab of the region
(averaged in linear light, which is what the eye does with a dither pattern), then
  |dL|, |dChroma|, hue difference (weighted by chroma), and the colourfulness (Hasler-Suesstrunk) of each shot.
"""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import lin, oklab_lin  # noqa: E402

Image.MAX_IMAGE_PIXELS = None


def colourfulness(a):
    r, g, b = a[..., 0].astype(float), a[..., 1].astype(float), a[..., 2].astype(float)
    rg, yb = r - g, 0.5 * (r + g) - b
    return np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())


def regions(a, n):
    h, w = a.shape[0] // n * n, a.shape[1] // n * n
    l = lin(a[:h, :w, :3]).reshape(h // n, n, w // n, n, 3).mean((1, 3))
    return oklab_lin(l)


def compare(fa, fb, n=50):
    a = np.asarray(Image.open(fa).convert("RGB"))
    b = np.asarray(Image.open(fb).convert("RGB"))
    h, w = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1])
    a, b = a[:h, :w], b[:h, :w]
    A, B = regions(a, n), regions(b, n)
    ca, cb = np.hypot(A[..., 1], A[..., 2]), np.hypot(B[..., 1], B[..., 2])
    dh = np.abs(np.angle(np.exp(1j * (np.arctan2(A[..., 2], A[..., 1]) - np.arctan2(B[..., 2], B[..., 1])))))
    wgt = np.minimum(ca, cb)
    return dict(dL=float(np.abs(A[..., 0] - B[..., 0]).mean()), dC=float(np.abs(ca - cb).mean()),
                C_a=float(ca.mean()), C_b=float(cb.mean()),
                hue_deg=float(np.degrees((dh * wgt).sum() / max(wgt.sum(), 1e-9))),
                colourful_a=float(colourfulness(a)), colourful_b=float(colourfulness(b)))


if __name__ == "__main__":
    import sgfx_env; sgfx_env.help(__doc__)
    r = compare(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 50)
    print("  ".join("%s %.4f" % kv if isinstance(kv[1], float) and abs(kv[1]) < 1 else "%s %.1f" % kv for kv in r.items()))
