#!/bin/bash
# the check-save shots: NAME X Y ZOOM
cd ~/GameDev/SovietGFX-r12mono
export SET_DIR=$(ls -d sovietgfx-*/ | head -1)
O=qa/mono/s; mkdir -p $O
while read n x y z; do
  [ -z "$n" ] && continue
  tools/sgfx/mono_shot.sh qa/mono/save/A.sav $O/$n.png $x $y $z
done <<L
stn_1x 127 90 2
stn_4x 126 88 0
combos_mono_1x 119 127 2
combos_maglev_1x 137 127 2
conn_mono_1x 119 152 2
conn_maglev_1x 138 152 2
conn_mono_4x 119 145 0
real_1x 165 132 2
real_4x 156 124 0
halftile_4x 177 135 0
bridge_4x 128 113 0
tunnel_4x 114 99 0
crossing_4x 141 92 0
maglev_stn_4x 164 88 0
maglev_bridge_4x 166 113 0
maglev_tunnel_4x 152 99 0
maglev_cross_4x 179 92 0
depot_4x 135 86 0
L
BLITTER=8bpp-optimized tools/sgfx/mono_shot.sh qa/mono/save/A.sav $O/stn_8bpp_1x.png 127 90 2
BLITTER=8bpp-optimized tools/sgfx/mono_shot.sh qa/mono/save/A.sav $O/conn_mono_8bpp_1x.png 119 152 2
