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


base_graphics.BaseGraphics.get_action_list = _bg_actions
general.MainScript.get_action_list = _main_actions

if __name__ == "__main__":
    main.run()
