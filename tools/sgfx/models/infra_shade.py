"""Baked face shading for infrastructure models (roads, kerbs, bridges, tunnels).

render.py's sun comes from (1, 0.35, 1.25): a face looking +X (lower left on screen) gets almost as
much light as a top, so the side of a Y-axis bridge deck, a kerb or a ramp wall came out as the same
pale grey as the deck top and the bridge read as a flat strip (Reddit: "no shading on the roads, most
notably on these bridges"). shade() gives every side face of the given meshes a darkened copy of its
material, by the direction it faces, so decks, parapets, girders and kerbs read as 3D on both axes:

    up        1.0     (tops: unchanged)
    +X side   SIDE_X  (lit by the sun, needs the most help)
    +Y side   SIDE_Y  (already in the sun's shade)
    down      DOWN    (soffits, the underside of cornices and girders)

Faces in between blend by their normal. Only materials are changed, no geometry, so sprite sizes and
offsets stay as they are.
"""
import bpy

SIDE_X, SIDE_Y, DOWN = 0.55, 0.72, 0.4
_copies = {}


def darker(m, f):
    """A copy of material m with its base colour multiplied by f (cached)."""
    f = round(f * 20) / 20
    if f >= 0.995:
        return m
    key = (m.name, f)
    if key in _copies:
        return _copies[key]
    c = m.copy()
    c.name = "%s_d%d" % (m.name, int(f * 100))
    nt = c.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    inp = b.inputs["Base Color"]
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs[7].default_value = (f, f, f, 1.0)
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(src, mix.inputs[6])
    else:
        mix.inputs[6].default_value = tuple(inp.default_value)
    nt.links.new(mix.outputs[2], inp)
    _copies[key] = c
    return c


def factor(n, side_x=SIDE_X, side_y=SIDE_Y, down=DOWN):
    nx, ny, nz = n
    if nz >= 0:
        horiz = max(abs(nx) + abs(ny), 1e-6)
        side = (abs(nx) * side_x + abs(ny) * side_y) / horiz
        w = min(1.0, max(0.0, (0.85 - nz) / 0.6))     # tops (nz ~ 1, also on slopes) stay as they are
        return 1.0 + (side - 1.0) * w
    horiz = max(abs(nx) + abs(ny), 1e-6)
    side = (abs(nx) * side_x + abs(ny) * side_y) / horiz
    t = min(1.0, -nz)
    return side + (down - side) * t


def shade(objs, side_x=SIDE_X, side_y=SIDE_Y, down=DOWN, skip=()):
    """Darken the side and bottom faces of objs. skip: material names left alone (glass, lamps)."""
    for o in objs:
        if o.type != "MESH" or not o.data.materials:
            continue
        me = o.data
        mats = list(me.materials)
        slot = {m.name: i for i, m in enumerate(mats) if m}
        for p in me.polygons:
            m = mats[p.material_index] if p.material_index < len(mats) else None
            if m is None or m.name in skip or m.name.endswith(tuple("_d%d" % k for k in range(100))):
                continue
            n = o.matrix_world.to_3x3() @ p.normal
            n.normalize()
            f = factor(n, side_x, side_y, down)
            if f >= 0.995:
                continue
            d = darker(m, f)
            if d.name not in slot:
                me.materials.append(d)
                mats.append(d)
                slot[d.name] = len(mats) - 1
            p.material_index = slot[d.name]
        me.update()
