#!/usr/bin/env python3
"""
nmlc wrapper that lets SovietGFX replace single OpenGFX base sprites.

Why: a base set grf (sgfx1_base.grf etc.) is not a NewGRF. It is a plain,
positional list of real sprites: sprite N is simply the N-th sprite in the
file. NML's base_graphics blocks are therefore not Action 5/A replacements; the
optional sprite number in "base_graphics name(N, file)" is only a check that the
block really lands at position N. Listing a sprite id a second time (once by
OpenGFX, once by us at the end) makes nmlc stop with "Sprite number N given in
base_graphics-block, but it doesn't match output sprite number M".

What this does: every base_graphics block that comes from a file under
sprites/soviet/ is taken out of the normal sprite stream. After NML has expanded
all templates, the sprites of those blocks are put in place of OpenGFX's sprite
at the same id (a block starting at N with k sprites covers N .. N+k-1).
Everything else is plain nmlc; the arguments are the same.

Usage: python3 scripts/nmlc_override.py <normal nmlc arguments>
"""

import sys

from nml import generic, main
from nml.actions import real_sprite
from nml.ast import base_graphics, general

OVERRIDE_DIR = "sprites/soviet/"

_overrides = {}  # sprite id -> (SpriteAction, position for messages)


def _is_override(block):
    filename = (block.pos.filename or "").replace("\\", "/")
    return OVERRIDE_DIR in filename


_orig_bg_actions = base_graphics.BaseGraphics.get_action_list


def _bg_actions(self):
    actions = _orig_bg_actions(self)
    if not _is_override(self):
        return actions
    if self.sprite_num is None:
        raise generic.ScriptError("SovietGFX override blocks need an explicit sprite number", self.pos)
    first = self.sprite_num.value
    for offset, action in enumerate(actions):
        sprite_id = first + offset
        if sprite_id in _overrides:
            generic.print_warning(
                generic.Warning.GENERIC,
                "sprite {:d} is overridden twice in {}, the later one wins".format(sprite_id, OVERRIDE_DIR),
                self.pos,
            )
        _overrides[sprite_id] = (action, self.pos)
    return []


_orig_main_actions = general.MainScript.get_action_list


def _main_actions(self):
    actions = _orig_main_actions(self)
    if not _overrides:
        return actions
    # Map sprite id -> index in the action list. Base set grfs contain only
    # real/recolour sprites, so sprite id == running count of SpriteActions.
    index_of = {}
    count = 0
    for idx, action in enumerate(actions):
        if isinstance(action, real_sprite.SpriteAction):
            index_of[count] = idx
            count += 1
    for sprite_id in sorted(_overrides):
        new, pos = _overrides[sprite_id]
        if sprite_id == count:
            # One past the end: append, so a set may also grow at the end.
            new.sprite_num = None
            new.last = True
            actions.append(new)
            index_of[count] = len(actions) - 1
            count += 1
            continue
        if sprite_id not in index_of:
            raise generic.ScriptError(
                "override for sprite {:d}, but the base set only has {:d} sprites".format(sprite_id, count), pos
            )
        idx = index_of[sprite_id]
        old = actions[idx]
        if type(old) is not type(new):
            generic.print_warning(
                generic.Warning.GENERIC,
                "sprite {:d}: replacing a {} with a {}".format(sprite_id, type(old).__name__, type(new).__name__),
                pos,
            )
        new.sprite_num = old.sprite_num  # keep OpenGFX's position check, if it had one
        new.last = old.last
        actions[idx] = new
    generic.print_info("SovietGFX: {:d} OpenGFX sprites replaced from {}".format(len(_overrides), OVERRIDE_DIR))
    return actions



