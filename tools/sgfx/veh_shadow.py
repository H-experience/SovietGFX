"""Contact shadow of a road vehicle (jobs with shadow=True): the dark patch under it that ties it to the road.

render.py writes the vehicle's outline on the road (outline(), RENDERDIR/foot/<id>.json); palettize.py lays the shadow under the
finished sprite of every zoom level (under()). The vehicle's own opaque pixels, colours and company-colour mask stay exactly as they are.
32bpp: soft, about a pixel (1x) past the outline, partly transparent, so road and lane markings show through.
8bpp: a base set's 8bpp sprite has no half-transparent pixels (OpenTTD draws an aircraft's shadow itself, by recolouring what is
below, which only it can do), so only what lies fully under the vehicle is dark there: the gap between the wheels, in the grey the 32bpp shadow gives
on asphalt (ROAD, finish.py), no edge, no dither.
"""
import json, os

SS = 4
REACH = 1.4            # metres (of the unscaled model): parts higher than this do not count as standing on the road
COLOUR = (12, 12, 15)
ROAD = 104              # grey of the asphalt it lies on, for 8bpp
DARK = 0.50             # strongest cover
SOFT = 0.20             # blur, metres on the road
GROW = 0.05             # the outline grown by so much before the blur


def hull(pts):
    pts = sorted(set(pts))
    out = []
    for seq in (pts, pts[::-1]):
        h = []
        for p in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        out += h[:-1]
    return out


def outline(parts, scale, path):
    """Inside Blender: the hull (x, y in metres on the road) of everything below REACH, to path."""
    pts = [(round(v.x, 3), round(v.y, 3)) for o in parts for v in (o.matrix_world @ w.co for w in o.data.vertices) if v.z < REACH * scale]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(hull(pts), open(path, "w"))


def _cover(pts, W, H, grow=0.0):
    """The outline on a W x H canvas (1x px) at SS x, 0..1, as a float array. Origin at (W/2, H/2) like every render."""
    import numpy as np
    from PIL import Image, ImageDraw
    k = 4                                                                # drawn finer still, for clean edges
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    q = []
    for x, y in pts:
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 or 1.0
        x, y = x + (x - cx) / d * grow, y + (y - cy) / d * grow
        q.append(((W / 2 + 2 * (y - x)) * SS * k, (H / 2 + x + y) * SS * k))      # 2 px across and 1 px down per metre
    im = Image.new("L", (W * SS * k, H * SS * k), 0)
    ImageDraw.Draw(im).polygon(q, fill=255)
    return np.asarray(im.resize((W * SS, H * SS), Image.BOX)).astype(float) / 255.0


def _blur(a, s, axis):
    import numpy as np
    r = int(3 * s + 1)
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    return np.apply_along_axis(lambda v: np.convolve(v, w / w.sum(), "same"), axis, a)


class Shadow:
    def __init__(self, sid, renderdir, W, H):
        f = os.path.join(renderdir, "foot", "%s.json" % sid)
        if not os.path.exists(f):
            raise SystemExit("no outline %s: render %s again (tools/sgfx/render.sh %s)" % (f, sid, sid))
        pts = json.load(open(f))
        self.core = _cover(pts, W, H)
        soft = 2 ** 0.5 * SOFT * SS
        self.soft = DARK * _blur(_blur(_cover(pts, W, H, GROW), 2 * soft, 1), soft, 0)

    @staticmethod
    def on_road(rgba):
        """Pixels (n, 4) as they look on asphalt: what an 8bpp sprite shows for a half-transparent one."""
        a = rgba[:, 3:4] / 255.0
        return rgba[:, :3] * a + ROAD * (1 - a)

    @staticmethod
    def _down(a, f):
        return a.reshape(a.shape[0] // f, f, a.shape[1] // f, f).mean((1, 3))

    def under(self, im, z):
        """im (RGBA canvas at zoom z) with the shadow laid under it."""
        import numpy as np
        from PIL import Image
        v = np.asarray(im.convert("RGBA")).astype(float)
        s = self._down(self.soft, SS // z)
        av = v[..., 3] / 255.0
        a = av + s * (1 - av)
        rgb = (v[..., :3] * av[..., None] + np.array(COLOUR) * (s * (1 - av))[..., None]) / np.maximum(a, 1e-6)[..., None]
        out = np.dstack([rgb, a * 255.0])
        out = np.where((av >= 1.0)[..., None], v, np.where((a < 0.07)[..., None], 0.0, out))
        return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), "RGBA")

    def solid(self):
        """Which 1x pixels are dark in the 8bpp sprite, where the vehicle itself leaves them empty."""
        return self._down(self.core, SS) > 0.85
