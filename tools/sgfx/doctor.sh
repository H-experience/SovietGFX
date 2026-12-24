#!/bin/bash
# doctor.sh - is this machine ready? Checks Python modules, grfid, Blender with its GPU, OpenTTD, OpenGFX and the git name.
# "missing" lines say what to install or which line of sgfx.env to set (sgfx.env.example). Exit code 1 if building won't work.
. "$(dirname "$(realpath "$0")")/env.sh"
bad=0
ok() { printf '  ok       %s\n' "$*"; }
no() { printf '  missing  %s\n' "$*"; }
echo "to build the set:"
v=$(python3 -c "import nml.version_info as v, PIL, numpy; print('Pillow', PIL.__version__, ' numpy', numpy.__version__, ' NML', v.get_nml_version())" 2>&1) && ok "$(command -v python3): $v" || { no "Python modules: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"; bad=1; }
command -v grfid > /dev/null && ok "grfid $(command -v grfid)" || { no "grfid: apt install grfcodec (without root: apt-get download grfcodec, dpkg-deb -x, copy to ~/.local/bin)"; bad=1; }
echo "to render sprites:"
if command -v "$BLENDER" > /dev/null; then
    ok "$("$BLENDER" --version | head -1) at $BLENDER"
    if [ -n "$SGFX_GPU" ]; then
        g=$("$BLENDER" -b --python-expr "
import bpy
p = bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type = '$SGFX_GPU'; p.get_devices()
    print('GPU:', ', '.join(d.name for d in p.devices if d.type != 'CPU'))
except TypeError: print('GPU:')" 2>/dev/null | sed -n 's/^GPU: *//p')
        [ -n "$g" ] && ok "GPU ($SGFX_GPU): $g" || no "no $SGFX_GPU device: set SGFX_GPU to CUDA, HIP, ONEAPI, or empty for the CPU"
    else ok "rendering on the CPU (SGFX_GPU is empty)"; fi
else no "Blender 4.3 from blender.org: set BLENDER"; fi
echo "to test in the game:"
[ -x "$OTTD" ] && ok "OpenTTD at $OTTD" || no "OpenTTD 16 from openttd.org (linux-generic): set OTTD"
[ -n "$OPENGFX" ] && [ -e "$OPENGFX" ] && ok "OpenGFX at $OPENGFX" || no "OpenGFX folder or tar, for checksave.sh, comparisons and release_test.sh: set OPENGFX"
echo "to commit:"
git -C "$ROOT" var GIT_COMMITTER_IDENT > /dev/null 2>&1 && ok "git knows your name" || no "git config user.name and user.email"
exit $bad