# ---- sprites of the EXTRA grf (sgfxe_extra: replace/replacenew/spriteset blocks, not base sprite ids) ----
# A job with extra=("extra-signals.pnml", n) (or a list of such pairs) has a free id >= 90000 for its file names only; palettize puts
# "extra": [file, n] into sprites/soviet/meta/<id>.json and writes no base_graphics line for it. Here the
# n-th real sprite (0-based, file order, recolour sprites not counted) of sprites/extra/<file> is swapped,
# with all its alternatives, for our 8bpp sprite plus the 32bpp 4x/2x/1x zoom levels from the meta file.
import json, os
from nml import expression, global_constants
from nml.ast import sprite_container

EXTRA_DIR = "sprites/extra/"
META_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprites", "soviet", "meta")
_containers = []          # every sprite container in source (= parse) order
_extra_start = None       # container -> (file, index of its first real sprite in that file)
_extra_jobs = None        # (file, n) -> (sprite id, meta)
_extra_done = {}          # (file, n) -> sprite id, replaced at least once


def _load_extra_jobs():
    jobs = {}
    if os.path.isdir(META_DIR):
        for f in sorted(os.listdir(META_DIR)):
            if not f.endswith(".json"):
                continue
            m = json.load(open(os.path.join(META_DIR, f)))
            if "extra" in m:
                e = m["extra"]                 # [file, n] or [[file, n], ...]
                for key in ([e] if isinstance(e[0], str) else e):
                    key = (key[0], int(key[1]))
                    if key in jobs:
                        generic.print_warning(generic.Warning.GENERIC, "extra sprite {} {:d} is replaced by both {} and {}"
                                              .format(key[0], key[1], jobs[key][0], f[:-5]))
                    jobs[key] = (f[:-5], m)
    return jobs


def _extra_file(container):
    pos = getattr(container, "pos", None)
    name = ((pos.filename if pos else None) or "").replace("\\", "/")
    i = name.find(EXTRA_DIR)
    return name[i + len(EXTRA_DIR):] if i >= 0 else None


def _count_real(container):
    sprite_list, default_file, default_mask_file, pos = container.sprite_data[(0, 8)]
    sprites = real_sprite.parse_sprite_list(sprite_list, default_file, default_mask_file, [pos])
    return sum(1 for s in sprites if isinstance(s, real_sprite.RealSprite))


def _index_extra():
    global _extra_start
    _extra_start, counts = {}, {}
    for c in _containers:
        f = _extra_file(c)
        if f is None or (0, 8) not in c.sprite_data:
            continue
        _extra_start[id(c)] = (f, counts.get(f, 0))
        counts[f] = counts.get(f, 0) + _count_real(c)
    return counts


def _num(v):
    return expression.ConstantNumeric(v)


def _our_sprites(sid, m, pos):
    """RealSprites for our sprite: 8bpp normal zoom first, then the 32bpp zoom levels."""
    out = []
    w, h, xo, yo, flags = m["base"]
    fl = 0
    for name in (flags or "").replace(",", "|").split("|"):
        if name.strip():
            fl |= real_sprite.real_sprite_flags[name.strip()]
    layers = [(0, 8, "sprites/soviet/png/%s.png" % sid, None, (w, h, xo, yo))]
    if global_constants.allow_32bpp:
        for z, zname in ((4, "ZOOM_LEVEL_IN_4X"), (2, "ZOOM_LEVEL_IN_2X"), (1, "ZOOM_LEVEL_NORMAL")):
            info = m.get("z%d" % z)
            zl = global_constants.zoom_levels[zname]
            if not info or (zl != 0 and not global_constants.allow_extra_zoom):
                continue
            mask = "sprites/soviet/z%d/%s_m.png" % (z, sid) if info[4] else None
            layers.append((zl, 32, "sprites/soviet/z%d/%s.png" % (z, sid), mask, info[:4]))
            global_constants.any_32bpp_sprites = True
    # explicit zoom-out levels, only if the meta has them (water: tools/sgfx/water_zoomout.py):
    # "o<f>" 32bpp (+ mask) and "p<f>" 8bpp, files sprites/soviet/o<f>/<id>.png, _m.png, _p.png
    if global_constants.allow_extra_zoom:
        for f, zname in ((2, "ZOOM_LEVEL_OUT_2X"), (4, "ZOOM_LEVEL_OUT_4X"), (8, "ZOOM_LEVEL_OUT_8X")):
            zl = global_constants.zoom_levels[zname]
            info = m.get("o%d" % f)
            if info and global_constants.allow_32bpp:
                mask = "sprites/soviet/o%d/%s_m.png" % (f, sid) if info[4] else None
                layers.append((zl, 32, "sprites/soviet/o%d/%s.png" % (f, sid), mask, info[:4]))
            info = m.get("p%d" % f)
            if info:
                layers.append((zl, 8, "sprites/soviet/o%d/%s_p.png" % (f, sid), None, info[:4]))
    for zl, depth, f, mask, (w, h, xo, yo) in layers:
        s = real_sprite.RealSprite(poslist=[pos])
        s.xpos, s.ypos, s.xsize, s.ysize = _num(0), _num(0), _num(w), _num(h)
        s.xrel, s.yrel, s.flags = _num(xo), _num(yo), _num(fl)
        s.file = expression.StringLiteral(f, pos)
        s.mask_file = expression.StringLiteral(mask, pos) if mask else None
        s.mask_pos = None
        s.zoom_level, s.bit_depth = zl, depth
        out.append(s)
    return out


