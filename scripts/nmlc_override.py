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


_orig_open = spriteencoder.SpriteEncoder.open_image_file


def _open_graded(self, filename):
    if filename in self.cached_image_files:
        return self.cached_image_files[filename]
    im = graded(filename, Image.open(generic.find_file(filename)))
    self.cached_image_files[filename] = im
    return im


spriteencoder.SpriteEncoder.open_image_file = _open_graded

base_graphics.BaseGraphics.get_action_list = _bg_actions
general.MainScript.get_action_list = _main_actions

if __name__ == "__main__":
    main.run()