_orig_container_init = sprite_container.SpriteContainer.__init__


def _container_init(self, *a, **kw):
    _orig_container_init(self, *a, **kw)
    _containers.append(self)


_orig_parse_sprite_data = real_sprite.parse_sprite_data


def _parse_sprite_data(container):
    global _extra_jobs
    actions = _orig_parse_sprite_data(container)
    if _extra_jobs is None:
        _extra_jobs = _load_extra_jobs()
    if not _extra_jobs or _extra_file(container) is None:
        return actions
    if _extra_start is None:
        counts = _index_extra()
        for (f, n), (sid, m) in sorted(_extra_jobs.items()):
            if n >= counts.get(f, 0):
                generic.print_warning(generic.Warning.GENERIC, "sprite {}: {} has only {:d} real sprites, not {:d}+1"
                                      .format(sid, EXTRA_DIR + f, counts.get(f, 0), n))
    if id(container) not in _extra_start:
        return actions
    f, n = _extra_start[id(container)]
    for action in actions:
        if not isinstance(action, real_sprite.RealSpriteAction):
            continue                      # recolour sprites are not counted
        job = _extra_jobs.get((f, n))
        if job:
            action.sprite_list = _our_sprites(job[0], job[1], container.pos)
            _extra_done[(f, n)] = job[0]
        n += 1
    return actions


# make: the extra grf must be rebuilt when an extra job is added or changed. NML's dependency file lists
# the image files it used; add the meta directory too (its mtime changes when a meta file is added).
from nml import output_dep
_orig_dep_write = output_dep.OutputDEP.write


def _dep_write(self, text):
    if not getattr(self, "_sgfx_meta", False) and any(_extra_file(c) for c in _containers):
        self._sgfx_meta = True
        _orig_dep_write(self, os.path.relpath(META_DIR))
    _orig_dep_write(self, text)


output_dep.OutputDEP.write = _dep_write

_orig_nml = main.nml


def _nml_extra(*a, **kw):
    ret = _orig_nml(*a, **kw)
    if _extra_start is not None and _extra_jobs:
        generic.print_info("SovietGFX: {:d} extra sprites replaced from {} (of {:d} extra slots asked for)"
                           .format(len(_extra_done), OVERRIDE_DIR, len(_extra_jobs)))
    return ret

# ---- the grade: OpenGFX sprites we have not replaced yet are pulled to the same grey, worn look ----
# A 256-entry palette remap (desaturate, darken, nearest DOS colour) applied when NML opens an image under
# sprites/png/. Our own sprites, the GUI and the manager faces are left alone, and so are transparency,
# company colour (198-205), animated colours (217-255) and, on vehicles, the 2nd company colour (80-87).
import os
from nml import spriteencoder
from PIL import Image

GRADE_SATURATION, GRADE_DARKEN = 0.7, 0.95
GRADE_SKIP_DIRS = ("sprites/png/gui/", "sprites/png/AfricanManagerFaces/")
VEHICLE_DIRS = ("sprites/png/trains/", "sprites/png/roadvehicles/", "sprites/png/aircraft/", "sprites/png/ships/")
_luts = {}


def _lut(palette, vehicle):
    key = (tuple(palette), vehicle)
    if key in _luts:
        return _luts[key]
    pal = [tuple(palette[i * 3:i * 3 + 3]) for i in range(256)]
    keep = set(range(0, 10)) | set(range(198, 206)) | set(range(217, 256))
    if vehicle:
        keep |= set(range(80, 88))
    targets = [i for i in range(10, 217) if i not in keep and i not in range(198, 206)]
    lut = list(range(256))
    for i in range(256):
        if i in keep:
            continue
        r, g, b = pal[i]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        want = tuple((lum + (c - lum) * GRADE_SATURATION) * GRADE_DARKEN for c in (r, g, b))
        wl = 0.299 * want[0] + 0.587 * want[1] + 0.114 * want[2]

        def cost(j):                      # keep brightness first, then the hue
            c = pal[j]
            cl = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
            return 4 * (cl - wl) ** 2 + sum(((c[k] - cl) - (want[k] - wl)) ** 2 for k in range(3))
        lut[i] = min(targets, key=cost)
    _luts[key] = lut
    return lut


def graded(filename, im):
    f = filename.replace("\\", "/")
    if "sprites/png/" not in f or any(d in f for d in GRADE_SKIP_DIRS) or im.mode != "P" \
            or os.environ.get("SGFX_NO_GRADE"):
        return im
    lut = _lut(im.getpalette()[:768], any(d in f for d in VEHICLE_DIRS))
    out = im.point(lut)
    out.info = dict(im.info)
    return out


# ---- the finish: our own sprites (sprites/soviet/) get their last pipeline step at build time
# (tools/sgfx/finish.py: 8bpp re-quantised from the 32bpp 1x sprite, smooth 2x/4x ground outlines).
# NML caches encoded sprites by file time only, so a new finish version or grade clears its cache.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "sgfx"))
import finish  # noqa: E402

_STAMP = "%s grade %s %s %s %s %s" % (finish.VERSION, GRADE_SATURATION, GRADE_DARKEN, os.environ.get("SGFX_NO_FINISH", ""),
                                     finish.GRADE, finish.CLARITY)


def _check_cache_stamp():
    d = ".nmlcache"
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "sgfx_stamp.txt")
    try:
        if open(f).read() == _STAMP:
            return
    except OSError:
        pass
    import shutil
    for n in os.listdir(d):
        p = os.path.join(d, n)
        if n.startswith("sgfx_stamp.txt"):   # incl. another process's temp stamp (parallel make)
            continue
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
        else:
            try:
                os.remove(p)
            except OSError:
                pass
    tmp = f + ".%d" % os.getpid()
    open(tmp, "w").write(_STAMP)
    os.replace(tmp, f)


_check_cache_stamp()

_orig_open = spriteencoder.SpriteEncoder.open_image_file


def _open_graded(self, filename):
    if filename in self.cached_image_files:
        return self.cached_image_files[filename]
    im = finish.image(filename, graded(filename, Image.open(generic.find_file(filename))))
    self.cached_image_files[filename] = im
    return im


spriteencoder.SpriteEncoder.open_image_file = _open_graded

base_graphics.BaseGraphics.get_action_list = _bg_actions
general.MainScript.get_action_list = _main_actions
main.nml = _nml_extra
sprite_container.SpriteContainer.__init__ = _container_init
real_sprite.parse_sprite_data = _parse_sprite_data

if __name__ == "__main__":
    main.run()
